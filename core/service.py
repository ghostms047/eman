"""Base contract for long-running subsystems."""
from __future__ import annotations

from abc import ABC, abstractmethod


class Service(ABC):
    name: str = "service"
    critical: bool = False

    @abstractmethod
    def start(self) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...
