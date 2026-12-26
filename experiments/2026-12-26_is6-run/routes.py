"""Compile walk / warp / wait trajectories and random groups. No strategy inputs."""
from collections import Counter
from math import ceil, dist, floor
from random import Random
from stages import level, stage, table, tile, runes, values
from field import path

HZ = 5  # only the approximate routing and damage forecast, not the device clock


def remaining_distance(path):
    """Distance to the exit along a sampled path, in tiles.

    Waiting and teleporting do not add walking distance. Map.track stops one
    tick short of the terminal cell centre. At normal walking speed, the last
    rounded cell is that centre. Exclude jumps larger than one diagonal cell
    per tick (a discontinuity, not ordinary walking on this map).
    """
    result = [0.] * len(path)
    total = 0.
    for i in reversed(range(len(path))):
        point = path[i]
        if point[3]:
            nxt = path[i+1][4:] if i+1 < len(path) else point[:2]
            step = dist(point[4:], nxt)
            if step <= 2**.5 + 1e-9:
                total += step
        result[i] = round(total, 8)  # keep ties stable across turns
    return result


def stats(ref):
    key = ref['id']
    rows = [r['enemyData'] for r in table('enemy_database').get(key, []) if r['level'] <= ref['level']]
    d, talents = {}, {}
    for row in rows + [ref.get('overwrittenData') or {}]:
        for k, v in {**row, **(row.get('attributes') or {})}.items():
            if isinstance(v, dict) and v.get('m_defined'):
                d[k] = v['m_value']
        talents.update(values(row.get('talentBlackboard')))
    hb = table('enemy_handbook_table')['enemyData'].get(key, {})
    return dict(key=key, name=d.get('name', key), hp=d['maxHp'], atk=d.get('atk', 0), defense=d.get('def',0),
                res=d.get('magicResistance',0), speed=d.get('moveSpeed',0),
                interval=(d.get('baseAttackTime') or 1) * 100/max(1,d.get('attackSpeed',100)),
                ranged=d.get('applyWay') == 'RANGED', radius=d.get('rangeRadius', -1),
                loss=d.get('lifePointReduce', 1), air=d.get('motion') == 'FLY',
                harmless=d.get('applyWay') == 'NONE', ignore=d.get('notCountInTotal', False),
                talents=talents, abilities=[v['text'] for v in hb.get('abilityList') or []])


def enabled(z, sid, rng, extra, choices, scope=False, local=False, route_draw=None):
    groups = set(extra)
    mul = Counter()
    for r in runes(sid, z):
        b = values(r["blackboard"])
        if r['key'] == 'level_hidden_group_enable':
            groups.add(b['key'])
        if r['key'] == 'enemy_attribute_mul' and not any('key' in k for k in b):
            for k in ('max_hp','atk','move_speed'):
                mul[k] = (mul.get(k, 1) * b.get(k, 1))
    pool = {}
    fragment={}
    for w in z['waves']:
        for f in w['fragments']:
            owners={}
            for a in f['actions']:
                fragment[id(a)]=id(f) if scope else 0
                if a['hiddenGroup'] and a['hiddenGroup'] not in groups:
                    continue
                g = a['randomSpawnGroupKey']
                pack=a['randomSpawnGroupPackKey']
                if local and pack:
                    # A later independent lottery may reuse the same short pack ID.
                    if g:
                        owners[pack]=g
                    fragment[id(a)]=(id(f),owners.get(pack))
                if g:
                    pool.setdefault(g, []).append(a)
    active, packs, draw = set(), set(), {}
    for k, items in pool.items():
        def code(a):
            return a['randomSpawnGroupPackKey'] or a['key'] or a['actionType']
        if k in choices:
            item = next(a for a in items if code(a) == choices[k])
        else:
            weights = [a['weight'] for a in items]
            item = rng.choices(items, weights if sum(weights) else None)[0]
        if route_draw and k in route_draw:
            item=next(a for a in items if a['routeIndex']==route_draw[k])
            draw[k]=f"{code(item)}@{item['routeIndex']}"
        else:
            draw[k] = code(item)
        active.add(id(item))
        if item['randomSpawnGroupPackKey']:
            packs.add((fragment[id(item)],item['randomSpawnGroupPackKey']))
    def ok(a):
        return ((not a['hiddenGroup'] or a['hiddenGroup'] in groups)
                and (not a['randomSpawnGroupKey'] or id(a) in active)
                and (not a['randomSpawnGroupPackKey'] or (fragment[id(a)],a['randomSpawnGroupPackKey']) in packs))
    return ok, draw, mul


class Map:
    def __init__(self, sid, *, alt=0, seed=0, extra=(), choices=None, speed=1., **kwargs):
        self.sid = sid
        z = self.z = level(sid, alt)
        self.name = stage(sid)['name']
        self.notes = set()
        self.opt = z['options']
        self.goals, self.starts = [], []
        self.terrain = {}
        self.legal = {'MELEE': [], 'RANGED': []}
        self.grid = []
        m = z['mapData']
        for y, row in enumerate(m['map']):
            line = ''
            for x, n in enumerate(row):
                v = m['tiles'][n]
                self.terrain[x,y] = v['tileKey']
                if v['tileKey'] == 'tile_start':
                    self.starts.append((x,y))
                if v['tileKey'] == 'tile_end':
                    self.goals.append((x,y))
                for kind in self.legal:
                    if v['buildableType'] in (kind,'ALL'):
                        self.legal[kind].append((x,y))
                line += 'O' if v['tileKey']=='tile_hole' else ('.' if v['passableMask']=='ALL' else '#')
            self.grid.append(line)
        self.fixed = {tuple(tile(z, a['position'])): a['inst']['characterKey']
                      for a in (z['predefines'] or {}).get('tokenInsts') or [] if not a['hidden']}
        ok, self.draw, mul = enabled(z,sid,Random(seed),extra,choices or {},kwargs.get('fragment_packs',False),
                                     kwargs.get('local_packs',False),kwargs.get('route_draw'))
        self.hp = mul.get('max_hp',1)
        self.atk = mul.get('atk',1)
        self.speed = z['options']['moveMultiplier'] * mul.get('move_speed',1) * speed
        self.carry_walk = kwargs.get('carry_walk', False)
        self.spec, self.tracks, self.waves = {}, {}, []
        refs = {r['id']:r for r in z['enemyDbRefs']}
        for w in z['waves']:
            offset = w['preDelay']
            items = []
            for frag in w['fragments']:
                offset += frag['preDelay']
                end = offset
                for a in frag['actions']:
                    if not ok(a):
                        continue
                    first = offset + a['preDelay']
                    if a['blockFragment'] or (kwargs.get('serial_fragments') and a.get('managedByScheduler')):
                        end = max(end, first + (a['count']-1)*a['interval'])
                    if a['actionType'] != 'SPAWN':
                        if a['actionType'] not in ('PREVIEW_CURSOR','EMPTY','ACTIVATE_PREDEFINED'):
                            self.notes.add(a['actionType'])
                        continue
                    key, i = a['key'], a['routeIndex']
                    if key not in self.spec:
                        self.spec[key] = stats(refs[key] if key in refs else dict(id=key,level=0))
                    if (key,i) not in self.tracks:
                        self.tracks[key,i] = self.track(z['routes'][i], self.spec[key])
                    for j in range(a['count']):
                        items.append((round((first+a['interval']*j)*HZ),key,i))
                offset = end
            items.sort(key=lambda x:x[0])
            self.waves.append((items, round(w['maxTimeWaitingForNextWave']*HZ),round(w['postDelay']*HZ)))
        self.count = sum(not self.spec[key]['ignore'] for items,_,_ in self.waves for _,key,_ in items)
        # An observed HUD can rule out an optional, zero-loss final bonus wave.
        # Never truncate a damaging enemy or a partially resolved wave.
        if kwargs.get('omit_bonus') and kwargs.get('observed_total') is not None:
            last=self.waves[-1][0]
            if last and all(not self.spec[k]['loss'] for _,k,_ in last):
                n=sum(not self.spec[k]['ignore'] for _,k,_ in last)
                if self.count-n==kwargs['observed_total']:
                    self.count-=n
                    self.notes.add('omitted optional bonus per HUD')
                    self.waves[-1]=([],0,0)

    def track(self, r, spec):
        z = self.z
        p = tuple(tile(z,r['startPosition']))
        end = tuple(tile(z,r['endPosition']))
        hidden = False
        seq = []
        carry = 0.
        for cp in [*(r['checkpoints'] or []), dict(type='MOVE',position=r['endPosition'])]:
            op = cp['type']
            if op == 'MOVE':
                q = tuple(tile(z,cp['position']))
                try:
                    if self.terrain.get(q)=='tile_hole':
                        board=self.grid.copy()
                        x,y=q
                        board[y]=board[y][:x]+'.'+board[y][x+1:]
                        steps=path(board,p,q)
                    else:
                        steps = [q] if r['motionMode']=='FLY' else path(self.grid,p,q)
                except ValueError:
                    steps = [q]
                    self.notes.add('path fallback')
                for v in steps:
                    ticks = HZ*dist(p,v)/max(.05,spec['speed']*self.speed)
                    n = max(1, round(ticks + carry))
                    # Optional paired experiment. Round elapsed walking time
                    # over the route, keeping waits and warps separate.
                    if self.carry_walk and ticks >= 1:
                        carry += ticks - n
                    for j in range(n):
                        seq.append((p[0]+(v[0]-p[0])*j/n,p[1]+(v[1]-p[1])*j/n,hidden,True))
                    p = v
            elif op in ('WAIT_FOR_SECONDS','WAIT_CURRENT_FRAGMENT_TIME','WAIT_CURRENT_WAVE_TIME'):
                n = round(cp['time']*HZ)
                if op!='WAIT_FOR_SECONDS':
                    self.notes.add(op)
                    n = max(0,n-len(seq))
                seq.extend([(*p,hidden,False)]*n)
            elif op == 'DISAPPEAR':
                hidden = True
            elif op == 'APPEAR_AT_POS':
                p = tuple(tile(z,cp['position']))
                hidden = False
            else:
                self.notes.add(op)
        if end not in self.goals and self.terrain.get(end)!='tile_hole':
            self.notes.add('non-goal route')
        return [(floor(x+.5),floor(y+.5),h,m,x,y) for x,y,h,m in seq] or [(*p,False,False,*p)]

    def brief(self):
        print(self.sid, self.name, self.opt['initialCost'], 'DP', self.count,
              'HP×',self.hp,'ATK×',self.atk,'goals',self.goals,sorted(self.notes))
        for y, line in enumerate(self.grid):
            print(''.join('B' if (x,y) in self.goals else 'S' if (x,y) in self.starts else
                          'H' if (x,y) in self.legal['RANGED'] else 'G' if (x,y) in self.legal['MELEE']
                          else v for x,v in enumerate(line)))
        for n,(items,cap,post) in enumerate(self.waves):
            print(n, 'span', (items[-1][0]/HZ if items else 0), 'cap',cap/HZ,
                  dict(Counter(self.spec[k]['name'] for _,k,_ in items)))
        for k,a in self.spec.items():
            print(k,a['name'],a['hp'],a['atk'],a['defense'],a['res'],a['speed'],a['loss'],
                  'air' if a['air'] else '', 'range' + str(a['radius']) if a['ranged'] else '',
                  ' '.join(a['abilities'])[:125])
        print('fixed',self.fixed, 'draw',self.draw)
