"""Narrow g28's offline VDI extractor to the stage roster, in a separate process."""
import sys,json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,'g28/motion')
import mumu_extract as mm
def main():
    root=Path(__file__).parent
    enemies=json.loads((root/'stage.json').read_text('utf8'))['enemies']
    names=['char_2023_ling','char_4039_horn','char_4109_baslin','token_10020_ling_soul3']
    mm.f=SimpleNamespace(battle=SimpleNamespace(DATA=dict(enemies=enemies),OPS={k:dict(id=k) for k in names}))
    mm.open_image(sys.argv[2])
    result=mm.scan("com.YoStarJP.Arknights" if "--jp" in sys.argv else "com.hypergryph.arknights",True)
    Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
if __name__=='__main__':main()
