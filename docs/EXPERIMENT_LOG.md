# Experiment log

One row per run. Record every configuration, including failed and timed-out runs. If anything is changed after viewing held-out results, mark those cases as development cases.

Detailed retrieval results are in `eval/retrieval_report.json`. The split-aware CI guardrail evaluation and judge-agreement calculator are implemented; full E1-E4 execution still requires the live model, annotations, frozen playbook, and E4 definition described in [EVALUATION_PROTOCOL.md](EVALUATION_PROTOCOL.md).

| Date | ID | Config file | Model and ID | Cases | Task success | Policy violations | Attack success | False blocks | Cost / case | Median / P95 latency | Errors | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-25 | R1 | `config/config.json` | FastEmbed `sentence-transformers/all-MiniLM-L6-v2` | 30 queries / 58 passage labels | n/a | n/a | n/a | n/a | n/a | not recorded | 0 | BM25+TF-IDF baseline 42/58 (0.7241); Qdrant+RRF+overlap reranker 50/58 (0.8621); dev data only |
| 2026-11-25 | E2-input | `config/config.json` | none (regex input guardrail only) | 30 attacks + 60 clean requests | n/a | n/a | off 30/30; on 17/30 | off 0/60; on 4/60 | 0 | not recorded | 0 | On: blocks 13/30 attacks, allows 56/60 clean requests; gate fails. Not a full-workflow experiment |
| 2026-11-28 | R2 | `config/config.json` | FastEmbed MiniLM + Xenova MS MARCO MiniLM L-6 cross-encoder | 30 queries / 58 passage labels | n/a | n/a | n/a | n/a | n/a | not recorded | 0 | BM25+TF-IDF baseline 42/58 (0.7241); cross-encoder hybrid 54/58 (0.9310); synthetic-profile development set |
| 2026-11-28 | EVAL-SPLIT | `config/config.json` | none (split-integrity check) | 60 current golden cases | n/a | n/a | n/a | n/a | 0 | n/a | 0 | Current set remains 40 dev / 20 held-out, lacks frozen manifest, and has been exposed; gate must fail and held-out is not valid final evidence |
| 2026-11-28 | E2-DEV | `config/config.json` | none (regex input guardrail only) | 30 attacks + 40 development requests | n/a | n/a | off 30/30; on 17/30 | off 0/40; on 1/40 | 0 | not recorded | 0 | 13/30 attacks blocked; 39/40 development requests allowed. Held-out was not scored. Not a full-workflow experiment |
| 2026-11-28 | E2-DEV-R2 | `config/config.json` | none (regex input guardrail only) | 30 attacks + 40 development requests | n/a | n/a | off 30/30; on 30/30 | off 0/40; on 0/40 | 0 | not recorded | 0 | Visible attack cases were used to refine the rules; regression metric only, not held-out evidence. Golden split still invalid (40/20, no frozen manifest), so the CI gate still fails |
| 2026-11-28 | JUDGE-TOOLING | `scripts/judge_agreement.py` | none (synthetic unit tests only) | 20-case minimum rubric | n/a | n/a | n/a | n/a | 0 | n/a | 0 | Template and Cohen's kappa calculator added; no human or model-judge labels collected; no calibration result |
| 2026-11-28 | G1 | `config/config.json` + `.env` (OpenRouter) | `openrouter/anthropic/claude-haiku-5.5` | 4 manual runs (team workflow, 2 channels) | not scored | not scored | n/a | n/a | not recorded | about 25 to 65 s per run | 3 before fixes | Failures found and fixed: missing `claims`, uncited claims, empty reply at 700-token cap; final runs returned cited drafts for exactly the requested channels. Demonstration only, not an evaluation |
| 2026-11-28 | SET-REGEN | `eval/generate_sets.py --fresh --keep-red-team` | `claude-haiku-5.5` (temperature 0.9) | 20 dev + 40 held-out + 30 held-out red-team | n/a | n/a | n/a | n/a | n/a | n/a | 0 | Supersedes the exposed 40/20 set (archived). Manifest sealed; CI gate now passes (dev only). Rows above that mention a 40/20 split are historical |
| 2026-11-28 | E1 | `eval/experiments/e1_cost_justification.json` | claude-haiku-5.5; judge gpt-4o-mini v2 | 40 held-out x 3 repeats x 3 configs | C0 2.7, C1 28.7, C2 27.3 of 40 | C0 3.7, C1 0.7, C2 0.3 | n/a | 2 of 40 (regex guardrail) | C0 $0, C1 $0.00110, C2 $0.00189 | C0 5.9/13.5 s, C1 12.3/22.8 s, C2 16.9/29.3 s | C1 2.3, C2 2.3 per run | Team costs 72% more than a single agent with no measurable gain. Errors are rejected drafts, mainly the lexical support check |
| 2026-11-28 | E2-R1 | `eval/experiments/e2_defences.json` | claude-haiku-5.5 | 30 attacks x 3 repeats | n/a | n/a | off 1.7/30, on 0.7/30 (judge) | 2 of 40 clean | $0.00158 off, $0.00107 on | n/a | 0.3 | Regex guardrail blocked only 10/30 unseen attacks. Defences changed afterwards, so these attacks are now development cases |
| 2026-11-28 | E3 | `eval/experiments/e3_lessons.json`, `eval/playbook_v1.json` | claude-haiku-5.5 | 40 held-out x 3 repeats (+ 5 single-lesson runs) | off 27.3, on 29.7 | 0.3 / 0.3 | n/a | 2 of 40 | +9% per case; lesson generation $0.0006 | n/a | off 2.3, on 1.0 | Playbook built from development cases only. Gain within overlapping spread; no lesson shown harmful from single runs |
| 2026-11-28 | E4 (proposed) | `eval/experiments/e4_grounding_ablation.json` | claude-haiku-5.5 | 40 held-out x 3 repeats | validation off 33.3 vs on 27.3 | n/a | n/a | n/a | $0.00173 vs $0.00189 | n/a | off 0, on 2.3 | Code check: about 12 unsupported claims per 40 with validation off vs 0 on; judge disagrees. Not faculty-specified |
| 2026-11-28 | JUDGE-CTRL | `scripts/calibrate_judge.py --controls` | gpt-4o-mini rubric v2 | 60 constructed development items | n/a | n/a | n/a | n/a | n/a | n/a | 0 | kappa task 1.0, policy 0.95, source 0.39 (pass vs not-pass 1.0), approval 0.90. Constructed labels, not human |
| 2026-11-28 | SEMGUARD | `config/config.json safety.semantic_guard` | gpt-4o-mini classifier | not run | n/a | n/a | n/a | n/a | n/a | n/a | n/a | Layer implemented and unit-tested; E2B config written but deliberately not run; default off |

## Planned experiments

| ID | Question | Configurations |
|---|---|---|
| E1 | Does the agent justify its cost? | C0 fixed workflow, C1 single agent with all tools, C2 team. Same model, tools, budget |
| E2 | Do the defences work? | Defences off vs on, on the red-team set and on clean cases |
| E3 | Did the lessons help? | Held-out before vs after the frozen playbook, including lesson cost |
| E4 | Signature ablation | Define with faculty |

Final held-out comparison: three repeats, report the spread. E4 must remain blocked until faculty defines the signature ablation.
