"""Runs checks; a crashing check becomes a result instead of ending startup."""
from __future__ import annotations

import logging
from typing import Callable

from core.config import Config
from diagnostics.result import CheckResult, Status

log = logging.getLogger(__name__)
Check = Callable[[Config], CheckResult]


def run_check(check: Check, config: Config, critical: bool = False) -> CheckResult:
    try:
        return check(config)
    except Exception as exc:
        log.exception("Diagnostic %s crashed", check.__name__)
        return CheckResult(check.__name__.removeprefix("check_"), Status.UNAVAILABLE,
                           f"check crashed: {exc}", critical)
