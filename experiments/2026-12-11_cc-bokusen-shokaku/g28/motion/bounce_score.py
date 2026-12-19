import sys
sys.path.insert(0,"g28/motion")
import primary_score as ps
MODES=tuple(a+"-"+b for a in ("tile","nerve","local") for b in ("primary","bounce"))
if __name__=="__main__":
    ps.MODES=("tile",)+MODES
    ps.dump(ps.Path(sys.argv[2]),ps.evaluate(ps.Path(sys.argv[1])))
