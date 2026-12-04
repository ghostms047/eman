"""Blocks and records non-local network access made through Python's socket module.

Scope: this catches accidental dependencies in Python code. Native extensions
and child processes can bypass it. The hard guarantee must come from the OS
(see scripts/eman.service).
"""
from __future__ import annotations

import ipaddress
import logging
import socket
import threading
import traceback
from dataclasses import dataclass
from typing import Any, Callable

log = logging.getLogger(__name__)


class NetworkBlockedError(OSError):
    pass


@dataclass(frozen=True)
class Violation:
    operation: str
    target: str
    caller: str


class NetworkGuard:
    _active: "NetworkGuard | None" = None

    def __init__(self, allow_loopback: bool = True,
                 on_violation: Callable[[Violation], None] | None = None) -> None:
        self.allow_loopback = allow_loopback
        self.on_violation = on_violation
        self.violations: list[Violation] = []
        self._originals: dict[str, Any] = {}
        self._lock = threading.Lock()

    def install(self) -> None:
        if NetworkGuard._active is not None:
            raise RuntimeError("A network guard is already installed")
        guard = self
        cls = socket.socket
        self._originals = {n: getattr(cls, n) for n in ("connect", "connect_ex", "sendto")}
        self._had_own = {n: n in cls.__dict__ for n in self._originals}
        self._originals_dns = {n: getattr(socket, n) for n in ("getaddrinfo", "gethostbyname", "gethostbyname_ex")}
        originals = self._originals

        def connect(sock, address):
            guard._check(sock.family, "connect", address)
            return originals["connect"](sock, address)

        def connect_ex(sock, address):
            guard._check(sock.family, "connect_ex", address)
            return originals["connect_ex"](sock, address)

        def sendto(sock, data, *args):
            guard._check(sock.family, "sendto", args[-1])
            return originals["sendto"](sock, data, *args)

        for name, func in (("connect", connect), ("connect_ex", connect_ex), ("sendto", sendto)):
            setattr(cls, name, func)

        def wrap_dns(name, original):
            def lookup(host, *args, **kwargs):
                if host is not None and not guard._is_local(host):
                    guard._block(name, str(host))
                return original(host, *args, **kwargs)
            return lookup

        for name, original in self._originals_dns.items():
            setattr(socket, name, wrap_dns(name, original))
        NetworkGuard._active = self

    def uninstall(self) -> None:
        if NetworkGuard._active is not self:
            return
        for name, original in self._originals.items():
            if self._had_own[name]:
                setattr(socket.socket, name, original)
            else:
                delattr(socket.socket, name)
        for name, original in self._originals_dns.items():
            setattr(socket, name, original)
        NetworkGuard._active = None

    def _is_local(self, host: Any) -> bool:
        if isinstance(host, bytes):
            host = host.decode(errors="replace")
        if not self.allow_loopback:
            return False
        if host in ("", "localhost"):
            return True
        try:
            return ipaddress.ip_address(host.split("%")[0]).is_loopback
        except ValueError:
            return False

    def _check(self, family: int, operation: str, address: Any) -> None:
        if family not in (socket.AF_INET, socket.AF_INET6):
            return
        if not self._is_local(address[0]):
            self._block(operation, f"{address[0]}:{address[1]}")

    def _block(self, operation: str, target: str) -> None:
        frames = traceback.extract_stack()[:-3]
        caller = f"{frames[-1].filename}:{frames[-1].lineno}" if frames else "unknown"
        violation = Violation(operation, target, caller)
        with self._lock:
            self.violations.append(violation)
        log.error("Blocked network access: %s %s (from %s)", operation, target, caller)
        if self.on_violation:
            self.on_violation(violation)
        raise NetworkBlockedError(f"Offline mode: {operation} to {target} is blocked")
