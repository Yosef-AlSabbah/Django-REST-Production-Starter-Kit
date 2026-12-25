#!/usr/bin/env python3
"""Create .env from .env.example with a random value for every secret."""

import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = "change-me"


def render(template: str) -> str:
    """Replace the value of every placeholder assignment."""
    lines = []
    for line in template.splitlines():
        name, separator, value = line.partition("=")
        if separator and value == PLACEHOLDER and not name.startswith("#"):
            line = f"{name}={secrets.token_urlsafe(64 if name == 'SECRET_KEY' else 32)}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def main() -> int:
    target = ROOT / ".env"
    content = render((ROOT / ".env.example").read_text(encoding="utf-8"))
    try:
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print(f"{target} already exists; nothing was changed.", file=sys.stderr)
        return 1
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(content)
    print(f"Created {target} with new secrets. Review ALLOWED_HOSTS and email.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
