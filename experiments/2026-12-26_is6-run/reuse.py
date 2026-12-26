"""Deployment ledger for repeated Texas the Omertosa S3. Ticks are forecast ticks."""
from math import floor, ceil
from routes import HZ, table

TEX = '血掟テキサス'


class Rotation:
    """One operator, one live body. A death releases it without a refund."""
    def __init__(self, card, config):
        if card['skill']['slot'] != 3:
            raise ValueError('requires Texas S3')
        self.config = config
        self.cost = card['cost']
        op = table('character_table')[card['id']]
        base = op['phases'][-1]['attributesKeyFrames'][-1]['data']
        # Potential is inferred from the two DP reductions on this account.
        rank = config.get('rank', 6 if self.cost == base['cost'] - 2 else 1)
        cd = base['respawnTime']
        for p in op['potentialRanks'][:rank-1]:
            for a in ((p.get('buff') or {}).get('attributes') or {}).get('attributeModifiers',[]):
                if a['attributeType']=='RESPAWN_TIME':
                    cd += a['value']
        self.cooldown = ceil(HZ*config.get('cooldown', cd))
        self.ready = self.current = self.count = 0
        self.live = False
        self.refresh = config.get('refresh',True)
        self.first = True

    def price(self):
        # Price/refund multipliers are assumptions until confirmed on the HUD.
        curve = self.config.get('multipliers',[1,1.5,2])
        return floor(self.cost*curve[min(self.count,len(curve)-1)])

    def deploy(self,t):
        if self.live or t<self.ready:
            raise ValueError('duplicate or before cooldown')
        self.current = self.price()
        self.count += 1
        self.live = self.first = True
        return self.current

    def release(self,t,death=False):
        if not self.live:
            raise ValueError('no live unit')
        self.live = False
        self.ready = t+self.cooldown
        return 0 if death else floor(self.current*self.config.get('refund',.5))

    def first_kill(self,u,t,cap):
        # Reset once per deployment, including on the initial two-hit strike.
        if not self.live or not self.first:
            return False
        self.first = False
        if self.refresh and t-u.start<=8*HZ:
            u.hp = u.s['hp']*cap
            u.refresh_at = t+1
            return True
        return False


def retreat(at):
    return [round(at,2),TEX,None,'retreat']
