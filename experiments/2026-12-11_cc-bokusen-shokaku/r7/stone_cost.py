"""Opt-in observation of earlier legal, cheaper Stone inputs on R7's clock."""
import sys


class CostWatch:
    def __init__(self, price):
        self.price = price
        self.index = 0
        self.first = self.best = self.latest = None
        self.rows = []
        self.total = 0

    def sample(self, b):
        # Observe before engagement. Do not schedule new ticks or mutate the board.
        if b.t - b.last_stone < 3.9999 or not b.stock:
            return
        events = b.plan['events']
        while self.index < len(events) and events[self.index].get('value') != 'Stone':
            self.index += 1
        if self.index == len(events):
            return
        a = events[self.index]
        if b.t >= a['t'] or (self.best and self.best['extra'] == 0 and b.dp > self.price):
            return
        try:
            _, new = b.stone_terms(a)
        except ValueError:
            return
        point = dict(t=b.t, dp=b.dp, extra=b.dp - self.price - new)
        if self.first is None:
            self.first = point
        if self.best is None or point['extra'] < self.best['extra']:
            self.best = point
        if point['extra'] == self.best['extra']:
            self.latest = point

    def paid(self, b, a, price, after):
        extra = b.dp - price - after
        self.total += extra
        if a.get('value') != 'Stone':
            return
        events = b.plan['events']
        while self.index < len(events) and events[self.index].get('value') != 'Stone':
            self.index += 1
        saved = extra - self.best['extra'] if self.best else 0
        self.rows.append(dict(index=self.index, pos=a['pos'], t=b.t, dp=b.dp,
                              extra=extra, first=self.first, best=self.best,
                              latest=self.latest, saving=max(0, saved)))
        self.first = self.best = self.latest = None
        self.index += 1

    def warnings(self):
        return [x for x in self.rows if x['saving'] > 0]

    def emit(self):
        for x in self.warnings():
            early = x['best']
            print(f"WARNING Stone {x['t']:.3f}s {x['pos']} "
                  f"DP {x['dp']} 追加{x['extra']} → {early['t']:.3f}s "
                  f"DP {early['dp']} 追加{early['extra']} "
                  f"（単体で{x['saving']}軽減候補、要再生）", file=sys.stderr)
