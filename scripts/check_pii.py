"""Lightweight PII check for staged/tracked files."""

import re
import sys
from pathlib import Path

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.com\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s\-()]{8,}\d")

# Files that legitimately contain example placeholders or test fixtures
ALLOWLIST_PREFIXES = (
    "knowledge/example/",
    "tests/",
    "samples/",
)


def main(files: list[str]) -> int:
    failed = False
    for f in files:
        norm = f.replace("\\", "/")
        if norm.startswith(ALLOWLIST_PREFIXES):
            continue
        path = Path(f)
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if EMAIL_RE.search(line):
                print(f"[PII] Potential email in {f}:{i}")
                failed = True
            if "discord.com/api/webhooks/" in line and "YOUR_WEBHOOK_ID" not in line:
                print(f"[SECRET] Real Discord webhook in {f}:{i}")
                failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
