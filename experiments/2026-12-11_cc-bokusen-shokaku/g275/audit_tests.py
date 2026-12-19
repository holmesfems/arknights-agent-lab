"""Run prior assertions unchanged in the requested model's interpreter."""
from pathlib import Path
import sys,runpy
if sys.argv[1]=='Q':
    import shoal as candidate
elif sys.argv[1]=='P':
    import prts_model as candidate
else:
    import inscription as candidate
sys.modules['battle']=candidate.engine
sys.argv=['check.py','--full']
runpy.run_path(str(Path(__file__).with_name('check.py')),run_name='__main__')

