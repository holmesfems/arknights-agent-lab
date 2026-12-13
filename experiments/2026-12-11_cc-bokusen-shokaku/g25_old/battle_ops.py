"""Offline pre-contract profiles. See OPS.md for assumptions and provenance."""

from functools import lru_cache
import json
from pathlib import Path

from lab_routes import RULES

OPS = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))
DEFAULTS = dict(
    targets=1, hits=1, splash=0, bind=0, slow=1, slow_time=0, stun=0, stealth=False,
    dp_hit=0, dp_cast=0, dp_kill=0, dp_total=0, refund=0, full_refund=False,
    first_cd_factor=1, steal=0, steal_speed=0, steal_cap=0, aura=1,
    element=0, element_near=0, element_radius=0, element_tick=0, element_elite=1,
    element_retaliate=0, cage=False, burst_rate=1, burst_aspd=0, burst_scale=1,
    paralyze=0, chain=0, retain=0, regen=0, fragile=0, pulse_bind=0, pulse=0,
    taunt=0, free_slot=False, duration=0, initial=0, need=0, recovery="passive", auto=False,
)


def cost(name, count=0, contract="five"):
    """Opening squad assumptions. Count prior deployments, not retreats. Before swap."""
    if type(count) is not int or count < 0 or contract not in ("five", "seven"):
        raise ValueError("invalid deployment count or contract")
    op = OPS[name]
    price = op["cost"]
    if op["job"] in ("術師", "特殊"):
        price *= RULES["caster_specialist_cost"]
    if contract == "five":
        if op["job"] == "先鋒":
            price -= OPS["ズィマー"]["traits"]["vanguard_discount"]
        if name in ("ミュルジス", "マゼラン"):
            rhine = OPS["ミュルジス"]["traits"]
            price -= rhine["rhine_discount"]
            if not count:
                price -= rhine["rhine_first"]
    return price * (2 + min(count, 2)) // 2


def profile(name, slot, active=False, module=None):
    """Return an isolated flat record. Slot 0 means basic attacks, '' means no module."""
    if type(slot) is not int or not 0 <= slot <= len(OPS[name]["skills"]):
        raise ValueError(f"invalid skill slot {name} {slot}")
    return _resolve(name, slot, active, module).copy()


@lru_cache(maxsize=512)
def _resolve(name, slot, active, module):
    spec = OPS[name]
    module = spec["module"] if module is None else module
    if module and module not in spec["modules"]:
        raise ValueError(f"unknown module {name} {module}")
    skill = spec["skills"][slot - 1] if slot else {}
    result = DEFAULTS.copy()
    for layer in (spec, spec["traits"], spec["modules"].get(module, {}), skill,
                  skill.get("active", {}) if active else {}):
        for key, value in layer.items():
            if key in ("skills", "modules", "traits", "active"):
                continue
            if key.endswith("_add"):
                stat = key[:-4]
                dest = "defense" if stat == "def" else stat
                result[dest] += value
            elif key.endswith("_mul"):
                stat = key[:-4]
                dest = "defense" if stat == "def" else stat
                result[dest] *= value
            else:
                result[key] = value
    result["module"] = module
    result["interval"] = (result["interval"] + result.get("interval_delta", 0)) * 100 / result["speed"]
    result["initial"] = min(result["need"], result["initial"] + result.get("self_sp", 0))
    return result
