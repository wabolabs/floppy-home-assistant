#!/usr/bin/env python3
"""Fail when a release tag does not match manifest.json (SemVer)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

MANIFEST = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "floppy"
    / "manifest.json"
)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check_version.py <tag>", file=sys.stderr)
        return 2
    tag = sys.argv[1].removeprefix("v")
    version = json.loads(MANIFEST.read_text())["version"]
    if tag != version:
        print(
            f"tag {tag!r} does not match manifest version {version!r}", file=sys.stderr
        )
        return 1
    print(f"tag {tag} matches manifest version")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
