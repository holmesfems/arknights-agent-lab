"""Conditional stone deployment using only tile availability, then ordinary replay."""
from wideb_audit import HERE, Model, ProcessPoolExecutor, json
from collections import Counter

PLAN = json.loads((HERE/'late.json').read_text('utf8'))


class WaitStone(Model):
    interval_f = 1
    def stone_input_ready(self):
        return (self.t-self.last_stone >= 4.06 and
                abs(self.t*30-round(self.t*30))<1e-5)

    def stone_terms(self, a, *, record=False):
        if not record and 160 < self.t < 170 and not self.stone_input_ready():
            raise ValueError('waiting for the stone input frame')
        return super().stone_terms(a, record=record)

    def __init__(self, plan):
        super().__init__(plan)
        self.pending_stones = []
        self.accepted = []

    def action(self, a):
        if a.get('value') == 'Stone' and 160 < self.t < 170:
            self.pending_stones.append(a)
            self.retry_at=self.t
            return
        super().action(a)
        self.accepted.append(a)

    def engagement(self):
        if (self.pending_stones and self.retry_at<=self.t+1e-7 and self.t < 176 and
                self.stone_input_ready()):
            a = dict(self.pending_stones[0], t=self.t)
            try:
                super().action(a)
            except ValueError as error:
                if str(error) not in ('enemy on stone tile','stone tile','insufficient DP'):
                    raise
                self.retry_at=self.t+self.interval_f/30
            else:
                self.accepted.append(a)
                self.pending_stones.pop(0)
        super().engagement()


def simulate(seed, interval_f=1, plan=PLAN):
    b=WaitStone(dict(plan,seed=seed))
    b.interval_f=interval_f
    b.run(500)
    fixed=dict(plan,seed=seed,events=b.accepted)
    c=Model(fixed)
    r=c.run(500)
    if (b.t,b.kills,b.leaks,b.life,b.errors)!=(c.t,c.kills,c.leaks,c.life,c.errors):
        # Include the first rejected normal operation in the replay too.
        if b.errors:
            fixed['events']=b.accepted+[b.errors[0]['action']]
            c=Model(fixed)
            r=c.run(500)
        if (b.t,b.kills,b.leaks,b.life,b.errors)!=(c.t,c.kills,c.leaks,c.life,c.errors):
            raise ValueError((seed,b.t,c.t,b.errors,c.errors))
    return dict(seed=seed, times=[a['t'] for a in b.accepted if a.get('value')=='Stone' and 160<a['t']<176],
                end=c.t,kills=c.kills,outcome=r['outcome'],life=c.life,
                leak=c.leaks[:1],errors=c.errors[:1])


if __name__=='__main__':
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(simulate,range(40,104)))
    print(Counter(x['outcome'] for x in rows),sum(x['end']>=200 for x in rows),max(x['end'] for x in rows))
    (HERE/'wait.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
