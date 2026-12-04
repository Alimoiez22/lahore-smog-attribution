"""data/manifest.json: one entry per input file with source URL, date range, rows and SHA-256."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from smog.config import ROOT

MANIFEST = ROOT / "data" / "manifest.json"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(path: Path, source: str, start: str, end: str, rows: int, licence: str) -> None:
    """Add or replace the manifest entry for `path` (stored relative to the repo root)."""
    entries = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    rel = path.resolve().relative_to(ROOT).as_posix()
    entries[rel] = {
        "source": source,
        "start": start,
        "end": end,
        "rows": rows,
        "sha256": sha256_of(path),
        "licence": licence,
        "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(sorted(entries.items())), indent=2) + "\n")


def verify() -> list[str]:
    """Return the files whose current SHA-256 differs from the manifest (missing files included)."""
    if not MANIFEST.exists():
        return ["data/manifest.json is missing"]
    bad = []
    for rel, meta in json.loads(MANIFEST.read_text()).items():
        p = ROOT / rel
        if not p.exists() or sha256_of(p) != meta["sha256"]:
            bad.append(rel)
    return bad
