"""Local JSON persistence for interactive quotation sessions."""

import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from tempfile import gettempdir
from threading import Lock

STORE = Path(
    os.environ.get("SESSION_STORE", Path(gettempdir()) / "tolerance-sessions")
)
_LOCKS = {}
_LOCKS_GUARD = Lock()


@contextmanager
def locked(session_id):
    with _LOCKS_GUARD:
        lock = _LOCKS.setdefault(session_id, Lock())
    with lock:
        yield


def load(session_id):
    if not re.fullmatch(r"[a-f0-9]{32}", session_id):
        raise ValueError("Invalid or unknown session")
    path = STORE / f"{session_id}.json"
    if not path.is_file():
        raise ValueError("Session not found")
    return json.loads(path.read_text(encoding="utf8"))


def save(session):
    STORE.mkdir(parents=True, exist_ok=True)
    path = STORE / f"{session['id']}.json"
    staged = path.with_suffix(".tmp")
    staged.write_text(json.dumps(session, ensure_ascii=False), encoding="utf8")
    staged.replace(path)
