"""Redirect only the module and the stored evaluation, optionally the input for AT5/6."""
import sys
from pathlib import Path
src=Path('claude_review_g275_out/accept_g3.py')
s=src.read_text('utf8').replace("ROOT/'g275'","ROOT/'g28'").replace("ROOT/'g275/eval'","ROOT/'g28/eval'")
s=s.replace("'Q_validation.json','Q_development.json'","'R_validation.json','R_development.json'")
if '--center' in sys.argv:
    sys.argv.remove('--center')
    s=s.replace('g275/search/bridge_wide.json','g28/plans/center.json')
assert sys.argv[1] in ('R','R1')
if sys.argv[1]=='R1':
    import replay
    replay.install(legacy=True)
exec(compile(s,str(src),'exec'))
