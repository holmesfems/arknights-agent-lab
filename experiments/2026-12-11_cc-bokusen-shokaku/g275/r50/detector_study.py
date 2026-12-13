"""Full post-analysis replication, separate interpreter from the other scenarios."""
from model import battle, ROOT
from g275.detectors import detectors
from study import assess, batch, save
import hashlib

battle.Stage = detectors(battle.Stage)

if __name__=="__main__":
    save("detector_sha",hashlib.sha256((ROOT/"g275/detectors.py").read_bytes()).hexdigest())
    assess("C",27597,detail="C_plus_collapse")
    batch([(tag,"C",seeds,{}) for tag,seeds in
           [("common_plus",range(2000,2256)),("fresh_plus",range(27500,27628))]],"plus_full")

