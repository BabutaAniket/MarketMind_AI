"""Evaluate Recall@5 across every checked-in sample company profile."""

from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    with TemporaryDirectory(prefix="marketmind-retrieval-all-samples-") as data_dir:
        os.environ["DATA_DIR"] = data_dir

        import marketmind.retrieval as retrieval
        from marketmind.memory_store import write_json
        from marketmind.retrieval_evaluation import run_all_samples_retrieval_evaluation
        from marketmind.settings import EVAL_DIR

        # Keep model weights in the normal cache while isolating benchmark indexes.
        retrieval.OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "output"
        try:
            report = run_all_samples_retrieval_evaluation()
            report_path = EVAL_DIR / "retrieval_all_samples_report.json"
            write_json(report_path, report)
            print(
                json.dumps(
                    {
                        "profiles": report["sample_profiles"],
                        "queries": report["query_count"],
                        "labeled_passages": report["labeled_passages"],
                        "before_recall_at_5": report["before"]["recall"],
                        "after_recall_at_5": report["after"]["recall"],
                        "change": report["change"],
                        "per_company": {
                            company: {
                                "queries": values["query_count"],
                                "before": values["before"]["recall"],
                                "after": values["after"]["recall"],
                            }
                            for company, values in report["by_company"].items()
                        },
                        "report": str(report_path),
                    },
                    indent=2,
                )
            )
        finally:
            for _, client in retrieval._VECTOR_STORES.values():
                client.close()
            retrieval._VECTOR_STORES.clear()


if __name__ == "__main__":
    main()
