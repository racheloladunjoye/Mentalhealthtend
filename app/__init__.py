"""Load a local .env file (if present) before anything reads configuration.

Real environment variables always win over the file. The file is git-ignored
and must never be committed.
"""
import os
from pathlib import Path

_env = Path(__file__).resolve().parent.parent / ".env"
if _env.is_file() and not os.environ.get("TEND_NO_DOTENV"):
    for line in _env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        if value and not os.environ.get(key.strip()):
            os.environ[key.strip()] = value
