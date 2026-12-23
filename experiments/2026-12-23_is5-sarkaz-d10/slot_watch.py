"""Watch free deployment slots in sampled battle HUDs. No device access."""
from dataclasses import dataclass


@dataclass
class SlotWatch:
    """Use a fresh watcher for each interval of uninterrupted battle.

    Confirm a baseline and each change on two successive samples. A higher
    reading asks for review. It does not identify a unit or the cause.
    """

    baseline: int | None = None
    previous: int | None = None

    def check(self, free: int | None) -> str | None:
        if type(free) is not int or free < 0:
            self.previous = None
            return None
        repeated = self.previous == free
        self.previous = free
        if not repeated:
            return None
        if self.baseline is None or free < self.baseline:
            self.baseline = free
        if free > self.baseline:
            return f"slots {self.baseline}->{free}"
        return None
