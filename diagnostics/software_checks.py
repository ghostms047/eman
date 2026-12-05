"""Checks for local models, database and engines."""
from __future__ import annotations

import sqlite3

from core.config import Config
from diagnostics.result import CheckResult, Status


def check_database(config: Config) -> CheckResult:
    try:
        path = config.path("memory.database_path")
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path)
        try:
            row = connection.execute("PRAGMA quick_check").fetchone()
        finally:
            connection.close()
    except (OSError, sqlite3.Error) as exc:
        return CheckResult("database", Status.UNAVAILABLE, str(exc), critical=True)
    if row[0] != "ok":
        return CheckResult("database", Status.UNAVAILABLE, f"integrity: {row[0]}", critical=True)
    return CheckResult("database", Status.OK, str(path.name))


def check_ai_model(config: Config) -> CheckResult:
    path = config.path("ai.model_path")
    if not path.is_file():
        return CheckResult("ai_model", Status.UNAVAILABLE, f"missing {config.get('ai.model_path')}")
    return CheckResult("ai_model", Status.NOT_IMPLEMENTED, "file present; inference not built yet")


def _engine(config: Config, name: str) -> CheckResult:
    path = config.path(f"voice.{name}.model_path")
    if not path.exists():
        return CheckResult(name, Status.UNAVAILABLE, "model files missing")
    return CheckResult(name, Status.NOT_IMPLEMENTED, "files present; engine not built yet")


def check_stt(config: Config) -> CheckResult:
    return _engine(config, "stt")


def check_tts(config: Config) -> CheckResult:
    return _engine(config, "tts")


def check_face_renderer(config: Config) -> CheckResult:
    return CheckResult("face_renderer", Status.NOT_IMPLEMENTED, "animation core built; no on-screen renderer")
