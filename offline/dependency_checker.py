"""Static scan for imports that suggest a network or cloud dependency."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

BANNED = frozenset({"requests", "httpx", "aiohttp", "urllib3", "openai", "anthropic", "cohere",
                    "firebase_admin", "supabase", "boto3", "google", "websockets", "ftplib", "smtplib"})
BANNED_DOTTED = ("urllib.request", "http.client")
SKIP_ANYWHERE = frozenset({".git", ".venv", "__pycache__"})
SKIP_TOP_LEVEL = frozenset({"build", "data", "models", "tests"})


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    module: str


def _is_banned(module: str) -> bool:
    return module.split(".")[0] in BANNED or any(
        module == d or module.startswith(d + ".") for d in BANNED_DOTTED)


def scan(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        if SKIP_ANYWHERE.intersection(relative.parts) or relative.parts[0] in SKIP_TOP_LEVEL:
            continue
        try:
            tree = ast.parse(path.read_bytes(), filename=str(path))
        except SyntaxError as exc:
            findings.append(Finding(str(relative), exc.lineno or 0, "<unparseable>"))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            else:
                continue
            if bad := next((n for n in names if _is_banned(n)), None):
                findings.append(Finding(str(relative), node.lineno, bad))
    return findings
