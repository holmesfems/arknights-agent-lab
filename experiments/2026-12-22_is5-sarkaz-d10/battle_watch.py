"""Stop a battle wait on a HUD change. Pure Python, no inputs or device access."""
from dataclasses import dataclass


@dataclass
class LifeWatch:
    """One instance per reviewed interval, baseline from its first battle frame."""

    baseline: int | None = None
    missing: int = 0

    def check(self, life: int | None) -> str | None:
        """Return a reason to pause and recheck, or None to continue observing."""
        if type(life) is not int or life < 0:
            self.missing += 1
            return "life unreadable" if self.missing >= 3 else None
        self.missing = 0
        if self.baseline is None:
            self.baseline = life
        if life == 0 or life < self.baseline:
            return f"life {self.baseline}->{life}"
        return None
