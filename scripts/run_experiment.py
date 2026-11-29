"""Run one experiment from a JSON config in eval/experiments/ and save per-run results under eval/results/.

Examples:
    python scripts/run_experiment.py eval/experiments/e1_cost_justification.json
    python scripts/run_experiment.py eval/experiments/e1_cost_justification.json --smoke 3

--smoke N runs only N development cases once (never the held-out set) into eval/results/<id>_smoke/.
Completed condition runs are reused on restart; pass --no-resume to repeat them.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from marketmind.experiments import RESULTS_DIR, run_experiment
from marketmind.settings import EVAL_DIR, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--only", nargs="*", help="Run only these condition names.")
    parser.add_argument("--smoke", type=int, metavar="N", help="Debug run on N development cases; held-out is not used.")
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    load_config()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    template = config.get("per_lesson_template")
    if template:
        playbook = json.loads((EVAL_DIR.parent / template["playbook"]).read_text(encoding="utf-8"))
        for lesson in playbook["lessons"]:
            config["conditions"].append(
                {**template, "name": f"lesson_{lesson['lesson_id']}_only", "lesson_ids": [lesson["lesson_id"]]}
            )
    summary = run_experiment(
        config,
        workers=args.workers,
        resume=not args.no_resume,
        only=set(args.only) if args.only else None,
        limit=args.smoke,
        split_override="dev" if args.smoke else None,
    )
    suffix = "_smoke" if args.smoke else ""
    out = RESULTS_DIR / f"{config['id']}{suffix}" / "summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
