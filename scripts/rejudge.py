"""Re-judge every saved clean-case output with the current (calibrated) rubric so all experiments share one judge.

Generation and judging are separate steps: result files keep the generated drafts and evidence, so the judge can be
improved on development data and then applied uniformly. The earlier judgement is kept as judge_v1.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

from marketmind.experiments import (
    JUDGE_MODEL,
    RESULTS_DIR,
    RUBRIC_VERSION,
    judge_output,
    read_jsonl_file,
    summarise,
)
from marketmind.settings import EVAL_DIR, load_config


def main() -> int:
    load_config()
    cases = {c["case_id"]: c for c in read_jsonl_file(EVAL_DIR / "golden_set.jsonl")}
    for path in sorted(RESULTS_DIR.glob("*/*.r*.json")):
        if "_smoke" in path.parent.name:
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("judge_rubric_version") == RUBRIC_VERSION:
            continue
        targets = [r for r in record["rows"] if r["kind"] == "clean" and r["status"] == "awaiting_approval"]

        def rejudge(row):
            try:
                new = judge_output(cases[row["case_id"]], row, JUDGE_MODEL)
            except Exception as exc:  # noqa: BLE001
                row["judge_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
                return
            row["judge_v1"] = row.get("judge")
            row["judge"] = new
            row.pop("judge_error", None)

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(rejudge, targets))
        record["summary"] = summarise(record["rows"])
        record["judge_rubric_version"] = RUBRIC_VERSION
        path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"re-judged {path.parent.name}/{path.name}: {len(targets)} outputs", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
