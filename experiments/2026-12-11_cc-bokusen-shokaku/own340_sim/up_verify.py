"""Replay the upward-facing opening without touching the live plan."""
from own340_sim.up14 import finalplan, sim16, Video2, TRAG


if __name__ == '__main__':
    s = sim16(finalplan(), 108602, 238.6, Video2)
    print(s.t, s.kills, s.dp)
    assert s.t == 238.6 and not s.errors and not s.leaks and (3, 2) in s.stage.ridges
    assert s.units[TRAG]['facing'] == 'up'
    assert any(a['event'] == 'kill' and a.get('id') == 29 and a['t'] < 141.7 for a in s.log)
