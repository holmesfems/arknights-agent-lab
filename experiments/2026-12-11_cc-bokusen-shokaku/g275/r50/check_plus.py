"""Check conditional 12-member plans under the late correction."""
from detector_study import battle
from model import OUT, inputs
from reduce import remove, ASC, EY
from study import read, assess, save, batch

if __name__=="__main__":
    plans = dict(full=inputs(), remove=remove(ASC), late=read(OUT/"late_plan.json"), bench=remove(EY))
    batch([(name,"C",range(28000,28016),dict(p=p)) for name,p in plans.items()], "confirm_plus")
    assess("C",27597,p=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value="Camp")])),detail="C_plus_checked")
