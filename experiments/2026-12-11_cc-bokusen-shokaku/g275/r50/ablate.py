"""Supplementary sensitivity, fixed strata are descriptive only."""
from model import OUT
from study import batch, read, assess

if __name__ == "__main__":
    assess("C",27597,detail="C_contact")
    assess("C",2000,detail="C_collapse")
    variants = dict(base={},no_pull=dict(pull=False),hp3=dict(cage_contract=False),
        legacy_fish=dict(surface=False),legacy_guard=dict(protect=False),
        two_old=dict(cage_contract=False,pull=False),
        neutral=dict(cage_ally=False),late=dict(snapshot=False),no_rank=dict(rerank=False),
        no_falls=dict(falls=False),required=dict(wait_for_extra_fish=True))
    batch([(k,"C",range(2000,2072),v) for k,v in variants.items()],"ablation")
    selected = [2065,27597]
    variants.update(noise05=dict(radius=.05),noise10=dict(radius=.1),hz5=dict(hz=5),
        hz20=dict(hz=20),hz30=dict(hz=30))
    batch([(k,"C",selected,v) for k,v in variants.items()],"chosen")

