"""Create .env from .env.example and generate the local secrets (JWT_SECRET, POSTGRES_PASSWORD).

    python scripts/init_env.py

Safe to re-run: existing values in .env are never overwritten, and keys added to
.env.example later are appended. The file is written with owner-only permissions.
"""

from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE, ENV = ROOT / ".env.example", ROOT / ".env"
GENERATED = {
    "JWT_SECRET": lambda: secrets.token_urlsafe(48),
    "POSTGRES_PASSWORD": lambda: secrets.token_urlsafe(24),
}
LINE = re.compile(r"^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$")


def value_of(raw: str) -> str:
    """Strip an inline ' # comment' from an unquoted value."""
    if raw.startswith(("'", '"')):
        return raw
    return re.split(r"(?:^|\s+)#", raw, maxsplit=1)[0].strip()


def main() -> None:
    example = EXAMPLE.read_text().splitlines()
    current = ENV.read_text().splitlines() if ENV.exists() else []
    existing = {m[1]: value_of(m[2]) for line in current if (m := LINE.match(line))}

    out = current[:] if current else []
    if not current:
        for line in example:
            m = LINE.match(line)
            out.append(f"{m[1]}={value_of(m[2])}" if m else line)
    else:  # append keys that appeared in .env.example since .env was made
        for line in example:
            m = LINE.match(line)
            if m and m[1] not in existing:
                out.append(f"{m[1]}={value_of(m[2])}")

    made = []
    for i, line in enumerate(out):
        m = LINE.match(line)
        if m and m[1] in GENERATED and not value_of(m[2]):
            out[i] = f"{m[1]}={GENERATED[m[1]]()}"
            made.append(m[1])

    ENV.write_text("\n".join(out) + "\n")
    os.chmod(ENV, 0o600)
    print(f"{ENV} ready" + (f"; generated {', '.join(made)}" if made else ""))
    missing = [m[1] for line in out if (m := LINE.match(line)) and not value_of(m[2])]
    if missing:
        print("still empty (fill these in):", ", ".join(missing))


if __name__ == "__main__":
    main()
