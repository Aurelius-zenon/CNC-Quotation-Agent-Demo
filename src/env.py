"""Load a local .env file into os.environ without overriding existing values.

Keeps secrets out of the repo (.env is gitignored) and lets the demo pick up
DASHSCOPE_API_KEY / AWS creds from a single file. Never overwrites a variable
that is already set in the real environment.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv(path: Path | None = None) -> None:
    target = path or (ROOT / ".env")
    if not target.exists():
        return
    for line in target.read_text(encoding="utf8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
