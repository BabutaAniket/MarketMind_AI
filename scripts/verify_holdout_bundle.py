"""Verify a protected holdout bundle against the checksums frozen in eval_manifest.json.

Usage: python scripts/verify_holdout_bundle.py [bundle_dir]
Needs only the standard library, so an evaluator can run it on a clean machine before copying
the files into data/evaluation_holdout (or pointing MARKETMIND_HOLDOUT_DIR at them).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "scripts" / "eval" / "eval_manifest.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    bundle = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "evaluation_holdout"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    checks = {
        "golden_holdout.jsonl": manifest.get("held_out_sha256"),
        "redteam_holdout.jsonl": manifest.get("red_team_held_out_sha256"),
    }
    failed = False
    for name, expected in checks.items():
        path = bundle / name
        if not path.is_file():
            print(f"MISSING  {name}")
            failed = True
            continue
        actual = digest(path)
        rows = sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
        status = "OK      " if actual == expected else "MISMATCH"
        failed |= actual != expected
        print(f"{status} {name}  rows={rows}  sha256={actual}")
    print("Bundle verified." if not failed else "Bundle verification FAILED.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
