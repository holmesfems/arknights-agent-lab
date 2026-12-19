"""Offline replay. R5 adds normal fish resurfacing, --r1 restores the frozen profile."""
import sys
import shoal,battle_stage
from battle import Battle as FrozenBattle, WANG, cell
from pathlib import Path
import json
class ReplayStage(shoal.Stage):
    def __init__(self,options=None):
        self.legacy_swim='swim_rule' in (options or {})
        super().__init__(options)
    def _hop(self,e):
        if e.get('_swim'):
            if self.legacy_swim:
                return battle_stage.PrintedStage._hop(self,e)
            super()._hop(e)
# Measured on the 3,3 -> 3,2 return. One game frame is 1/30 s.
# Approximate split: 19F stationary, 25F to tile edge, 8F to glyph.
FISH_TIMING=dict(hz=30,stationary=19,entry=8)

class ReturnStage(ReplayStage):
    def device(self,pos,glyph,t=None):
        if self.glyphs.get(tuple(pos))=='Occupied':
            return False
        return super().device(pos,glyph,t)

    def _surface(self,e,p,now,printed):
        super()._surface(e,p,now,printed)
        if not printed and p not in self.glyphs:
            e['_wait']+=FISH_TIMING['stationary']/30
            e['_returning']=True

    def _enter(self,e,p,now):
        # Count contact with a tile boundary in the direction of travel.
        # Floating-point roundoff at exactly half a cell must not add 1F.
        if e.get('_returning') and e['_path'] and e['_path'][-1][0]=='MOVE':
            target=e['_path'][-1][1]
            p=cell(tuple(x+1e-6*(y-x) for x,y in zip(e['pos'],target)))
        super()._enter(e,p,now)

    def _dive(self,e,p,now):
        returning=e.pop('_returning',False)
        super()._dive(e,p,now)
        if returning:
            # Claim the tile immediately. It is not a printable Fish yet.
            self.glyphs[p]='Occupied'
            e['_entry_pending']=True
            e['_hop']=now+FISH_TIMING['entry']/30
            self.events[-1]['op']='return_start'

    def _hop(self,e):
        if e.pop('_entry_pending',False):
            now=e['_hop']
            self.glyphs[e['pos']]='Fish'
            self._log(now,'dive',id=e['id'],pos=e['pos'])
            e['_hop']=now+self.cfg['swim_seconds']+self.cfg['entry_delay']
            return
        super()._hop(e)

# At S2M3 max(0, 1 - 0.5*n) is exactly 1, 0.5, 0, 0, ...
# Use the core's single-hit multiplier and shared two-or-more clamp.
# Zero is the multiplier before the normal movement floor, not a stun.
# Each hit keeps its own expiry including when the floor is active.
ADDITIVE = dict(stone_layers=1, ground_layers=0, simultaneous_layers=False,
                slow_cap=0, paired_slow=0, ground_pair=0)
R1 = {key: shoal.engine.MODEL[key] for key in ADDITIVE}

class TimedBattle(FrozenBattle):
    """Arm from placement. Once ready, check tile occupancy on each tick."""
    def __init__(self,plan,diagnostic):
        super().__init__(plan,diagnostic)
        self.ready_at={}

    def device(self,a):
        if a['value'] not in ('Stone','RemoveStone'):
            return super().device(a)
        before=set(self.stones)
        super().device(a)
        for q in before-self.stones.keys():
            self.ready_at.pop(q,None)
        for q in self.stones:
            if q not in before:
                manual=q==tuple(a['pos'])
                delay=self.cfg['stone_delay']+(PAIR_OFFSET if manual else 0)
                self.ready_at[q]=round(self.t+delay,7)
                self.record("stone_placed",pos=q,manual=manual,ready=self.ready_at[q])

    def remove(self,n,why):
        super().remove(n,why)
        if n==WANG:
            self.ready_at.clear()

    def stones_fire(self):
        if WANG not in self.units or not self.stones:
            return
        occupied={cell(e['pos']) for e in self.visible()}
        firing={q:axes for q,axes in self.stones.items()
                if axes and q in occupied and self.t+1e-8>=self.ready_at.get(q,0)}
        self.resolve(firing)

    def resolve(self,firing):
        if not firing:
            return
        # Pass only triggered stones to the frozen damage/expiry code. The
        # remaining board stays intact, including already activated lines.
        board=self.stones
        for q in firing:
            self.ready_at.pop(q,None)
            del board[q]
            self.stone_due[q]=self.t
            self.record("stone_trigger",pos=q,due=self.t)
        self.stones=firing
        try:
            super().stones_fire()
        finally:
            self.stones=board

R1['stone_delay']=shoal.engine.MODEL['stone_delay']
PROFILE=json.loads((Path(__file__).parent/'kd16'/'timing.json').read_text('utf8'))['profile']
PAIR_OFFSET=(PROFILE['manual']-PROFILE['auto'])/PROFILE['hz']
TIMED=dict(ADDITIVE,stone_delay=PROFILE['auto']/PROFILE['hz'])

POLL = dict(hz=30, link=12, adjacent_link=1, wait=30,
            manual_phase=2, manual_period=3, auto_period=4,
            manual_display=False, auto_display=True)

class PeriodicBattle(TimedBattle):
    """R4. Each linked stone keeps its own clock until consumed."""
    def __init__(self,plan,diagnostic):
        super().__init__(plan,diagnostic)
        self.placed={}
        self.period={}

    def forget(self,q):
        self.placed.pop(q,None)
        self.period.pop(q,None)
        self.ready_at.pop(q,None)

    def remove(self,n,why):
        super().remove(n,why)
        if n==WANG:
            self.placed.clear()
            self.period.clear()

    def device(self,a):
        if a['value'] not in ('Stone','RemoveStone'):
            return FrozenBattle.device(self,a)
        before=set(self.stones)
        FrozenBattle.device(self,a)
        pos=tuple(a['pos'])
        if a['value']=='RemoveStone':
            self.forget(pos)
            return
        for q,axes in self.stones.items():
            if q not in before:
                self.placed[q]=(self.t,q==pos)
            if q in self.period:
                continue
            start,manual=self.placed[q]
            if not axes:
                if q not in before:
                    self.record('stone_placed',pos=q,manual=manual,ready=None)
                continue
            # An existing neighbour links to the newly placed manual stone
            # before the talent stone lands. Never reset a running clock.
            near=any(abs(x-q[0])+abs(y-q[1])==1 for x,y in before|{pos})
            hz=POLL['hz']
            link=self.t+POLL['adjacent_link' if near and manual else 'link']/hz
            first=link+POLL['wait']/hz
            step=POLL['manual_period' if manual else 'auto_period']
            if manual:
                delta=round((first-start)*hz)
                first=start+(delta+(POLL['manual_phase']-delta)%step)/hz
            self.period[q]=step/hz
            self.ready_at[q]=round(first,7)
            self.record('stone_link' if q in before else 'stone_placed',
                        pos=q,manual=manual,link=round(link,7),ready=self.ready_at[q])

    def stones_fire(self):
        if WANG not in self.units or not self.stones:
            return
        occupied={cell(e['pos']) for e in self.visible()}
        firing={}
        for q,axes in self.stones.items():
            if not axes or q not in self.ready_at or self.t+1e-7<self.ready_at[q]:
                continue
            if q in occupied:
                firing[q]=axes
            elif q in self.period:
                step=self.period[q]
                due=self.ready_at[q]
                missed=int((self.t+1e-7-due)/step)
                self.ready_at[q]=due+(missed+1)*step
        if not firing:
            return
        offset=len(self.log)
        self.resolve(firing.copy())
        # The frozen resolver logs each stone just before its line hits.
        # Attribute simultaneous hits separately without suppressing damage.
        source=None
        for i in range(offset,len(self.log)):
            row=self.log[i]
            if row['event'] in ('stone_trigger','stone','slow'):
                source=row['pos']
            elif row['event']=='hit' and row['source']==WANG:
                row['stone_pos']=source
            else:
                continue
            manual=self.placed.get(source,(None,True))[1]
            row.update(manual=manual,damage_display=POLL['manual_display' if manual else 'auto_display'])
        for q in firing:
            self.forget(q)

def install(*, legacy=False, timed=True, periodic=True, returns=True):
    shoal.engine.MODEL.update(R1)
    if not legacy:
        shoal.engine.MODEL.update(TIMED if timed else ADDITIVE)
    mode=PeriodicBattle if periodic else TimedBattle
    shoal.Battle=shoal.engine.Battle=mode if timed and not legacy else FrozenBattle
    stage=ReturnStage if returns and periodic and timed and not legacy else ReplayStage
    battle_stage.Stage=stage
    shoal.engine.Stage=stage
    shoal.Stage=shoal.Shoal=stage
if __name__=='__main__':
    legacy = '--r1' in sys.argv
    if legacy:sys.argv.remove('--r1')
    timed = '--additive-only' not in sys.argv
    if not timed:sys.argv.remove('--additive-only')
    if timed and not legacy and not any(x=='--hz' or x.startswith('--hz=') for x in sys.argv):
        sys.argv.extend(['--hz','30'])
    periodic='--r3' not in sys.argv
    if not periodic:sys.argv.remove('--r3')
    returns='--r4' not in sys.argv
    if not returns:sys.argv.remove('--r4')
    install(legacy=legacy,timed=timed,periodic=periodic,returns=returns)
    explicit = "--apk-motion" in sys.argv
    classic = "--classic" in sys.argv
    if classic:sys.argv.remove("--classic")
    if explicit or (timed and periodic and returns and not legacy and not classic):
        if explicit:sys.argv.remove("--apk-motion")
        mode="direct-contact3"
        for option, selected in (("--previous-motion","direct-local-bounce-transition"),
                                 ("--retry-motion","direct-retry"),("--ce6-motion","direct-ce6")):
            if option in sys.argv:
                sys.argv.remove(option)
                mode=selected
        if "--entry-motion" in sys.argv:
            sys.argv.remove("--entry-motion")
            mode="direct-entry"
        if "--circle-motion" in sys.argv:
            sys.argv.remove("--circle-motion")
            mode="direct-circle"
        if "--capture-motion" in sys.argv:
            sys.argv.remove("--capture-motion")
            mode="direct-capture"
        if "--orb-motion" in sys.argv:
            sys.argv.remove("--orb-motion")
            mode="direct-orb"
        if "--tangent-motion" in sys.argv:
            sys.argv.remove("--tangent-motion")
            mode="direct-tangent"
        if "--contact-motion" in sys.argv:
            sys.argv.remove("--contact-motion")
            mode="direct-contact"
        if "--edge-motion" in sys.argv:
            sys.argv.remove("--edge-motion")
            mode="direct-edge"
        if "--rejoin-motion" in sys.argv:
            sys.argv.remove("--rejoin-motion")
            mode="direct-rejoin-edge" if mode=="direct-edge" else "direct-rejoin"
        if "--ink-motion" in sys.argv:
            sys.argv.remove("--ink-motion")
            mode="direct-ink-edge" if mode in ("direct-edge","direct-rejoin-edge") else "direct-ink"
        if "--mantra-motion" in sys.argv:
            sys.argv.remove("--mantra-motion")
            mode="direct-mantra"
        if "--mantra-start" in sys.argv:
            sys.argv.remove("--mantra-start")
            mode="direct-mantra-start"
        if "--closure-motion" in sys.argv:
            sys.argv.remove("--closure-motion")
            mode="direct-closure"
        if "--pulse-motion" in sys.argv:
            sys.argv.remove("--pulse-motion")
            mode="direct-pulse"
        if "--ines-motion" in sys.argv:
            sys.argv.remove("--ines-motion")
            mode="direct-ines"
        for flag in ("interval", "nearest", "carry", "expiry", "income", "hit", "hit-nearest", "select", "swing", "combined", "fill", "frames", "ceiling", "resource", "recovery", "ally", "dual", "altitude", "pull", "pull-dual", "pull-base", "steal", "pull-steal", "rescale", "pull-rescale", "fullcycle", "intro", "pull-intro", "loop", "loop-pull", "loop-round", "rank", "rank-base", "guard", "born", "arrival", "wang-entry", "mag-attack", "mag-entry", "mag-disk", "bend", "bend-disk", "tile", "bend-tile", "queue", "stamp", "periodic", "imprint", "imprint-tile", "imprint-active", "resume", "stone-rank", "potential", "tile-potential", "nerve2", "nerve3", "nerve-area", "nerve-area3", "write-event", "write-clip", "write-line", "soldier-event", "soldier-start", "soldier-contact", "soldier-area", "soldier-tile", "open-leg", "open-stamp", "wave-eight", "body-leg", "body-stamp", "chain-lock", "chain-once", "tile-lock", "tile-once", "snap-tile", "snap-body", "snap-once", "snap-area", "inset", "inset-cage", "soldier-cage", "trimmed", "trimmed-cage", "local", "local-cage", "fish-wait", "prisoner", "fish-heal", "tile-heal", "water-motion", "water-entry", "water-change", "local-water", "water-expose", "local-expose"):
            if "--"+flag+"-motion" in sys.argv:
                sys.argv.remove("--"+flag+"-motion")
                mode="direct-"+flag
        from motion.modes import configure
        class MotionBattle(shoal.engine.Battle):
            trace_motion = "--trace-motion" in sys.argv
        if MotionBattle.trace_motion:
            sys.argv.remove("--trace-motion")
        shoal.Battle=shoal.engine.Battle=configure(MotionBattle,mode)
    raise SystemExit(shoal.engine.main())
