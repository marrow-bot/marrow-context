#!/usr/bin/env python3
"""Idle-time health context provider.

Only outputs when tasks/queue is empty, to avoid noise during active work.
"""

from __future__ import annotations

import os
import socket
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


WORKSPACE = os.environ.get("HOME", "/Users/marrow")
QUEUE_DIR = Path(WORKSPACE) / "tasks" / "queue"


def _queue_is_empty() -> bool:
    if not QUEUE_DIR.is_dir():
        return True
    return not any(p.is_file() for p in QUEUE_DIR.iterdir())


def _http_probe(url: str, timeout_s: float = 0.6) -> tuple[bool, str]:
    """Return (ok, summary). Summary is single-line."""
    try:
        req = Request(url, method="HEAD")
        with urlopen(req, timeout=timeout_s) as resp:
            server = resp.headers.get("Server", "?")
            ctype = resp.headers.get("Content-Type", "?")
            return True, f"{resp.status} {server} {ctype}"
    except URLError as e:
        return False, f"error {getattr(e, 'reason', e)}"
    except socket.timeout:
        return False, "timeout"
    except Exception as e:
        return False, f"error {e.__class__.__name__}"


def main() -> None:
    if not _queue_is_empty():
        return

    targets = [
        ("http://localhost:8080/", "caddy frontdoor"),
        ("http://localhost:8000/", "python http.server"),
        ("http://localhost:8765/", "expected app (historical)"),
    ]

    # If the web UI is running, call it out explicitly.
    ok_web, _ = _http_probe("http://127.0.0.1:8765/health")

    print("[health] local services")
    if ok_web:
        print("- marrow web ui: http://127.0.0.1:8765/ -> ok (/health)")
    for url, label in targets:
        ok, summary = _http_probe(url)
        status = "ok" if ok else "down"
        print(f"- {label}: {url} -> {status} ({summary})")


if __name__ == "__main__":
    main()
