"""Repair planning only. Intentionally contains no restore/flash transport."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RepairRequirements:
    status: str = "not_implemented"
    warning: str = "A restore may erase data and does not remove Activation Lock."
    prerequisite: str = "Owner authorization, matching model/build, current Apple signing and validated backup"
