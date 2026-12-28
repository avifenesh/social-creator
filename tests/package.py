"""Verify install files before release. Pass --write when intentionally updating manifest.json."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = (
    "install.py",
    "v1-manifest.json",
    "v1.1-manifest.json",
    "v1.2-manifest.json",
    "v1.3-manifest.json",
    "v1.3.1-manifest.json",
    "setup.sh",
    "setup.ps1",
    "SETUP.md",
    "prompt-he.txt",
    "prompt-en.txt",
)


def manifest():
    files = [ROOT / f for f in TOP] + [
        f
        for f in (ROOT / "app").rglob("*")
        if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store"
    ]
    records = {}
    for f in sorted(files, key=lambda path: path.relative_to(ROOT).as_posix()):
        if f.is_symlink() or not f.resolve().is_relative_to(ROOT):
            sys.exit(f"Only regular files can be distributed: {f}")
        records[f.relative_to(ROOT).as_posix()] = hashlib.sha256(
            f.read_bytes()
        ).hexdigest()
    return json.dumps(records, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    path = ROOT / "manifest.json"
    expected = manifest()
    if parser.parse_args().write:
        path.write_bytes(expected.encode())
    if path.read_bytes() != expected.encode():
        sys.exit(
            "The file list or contents changed. Check the difference before updating the manifest."
        )
    print("Validated", len(json.loads(expected)), "install files")
