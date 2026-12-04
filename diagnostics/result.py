from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Status(Enum):
    OK = "ok"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    NOT_IMPLEMENTED = "not implemented"


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str
    critical: bool = False
