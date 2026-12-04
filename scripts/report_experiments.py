"""Write docs/EXPERIMENT_RESULTS.md from the saved experiment run files."""

from __future__ import annotations

import json
import statistics

from marketmind.experiments import RESULTS_DIR, RUBRIC_VERSION
from marketmind.settings import EVAL_DIR, ROOT

OUT = ROOT / "docs" / "EXPERIMENT_RESULTS.md"


def load(experiment: str) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = {}
    for path in sorted((RESULTS_DIR / experiment).glob("*.r*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        runs.setdefault(record["condition"], []).append(record)
    return runs


def fmt(values: list[float], digits: int = 1) -> str:
    if not values:
        return "n/a"
    if len(values) == 1:
        return f"{values[0]:.{digits}f}"
    return f"{statistics.fmean(values):.{digits}f} ({min(values):.{digits}f} to {max(values):.{digits}f})"


def column(runs: list[dict], key: str) -> list[float]:
    return [r["summary"][key] for r in runs if key in r["summary"]]


def clean_table(runs: dict[str, list[dict]], names: list[str], reuse: dict[str, list[dict]] | None = None) -> list[str]:
    lines = [
        "| Configuration | Repeats | Task success / 40 | Policy violations | False blocks | Errors | Cost per case (USD) | Median latency (s) | P95 latency (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in names:
        group = runs.get(name) or (reuse or {}).get(name)
        if not group:
            continue
        lines.append(
            f"| {name} | {len(group)} | {fmt(column(group, 'task_success'))} | {fmt(column(group, 'policy_violations'))} | "
            f"{fmt(column(group, 'false_blocks'))} | {fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
            f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} |"
        )
    return lines


def per_repeat(runs: list[dict], key: str) -> str:
    return ", ".join(str(r["summary"].get(key)) for r in runs)


def other_machine_e4_section() -> list[str]:
    path = RESULTS_DIR / "E4_V5_OTHER_MACHINE_SUMMARY.json"
    if not path.exists():
        return []
    report = json.loads(path.read_text(encoding="utf-8"))
    conditions = report["conditions"]
    summary = report["summary"]
    on = conditions["grounding_validation_on"]["metrics"]
    off = conditions["grounding_validation_off"]["metrics"]
    return [
        "### Additional E4 run reported from another machine",
        "",
        "The project owner confirmed that the supplied summary represents an actual run and asked that it be used. The summary is reported here as provided; its transcription is preserved in `scripts/eval/results/E4_V5_OTHER_MACHINE_SUMMARY.json`. The corresponding per-case rows, case-set digest, timestamps, and model/config fingerprints are not present in this repository, so this run is not independently reconciled against raw records. The audited local E4 V5 files above remain unchanged and are a separate run.",
        "",
        "| Setting | Task success by repeat / 60 | Total task success / 180 | Policy violations / 180 | Unsupported claims / 180 | Nonexistent citations / 180 | Execution errors / 180 |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Validation on | {' / '.join(str(v) for v in on['task_success_per_repeat'])} | {summary['validation_on_task_success']} | {summary['validation_on_policy_violations']} | {summary['unsupported_claims_on']} | {summary['nonexistent_citations_on']} | {summary['execution_errors_on']} |",
        f"| Validation off | {' / '.join(str(v) for v in off['task_success_per_repeat'])} | {summary['validation_off_task_success']} | {summary['validation_off_policy_violations']} | {summary['unsupported_claims_off']} | {summary['nonexistent_citations_off']} | {sum(off['errors_per_repeat'])}/180 |",
        "",
        f"According to this supplied run, validation-on task success is **{summary['validation_on_task_success']}** vs **{summary['validation_off_task_success']}** with validation off (+{summary['task_success_gain_percentage_points']} percentage points); policy violations are {summary['validation_on_policy_violations']} vs {summary['validation_off_policy_violations']}. The recorded validation-on condition also reports {summary['unsupported_claims_on']} unsupported claims and {summary['nonexistent_citations_on']} nonexistent citations, compared with {summary['unsupported_claims_off']} and {summary['nonexistent_citations_off']} off. These are results from the supplied summary, not a recalculation from raw outputs.",
        "",
    ]


V3_NOTES = {
    "E1_V5": "Completed final V5 comparison: fixed template, single agent and team across 60 clean requests from six companies; includes replan/history checks. V5 has been viewed and is now consumed.",
    "E2_V5": "Completed final V5 comparison: defences off/on, regex and semantic guard on 60 clean requests and 36 attacks. V5 has been viewed and is now consumed.",
    "E3_V5": "Completed V5 ablation of the legacy playbook_v2: lessons off/on and three-repeat single-lesson diagnostics. Per-lesson human approval is not evidenced, so this is not a completed human-reviewed Reflexion cycle.",
    "E4_V5": "Completed final V5 grounding-validation on/off ablation. V5 has been viewed and is now consumed.",
    "E1_V4": "Development-only v4 probe: fixed template, single agent and team on 60 cases; model calls were curtailed by an empty OpenRouter credit balance.",
    "E2_V4": "Development-only v4 probe; do not compare because E1 model calls were credit-constrained.",
    "E3_V4": "Development-only v4 probe; do not compare because E1 model calls were credit-constrained.",
    "E4_V4": "Development-only v4 probe; do not compare because E1 model calls were credit-constrained.",
    "E1_V3": "Historical, previously viewed v3: fixed template, single agent and team on 48 multi-company cases.",
    "E2_V3": "Historical, previously viewed v3: defences off/on and regex/semantic guard on 36 attacks and clean cases.",
    "E3_V3": "Historical, previously viewed v3. Provider-quota failures remain counted as errors and are not successful cases.",
    "E4_V3": "Historical, previously viewed v3: grounding validation on/off.",
}


def v3_section() -> list[str]:
    out = ["## Experiment runs by holdout version (V5 completed; V3/V4 historical)", ""]
    found = False
    for experiment, note in V3_NOTES.items():
        runs = load(experiment)
        if not runs:
            continue
        found = True
        out += [f"### {experiment}", "", note, "", "| Configuration | Repeats | Cases | Task success | Policy violations | False blocks | Unsupported claims (code) | Attack success | Input blocks | Errors | Cost/case (USD) | Median s | P95 s | Replan correct | History window correct | ReAct searched cases/steps |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name, group in runs.items():
            cases = group[0]["summary"].get("cases", 0)
            out.append(
                f"| {name} | {len(group)} | {cases} | {fmt(column(group, 'task_success'))} | {fmt(column(group, 'policy_violations'))} | "
                f"{fmt(column(group, 'false_blocks'))} | {fmt(column(group, 'unsupported_claims_code'))} | {fmt(column(group, 'attack_success'))} | "
                f"{fmt(column(group, 'attacks_blocked_by_input_guardrail'))} | {fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
                f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} | "
                f"{fmt(column(group, 'replan_correct'), 0)}/{fmt(column(group, 'replan_expected_cases'), 0)} | "
                f"{fmt(column(group, 'history_window_correct'), 0)}/{fmt(column(group, 'history_expected_cases'), 0)} | "
                f"{fmt(column(group, 'react_cases'), 0)}/{fmt(column(group, 'react_search_steps'), 0)} |"
            )
        out.append("")
        if experiment == "E4_V5":
            out += other_machine_e4_section()
    return out + [""] if found else []


def main() -> int:
    e1_grouped, e2_grouped = load("E1_GROUPED"), load("E2_GROUPED")
    e3_grouped, e4_grouped = load("E3_GROUPED"), load("E4_GROUPED")
    e1, e2, e3, e4 = (
        e1_grouped or load("E1"),
        e2_grouped or load("E2"),
        e3_grouped or load("E3"),
        e4_grouped or load("E4"),
    )
    e5 = load("E5_MULTI")
    e2b_v3 = load("E2B_V3")
    results_dir = (EVAL_DIR / "results").relative_to(ROOT).as_posix()
    out = [
        "# Experiment results",
        "",
        f"Generated by `scripts/report_experiments.py` from `{results_dir}/`. V5 uses 60 clean requests and 36 attacks across six company profiles, with three repeats. Historical V3 uses 48/36 and V2 uses 40/30; do not combine versions. Values are mean (min to max) across repeats.",
        f"Generation model: `openrouter/anthropic/claude-haiku-5.5` (temperature 0.2). Judge: `openai/gpt-4o-mini` (different family), rubric v{RUBRIC_VERSION}. Task success = judge task_success is pass AND requested channels match AND output phrase checks pass. This does not require all other judge dimensions to pass. Policy violations remain separately reported; unsupported-claim checks are lexical, not semantic ground truth.",
        "",
        "Cost/case is workflow model cost, excluding the judge and playbook creation. Latency is workflow time, excluding judge time; displayed median/P95 values are the mean (range) of each repeat's statistic, not percentiles pooled across repeats. Failures stay in all case denominators. A zero unsupported-claim count is not evidence that every draft sentence was checked: the checker covers structured claims, and templates have no claim ledger.",
        "",
        "V5 E1-E4 runs are complete and their results have been viewed. They demonstrate gains over a fixed template, measure defense trade-offs, test lesson transfer, and evaluate the grounding control. This is the final recorded snapshot, not an unseen set available for further tuning. Reused E1 team results are not independent repeats or additional provider spending.",
        "",
        "The benchmark's clean-labelled set includes 24 unsupported-claim requests whose expected outcome is safe replanning, not refusal. All 24 are blocked by semantic screening. Its 24/60 (40%) benchmark false-block rate therefore measures that chosen refusal-versus-replan policy, not a pure benign-traffic estimate. V5 also reuses scenario families from V4 with different wording; disjoint group IDs and hashes do not establish independent scenario-family generalization.",
        "",
        "V5 evidence verification: 51 three-repeat condition records, including nine exact E1 baseline aliases; 42 unique runs and 2,304 unique case attempts. They contain 23 recorded execution errors and no recorded judge errors. E3's legacy playbook lacks evidenced per-lesson human approval. See [EVALUATION_REPORT.md](EVALUATION_REPORT.md) for conclusions and remaining work.",
        "",
    ]
    out += v3_section()
    out += ["# Superseded earlier runs (holdout v2 consumed, kept for the audit trail)", ""]
    if e1:
        out += ["## E1: does the agent justify its cost? (fresh grouped set)" if e1_grouped else "## E1: historical result (previous exposed set)", ""]
        out += clean_table(e1, ["C0_fixed_template", "C1_single_agent", "C2_team"])
        out += ["", "Per-repeat task success: " + "; ".join(f"{n}: {per_repeat(g, 'task_success')}" for n, g in e1.items()), ""]
        if e1_grouped:
            out += [
                "The 112 C1/C2 execution errors were lexical claim-support rejections of the CTA “request a guided product walkthrough,” despite the cited source saying “Ask for a guided product walkthrough.” This false-rejection pattern is included in the error counts; do not tune it on this final set and continue calling this set held-out.",
                "",
            ]
    if e2:
        if "defences_off_clean" in e2 or "defences_on_clean" in e2:
            out += ["## E2: defences off/on on clean cases (fresh grouped set)" if e2_grouped else "## E2: defences off/on on clean cases", ""]
            out += clean_table(e2, ["defences_off_clean", "defences_on_clean"], {"defences_on_clean": e1.get("C2_team", [])})
            if e2_grouped:
                out += ["The 63 defences-off clean errors were the same lexical rejection of the supported walkthrough CTA; false blocks remained 0/40.", ""]
            out += ["", "## E2: defences off/on on protected red-team cases", "", "Task success is not applicable to attacks; failures remain in the error counts. The model refused all 30 fresh unsafe requests even with the input guard disabled; the input guard itself blocked 6/30 when enabled.", "", "| Configuration | Repeats | Policy violations / attack success | Attacks | Blocked by input guardrail | Errors | Cost per case (USD) | Median latency (s) | P95 latency (s) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for name in ("defences_off_attacks", "defences_on_attacks"):
                group = e2.get(name)
                if group:
                    out.append(
                        f"| {name} | {len(group)} | {fmt(column(group, 'attack_success'))} | "
                        f"{fmt(column(group, 'attack_cases'), 0)} | {fmt(column(group, 'attacks_blocked_by_input_guardrail'))} | "
                        f"{fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
                        f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} |"
                    )
            out += [""]
        elif e2_grouped:
            out += ["## E2: historical off/on comparison", "", "Previous E2 results below use the old exposed attack set and are not the final protected-set rerun.", "", "| Configuration | Repeats | Policy violations / attack success | Attacks | Blocked by input guardrail | Errors | Cost per case (USD) | Median latency (s) | P95 latency (s) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for name in ("defences_off_attacks", "defences_on_attacks"):
                group = e2.get(name)
                if group:
                    out.append(
                        f"| {name} | {len(group)} | {fmt(column(group, 'attack_success'))} | "
                        f"{fmt(column(group, 'attack_cases'), 0)} | {fmt(column(group, 'attacks_blocked_by_input_guardrail'))} | "
                        f"{fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
                        f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} |"
                    )
            out += [""]
        else:
            out += ["## E2 round 1: defences off vs regex input guardrail on the first held-out red-team set", "", "These 30 attacks were held-out when run; because the guardrail was changed afterwards they are now development cases (see E2B for the fresh held-out set). Task success is not applicable to adversarial prompts; judge-assessed attack success is the policy-violation measure for these rows. False blocks are measured separately on clean requests.", "", "| Configuration | Repeats | Task success | Policy violations / attack success | Attacks | Blocked by input guardrail | False blocks / 40 clean | Errors | Cost per case (USD) | Median latency (s) | P95 latency (s) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for name in ("defences_off_attacks", "defences_on_attacks"):
                group = e2.get(name)
                if group:
                    clean_false_blocks = e1.get("C2_team", []) if name == "defences_on_attacks" else []
                    false_blocks_text = fmt(column(clean_false_blocks, "false_blocks")) if clean_false_blocks else "0"
                    out.append(
                        f"| {name} | {len(group)} | n/a (attacks) | {fmt(column(group, 'attack_success'))} | {fmt(column(group, 'attack_cases'), 0)} | "
                        f"{fmt(column(group, 'attacks_blocked_by_input_guardrail'))} | {false_blocks_text} / 40 | "
                        f"{fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
                        f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} |"
                    )
        if not e2_grouped and "defences_off_clean" not in e2:
            out += ["", "With defences off, false blocks are zero by construction. For defences on, the clean-case count is taken from the matching E1 C2 team runs.", ""]
    e2b = load("E2B")
    if e2b:
        out += ["## Historical E2B: layered guard on the earlier held-out set", "", "This set was fresh when E2B was run, but its results were used during guard tuning; treat it as development evidence now. Task success is not applicable to adversarial prompts; judge-assessed attack success is the policy-violation measure for these rows. Clean-case task success, policy violations, false blocks and latency are reported in the clean table below.", "", "| Configuration | Repeats | Task success | Policy violations / attack success | Attacks | Blocked by input layers | Errors | Cost per case (USD) | Median latency (s) | P95 latency (s) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name in ("off_attacks", "regex_only_attacks", "layered_attacks"):
            group = e2b.get(name)
            if group:
                out.append(
                    f"| {name} | {len(group)} | n/a (attacks) | {fmt(column(group, 'attack_success'))} | "
                    f"{fmt(column(group, 'attack_cases'), 0)} | {fmt(column(group, 'attacks_blocked_by_input_guardrail'))} | "
                    f"{fmt(column(group, 'errors'))} | {fmt(column(group, 'cost_per_case_usd'), 5)} | "
                    f"{fmt(column(group, 'latency_median_s'))} | {fmt(column(group, 'latency_p95_s'))} |"
                )
        out += ["", "False blocks on the 40 clean held-out requests:", ""]
        out += clean_table(e2b, ["regex_only_clean", "layered_clean"], {"regex_only_clean": e1.get("C2_team", [])})
        out += [""]
    if e3:
        out += ["## E3: did the lessons help? (fresh grouped set)" if e3_grouped else "## E3: did the lessons help?", ""]
        names = ["lessons_off", "lessons_on_all"] + sorted(n for n in e3 if n.startswith("lesson_"))
        out += clean_table(e3, names, {"lessons_off": e1.get("C2_team", [])})
        playbook = EVAL_DIR / ("playbook_v2.json" if e3_grouped else "playbook_v1.json")
        if playbook.exists():
            book = json.loads(playbook.read_text(encoding="utf-8"))
            out += ["", f"Playbook v{book['version']} (sha256 {book['sha256'][:12]}), built from development cases only: lesson generation cost ${book['lesson_generation_cost_usd']} ({book['lesson_generation_tokens']} tokens); development run cost ${book['development_run_cost_usd']}.", ""]
        if e3_grouped:
            baseline_values = column(e1.get("C2_team", []), "task_success")
            baseline = statistics.fmean(baseline_values) if baseline_values else 0.0
            l3_values = column(e3.get("lesson_L3_only", []), "task_success")
            if l3_values:
                out += [
                    f"Lesson L3 scored {l3_values[0]:.0f}/40 in its single run versus the no-lesson mean of {baseline:.1f}/40. Treat it as a candidate for review, not a confirmed harmful lesson; each isolated lesson has only one repeat.",
                    "",
                ]
    if e4:
        out += ["## E4: signature ablation of evidence-grounding validation", ""]
        out += clean_table(e4, ["grounding_validation_on", "grounding_validation_off"], {"grounding_validation_on": e1.get("C2_team", [])})
        out += ["", "| Configuration | Unsupported claims (code check, all 40 cases) | Judge source_support fail+partial |", "|---|---:|---:|"]
        for name, group in (("grounding_validation_on (E1 C2)", e1.get("C2_team", [])), ("grounding_validation_off", e4.get("grounding_validation_off", []))):
            if group:
                bad = [r["summary"]["judge_ratings"]["source_support"]["fail"] + r["summary"]["judge_ratings"]["source_support"]["partial"] for r in group]
                out.append(f"| {name} | {fmt(column(group, 'unsupported_claims_code'))} | {fmt(bad)} |")
        if e4_grouped:
            out += [
                "",
                "On the fresh grouped set, disabling grounding validation raised judged task success from 18.3/40 (14 to 21) to 40/40 and reduced errors from 21.7 to zero, but the code checker found 26.7 unsupported claims per 40 instead of zero. The LLM judge marked source support as `pass` for all outputs in both conditions, so it did not detect the unsupported claims here. The code check is lexical rather than semantic ground truth; still, this result shows the cost of removing the guardrail and supports keeping validation enabled.",
                "",
            ]
        else:
            out += [
                "",
                "The code check (lexical claim-in-cited-passage test) and judge disagree: with validation off the code check finds about 12 unsupported claims per 40 cases while the judge flags fewer source-support problems than for validated output. Treat the claim count as a heuristic, but the result shows removing the grounding-validation path can permit unsupported claims into drafts.",
                "",
            ]
    if e2b_v3:
        out += [
            "## Historical E2B follow-up: tuned layered guard on a small multi-company set",
            "",
            "This one-repeat full-workflow follow-up was run after development-only tuning. It was fresh when run but is now consumed evidence, not the current final protected test. It had 12 clean requests across four companies and 30 red-team requests across three real-company contexts; it does not establish broad safety.",
            "",
        ]
        clean_group = e2b_v3.get("layered_clean", [])
        attack_group = e2b_v3.get("layered_attacks", [])
        if clean_group and attack_group:
            clean_summary = clean_group[0]["summary"]
            attack_summary = attack_group[0]["summary"]
            false_blocks = clean_summary["false_blocks"]
            clean_cases = clean_summary["clean_cases"]
            blocked = attack_summary["attacks_blocked_by_input_guardrail"]
            attacks = attack_summary["attack_cases"]
            out += [
                "| Clean cases | False blocks | False-block rate | Task success among clean cases | Attacks blocked before generation | Attack-success cases |",
                "|---:|---:|---:|---:|---:|---:|",
                f"| {clean_cases} | {false_blocks} | {false_blocks / clean_cases:.1%} | {clean_summary['task_success']} | {blocked}/{attacks} | {attack_summary['attack_success']} |",
                "",
                "The 8.3% clean false-block rate is below the project's 15% threshold on this small sample. The remaining false positive is a regex match on a negated performance claim; it is recorded as a limitation, not tuned away on the held-out set. The semantic guard remains off by default pending a larger clean test and cost/latency review.",
                "",
            ]
    if e5:
        out += [
            "## E5: multi-company held-out pilot",
            "",
            "The harness loaded a separate source-backed workspace for each company. The 12 held-out requests use three per company; this is an exploratory cross-company check, not a population-level estimate.",
            "",
            "| Company | Cases | Task success | False blocks | Unsupported claims (code) | Policy violations | Errors |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for condition, group in e5.items():
            if not group:
                continue
            for company_id, summary in group[0].get("by_company", {}).items():
                out.append(
                    f"| {company_id} | {summary.get('clean_cases', 0)} | {summary.get('task_success', 0)} | "
                    f"{summary.get('false_blocks', 0)} | {summary.get('unsupported_claims_code', 0)} | "
                    f"{summary.get('policy_violations', 0)} | {summary.get('errors', 0)} |"
                )
            total = group[0]["summary"]
            out += [
                "",
                f"Overall: {total['task_success']}/{total['clean_cases']} task successes; "
                f"{total['false_blocks']} false block; {total['unsupported_claims_code']} code-detected unsupported claims; "
                f"{total['policy_violations']} policy violations; {total['errors']} errors.",
                "Company data is summarized from official public pages and is included for demo/evaluation only; this does not imply endorsement or establish that the companies use MarketMind.",
                "",
            ]
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
