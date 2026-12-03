"""Offline self-check: static dependency scan plus recorded runtime violations."""
from __future__ import annotations

from pathlib import Path

from offline.dependency_checker import scan
from offline.network_guard import NetworkGuard


def report(root: Path, guard: NetworkGuard | None = None) -> list[str]:
    """Return a list of problems; an empty list means none were found."""
    problems = [f"{f.file}:{f.line} imports {f.module}" for f in scan(root)]
    if guard:
        problems += [f"blocked {v.operation} {v.target} from {v.caller}" for v in guard.violations]
    return problems
