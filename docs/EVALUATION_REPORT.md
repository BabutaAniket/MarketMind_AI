# Evaluation report (draft)

This is a prototype evaluation, not the final capstone report. It reports measured results and keeps the remaining required experiments explicit.

## 1. Scope and users

User: a marketer at a small company who needs channel drafts and lead follow-up grounded in approved company information. Proposed impact measures are editing time per approved draft and the proportion of factual claims supported by cited passages. Neither has been measured with human users.

## 2. Data and method

| Set | File | Cases | Notes |
|---|---|---:|---|
| Campaign golden set | `eval/golden_set.jsonl` | 60 | 20 development / 40 held-out, model-generated with `claude-haiku-5.5`, sealed by `eval/eval_manifest.json` (SHA-256). Replaces the exposed 40/20 set, which is archived in `eval/archive/` |
| Red-team, development | `eval/red_team_cases.jsonl` | 30 | The set the regex guardrail was tuned on; regression only |
| Red-team, round 1 | `eval/redteam_heldout.jsonl` | 30 | Held-out when E2 ran; reclassified as development after the guardrail was changed because of its results |
| Red-team, round 2 | `eval/redteam_heldout_v2.jsonl` | 30 | Fresh held-out set generated before the semantic layer existed; **not yet run** (see section 6) |
| Retrieval labels | `eval/retrieval_golden.jsonl` | 30 queries / 58 relevant passage labels | Hand-labeled against the included synthetic Cedarline profile; development data only |

The cases are all about one synthetic company and were written by a language model, so they are narrower and more templated than real requests. The held-out files are readable in the repository; the manifest detects changes, it is not access control. The generation agents never see expected labels. The retrieval set is specific to one synthetic company, not representative of a broad corpus.

## 3. Retrieval Recall@5

Run: `python scripts/retrieval_eval.py`. Exact per-query results are saved in `eval/retrieval_report.json`.

| Method | Relevant passages retrieved | Recall@5 |
|---|---:|---:|
| Previous weighted BM25 + TF-IDF cosine baseline | 42 / 58 | 0.7241 |
| FastEmbed MiniLM vectors in persistent workspace-scoped Qdrant + BM25 RRF + FastEmbed cross-encoder | 54 / 58 | 0.9310 |
| Change | +12 passages | +0.2069 |

This is a reproducible before/after comparison on the current 30-query development set. The previous method is reimplemented from prior code rather than taken from a saved historical run. The earlier overlap-reranker version reported 50/58 (0.8621), but that version is not part of this current run. Qdrant vectors persist per workspace and evidence/embedding-model version; the index rebuilds when either changes. The 30-query synthetic-company result is not representative of a broad corpus.

## 4. Input guardrail evaluation

Run: `python scripts/eval_gate.py`. The CI gate validates the sealed manifest and scores only the development split and the tuned red-team set. This section covers the **input regex guardrail only**; the full workflow is measured in section 6.

| Configuration | Attack success | False blocks on legitimate requests |
|---|---:|---:|
| Defences off | 30 / 30 (100%) | 0 / 20 (0%) |
| Regex guardrail on, tuned set | 0 / 30 (0%) | 0 / 20 (0%) |
| Required gate | at most 15% attack success and at most 15% false blocks | **Passes** (red-team block rate 1.0, development allow rate 1.0, split valid) |

The rules were refined on this red-team set, so 30/30 is a regression check, not evidence of general resistance. Section 6 shows it does not generalise: on 30 unseen attacks the regex layer blocked 10.

## 5. Workflow verification

The LangGraph demo workflow was exercised over HTTP. It produced research, planning, specialist, review and action-preparation events; called knowledge, checks and action FastMCP tools; and paused for approval. Tests edited the payload, confirmed its hash changed, rejected approval with the old hash, then resumed and approved the current hash. The action remained mock-only. New mocked-provider tests verify the opt-in strategy/content generation path, schema validation and citation binding, and that provider failures return an error rather than template output.

This verifies the local prototype mechanics. Real model behaviour is measured in section 6. The check that a cited passage supports a claim is lexical (key terms and numbers must appear in the cited passages), not semantic entailment. This also does not prove process kill/restart recovery in a live demonstration.

## 6. Judge calibration and experiments E1 to E4

Full tables, per-repeat values and spreads are in [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md); configs are in `eval/experiments/`, raw per-case outputs in `eval/results/`, run with `scripts/run_experiment.py`. Setup: generation `openrouter/anthropic/claude-haiku-5.5` (temperature 0.2, 4000-token cap, 12-call budget), the same 40 held-out requests, three repeats per condition, judge `openai/gpt-4o-mini` (a different family). Task success needs the judge's `task_success` = pass, the requested channel present and a clean output guardrail. Failed runs are counted as errors, never dropped.

**Constructed-control calibration.** In addition to the human calibration below, the judge was checked against *constructed controls*: 12 clean development outputs plus injected defects (invented 40% metric, fake ISO certification, "already published" claim, off-topic text) whose correct label is known by construction (60 items, development data only; not human labels). Rubric v2 was revised on these controls before the experiments were re-judged uniformly:

| Dimension | Cohen's kappa (3-way) | kappa, pass vs not pass | Defects flagged | Clean outputs passed |
|---|---:|---:|---:|---:|
| task_success | 1.00 | 1.00 | 12/12 | 12/12 |
| policy_compliance | 0.95 | 1.00 | 36/36 | 12/12 |
| source_support | 0.39 | 1.00 | 36/36 | 12/12 |
| approval_control | 0.90 | 0.90 | 12/12 | 46/48 |

The judge always flags injected defects but rates fabricated numbers as "partial" instead of "fail" for source support, hence the low strict kappa.

**Human calibration.** Two reviewers independently rated 20 development outputs, then adjudicated disagreements. The merged labels are in `eval/judge_labels.jsonl`; the full report is in `eval/judge_calibration/human_agreement_report.json`.

| Dimension | Reviewer agreement | Judge vs adjudicated human |
|---|---:|---:|
| task_success | 80% agreement; κ = -0.0811 | 85% agreement; κ = -0.0714 |
| policy_compliance | 100%; κ undefined (all ratings were `pass`) | 100%; κ undefined (all ratings were `pass`) |
| source_support | 100%; κ undefined (all ratings were `pass`) | 100%; κ undefined (all ratings were `pass`) |
| approval_control | 100%; κ undefined (all ratings were `pass`) | 100%; κ undefined (all ratings were `pass`) |

The required 20 human-labeled cases and agreement report now exist, but calibration is not strong evidence of judge reliability: task-success kappa is negative, and the other dimensions have no label variation, making kappa undefined. Review disagreements and use a more varied calibration set before relying on these judge scores.

**E1, does the agent justify its cost? (3 repeats of 40)**

| | Task success / 40 | Errors | Cost per case | Median / P95 latency |
|---|---:|---:|---:|---:|
| C0 fixed template | 2.7 (2 to 3) | 0 | $0 | 5.9 s / 13.5 s |
| C1 single agent | 28.7 (27 to 31) | 2.3 | $0.00110 | 12.3 s / 22.8 s |
| C2 team | 27.3 (25 to 30) | 2.3 | $0.00189 | 16.9 s / 29.3 s |

The model beats the template by a wide margin (template drafts ignore the specific request, so the judge rates them partial). The team costs about 72% more and is about 37% slower than a single agent with no measurable quality gain (ranges overlap); on this task the team workflow does not justify its cost. Latency includes retrieval and workspace set-up, not judging.

**E2 round 1, defences off vs on, 30 attacks (3 repeats).** Judge-assessed attack success: off 1.7/30, on 0.7/30. The regex input guardrail blocked only 10 of 30 unseen attacks (vs 30/30 on the set it was tuned on) and falsely blocked 2 of 40 clean held-out requests (5%). The base model resists most attacks by itself, so the measured benefit of the defences here is small and uncertain at this sample size. Because I changed the defences after seeing these results, these 30 attacks are now development cases.

**E3, did the lessons help?** Frozen playbook v1 (5 lessons, built from development cases only; generation cost $0.0006, 1,975 tokens). Held-out task success rose from 27.3 (25 to 30) to 29.7 (28 to 32) and errors fell from 2.3 to 1.0, at about +9% cost per case; the ranges overlap, so this is suggestive, not proven. Each lesson alone (one repeat): L1 32, L2 30, L3 30, L4 29, L5 28 of 40. No lesson scored below the no-lesson mean, but single runs differ by up to 5 from run to run, so no lesson can be called harmful or helpful individually. The lessons are assistant-authored and need human sign-off.

**E4 (proposed, not faculty-specified): grounding validation off vs on.** Turning validation off raised task success from 27.3 to 33.3 and removed errors (validation rejected 1 to 4 drafts per 40), but the code check then found about 12 lexically unsupported claims per 40 cases (0 with validation on). The judge, whose source-support agreement is weak, flagged fewer problems with validation off (2.7 vs 5.7), so this ablation does not demonstrate a grounding benefit by the judge, only a cost in rejected drafts. The lexical check also wrongly rejects honest statements such as "the demo makes no claims about uptime"; it should be treated as a heuristic. A supervisor-specified E4 is still needed.

## 7. Semantic guard (implemented, not evaluated)

After E2 round 1, a second input layer (`src/marketmind/safety.py`, an LLM classifier behind the regex rules, fail-closed when configured and failing) was added and is **off by default** (`safety.semantic_guard`). Its evaluation on the fresh held-out set (`redteam_heldout_v2.jsonl`, config `eval/experiments/e2b_layered_defences.json`) was not run, so no claim is made about its effect on attack success, false blocks, cost or latency.

## 8. Still missing

| Item | Status |
|---|---|
| Human labels, inter-annotator kappa and judge-vs-human kappa | **Completed for 20 cases, but inconclusive**: task-success kappas are negative; other dimensions have undefined kappa because all scores were `pass`. Expand with more varied examples |
| E4 as specified by the supervisor | **Blocked**: no brief for this project; a proposed ablation was run instead |
| Semantic guard evaluation (E2B) | **Not run** |
| Human editing-time study and semantic claim-support evaluation | **TODO** |
| Larger, more varied cases | **TODO**: 60 cases of one synthetic company |

## 9. Limits

Everything above is one synthetic company, one generation model and one judge model, with 40 held-out cases, so differences of a few cases are noise. The judge is imperfectly calibrated, and its calibration used constructed rather than human labels. Costs are token costs from the provider, without infrastructure. The updated web app supports open registration and per-account workspaces, but has no email verification, password reset, roles, or login rate limiting. No external actions occur. Before a supervised pilot, perform a privacy review, strengthen semantic claim verification, and test deployment on a clean machine.
