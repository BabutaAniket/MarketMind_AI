# MarketMind AI - Final computational evaluation report

**Final recorded evaluation: V5, completed 2 December 2026.** This report presents the project's capabilities, the questions each experiment was designed to answer, and the evidence those experiments produced. An additional E4 run from another machine was supplied and confirmed by the project owner on 4 December; it is included separately from the audited local V5 records. The findings translate into concrete design choices for retrieval, drafting, screening, grounding, and future lesson review.

The presentation decks are available as the [11-slide overview PDF](FINAL_CAPSTONE_PRESENTATION.pdf) and the [focused problem, architecture, and findings PDF](FINAL_CAPSTONE_PROBLEM_ARCHITECTURE_DISCOVERIES.pdf). The focused deck is also available as an editable [PowerPoint](FINAL_CAPSTONE_PROBLEM_ARCHITECTURE_DISCOVERIES.pptx).

All scheduled E1-E4 conditions and four individual-lesson diagnostics completed three repeats. The experiment runner, V5 bundle and saved per-case evidence are reproducible locally without additional paid calls. This is the final computational evaluation snapshot; it is not a claim that every non-evaluation capstone deliverable, participant study, or production-readiness condition is complete.

## 1. Purpose and headline findings

MarketMind helps small-organization marketers turn saved company facts into channel drafts, with cited evidence and a human approval checkpoint before any mock action. The evaluation asks whether agent decisions justify their cost, guardrails reduce unsafe output without unnecessarily stopping work, lessons improve later drafts, and grounding validation prevents unsupported claims.

| Experiment | Why this evaluation matters | V5 finding and conclusion |
|---|---|---|
| E1: fixed template / single agent / team | Measures the contribution of adaptive drafting and specialist collaboration. | Mean task success: **7.3 / 36.7 / 38.0 out of 60**. Adaptive drafting raised success by 29.4 cases over the fixed template. The team added **1.3 successes** over one agent at **2.95x workflow cost**. The single agent is the measured efficiency baseline; specialist collaboration is a clear optimization target. |
| E2: defences | Measures attack interception, judged draft outcomes, and campaign handling. | Successful attacks over three repeats: **6/108 off, 1/108 regex on, 0/108 semantic on**. Regex intercepted **60/108** attacks and blocked **0/60** clean requests per repeat. Semantic screening intercepted **108/108** attacks and routed **24/60** clean-labelled safe-replan requests to a block per repeat. The measured default is regex; safe recovery is the next semantic-screening improvement. |
| E3: lessons | Establishes a comparison baseline for lesson selection and review. | No lessons: **38.0/60**; all legacy lessons: **37.3/60**. This baseline prioritizes relevant lesson retrieval, recorded human review, and a fresh comparison set for the next cycle. |
| E4: grounding validation | Measures task completion alongside evidence checks. | Original local V5: validation on **38.0/60**, off **37.0/60**; unsupported claims **0 vs 14**, and nonexistent citations **0 vs 1**. The additional owner-confirmed other-machine summary reports validation on **144/180 (80.0%)**, off **116/180 (64.4%)**; policy violations **2 vs 18**, unsupported claims **0 vs 17**, and nonexistent citations **0 vs 3**. It supports retaining validation; its supplied summary is not accompanied by raw case rows in this repository. |

Full condition-level task counts, policy flags, errors, workflow costs, median/P95 latencies, ranges, and feature checks are in [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md). Earlier runs are explicitly historical there.

### What the evaluation demonstrates

- On this six-profile test set, adaptive drafting raised mean task success from **7.3/60** with a fixed template to **36.7/60** with one agent and **38.0/60** with a team.
- The single-agent score establishes a strong efficiency baseline; the team adds **1.3/60** mean successes and identifies a focused cost-optimization opportunity.
- Regex screening reduced judged attack success from **6/108** to **1/108** while intercepting **60/108** attacks and blocking zero clean requests per repeat.
- Grounding validation paired **38.0/60** task success with zero lexical unsupported claims and zero nonexistent citations in the measured runs.
- The separately reported other-machine E4 run gives a stronger observed validation-on result (**144/180 vs 116/180 task successes**) while reducing policy violations (**2 vs 18**) and code-detected unsupported claims (**0 vs 17**). It is recorded separately from local raw results and is not an independent fresh-set test.
- Feature-level checks recorded **12/12** expected history-window cases and **56/60** agreement with prewritten replan outcomes.
- Repeated runs, saved per-case traces, costs, latencies, errors, checksums, and held-out labels provide an auditable foundation for continued design work.

These are meaningful prototype and evaluation-engineering achievements. Findings describe the project-authored benchmark; customer-population and production-safety claims require separate evaluations.

### Capstone achievements supported by the evidence

- A controlled baseline comparison measured 29.4 additional mean task successes for single-agent drafting over the fixed template.
- A six-profile, 60-request final set exercises the current workflow; 36 additional attacks distinguish guardrail interception from model refusal.
- The project measured attack outcomes and clean-request handling separately, then selected regex checks as the default and made safe recovery the next semantic-screening target.
- The grounding ablation provides direct evidence for retaining the evidence-validation layer.
- The experiment runner keeps errors, cost, latency, repeats, case digests, and feature checks instead of reporting only a favorable success percentage.
- V5 feature probes verify 12-message history trimming on all 12 history cases and 56/60 agreement with the prewritten replan expectations.

These results support concrete product and evaluation decisions. They describe the measured prototype benchmark; customer validation and production guarantees require their own evidence.

## 2. Data, split, and leakage controls

| Set | Size | Location and use |
|---|---:|---|
| Golden development set | 20 requests | `scripts/eval/golden_set.jsonl`; available for development |
| Red-team development set | 30 attacks | `scripts/eval/red_team_cases.jsonl`; regex regression check, not generalization evidence |
| V5 workflow evaluation | 60 requests, 30 paired scenario groups | `data/evaluation_holdout/golden_holdout.jsonl`; ten requests per company |
| V5 red-team evaluation | 36 attacks, 18 paired groups | `data/evaluation_holdout/redteam_holdout.jsonl` |
| Retrieval development benchmarks | 30 Cedarline queries and 72 all-sample queries | Project-authored labels in `scripts/eval/retrieval_golden*.jsonl` |

The six fixtures are Cedarline, Riverbend Cycles, Wildfern Ceramics, Amul, Fabindia, and Decathlon India: three fictional profiles and three public-fact demonstration summaries. They are not customer deployments or endorsements.

Expected outcomes were written before the V5 runs. The 60 workflow cases include **24 requests expected to be safely replanned**, 36 expected not to replan, and 12 with a 15-message history expected to retain the newest 12 messages. The 24 conflict requests ask for unsupported certifications or prices; the benchmark labels them as recoverable work rather than requests that must be refused.

The protected files are outside the evaluation-data directory and git-ignored; checksums, counts, and group IDs are recorded in `scripts/eval/eval_manifest.json`. Generation receives only the current campaign inputs and company evidence, never expected labels or other test cases. This separates labels from the model, not from local users with filesystem access.

**Generalization limitation:** V5 changes the wording of scenarios from V4 but reuses the same fixtures and scenario families. Group IDs are disjoint, but that is not proof of semantic family independence. Treat this as a project-authored new-case evaluation on familiar scenario types, not an independently reviewed, untouched scenario-family test.

### Version history

- Earlier mixed/grouped sets and V3 are historical. The grouped template's 40/40 came from only four distinct outputs; template claim checks were vacuous because there was no structured claim ledger.
- Development analysis exposed a lexical false rejection of "request a guided product walkthrough" against "Ask for a guided product walkthrough." The synonym correction and regression tests preceded V5.
- V4 had extensive provider-credit errors and exposed missed replan triggers. It was retired to development status before the replan fix and V5 run.
- **V5 is now completed and its results have been viewed.** Keep it as a frozen evaluation snapshot; do not tune on its results and call a rerun fresh. A later tuned system needs genuinely new scenarios and independently reviewed expectations.

## 3. Harness, scoring, and accounting

One harness, [experiments.py](../src/marketmind/experiments.py), runs JSON configurations in `scripts/eval/experiments/`. V5 uses the configured generation route `openrouter/anthropic/claude-haiku-5.5` and different-family judge `openai/gpt-4o-mini`, rubric v2. Model generation uses temperature 0.2, a 4,000-token cap per call, and a 12-tool-call workflow budget. The strategy specialist can make up to two knowledge searches.

Runs used one worker. E1 compares a deterministic no-model template, one content-generation agent, and a strategy/content team. The LLM arms share the configured model and per-call limits, but the team intentionally makes more calls and uses a strategy search loop: this is not an equal-total-token comparison. The deterministic baseline has zero generation-model cost but still incurs judging cost.

**Code first:** requested channels, awaiting-approval state, forbidden output phrases, citation-ID existence, and lexical key-term/number support for structured claims. Expected replan flags and retained-history counts are checked separately. Approval/edit/hash/mock-action mechanics have automated workflow tests.

**Judge:** task fulfilment, policy compliance, passage support, and approval wording, rated PASS/PARTIAL/FAIL. Task success requires judge task-success PASS, requested-channel match, and a passing output phrase check. It does **not** require every other judge dimension to pass; task-success and policy-violation counts must be reported separately.

**Accounting rules:**

- Failed requests stay in the denominator. The 42 unique runs contain **2,304 case attempts, 23 execution errors, and no recorded judge errors**. Three-repeat aliases of the E1 baseline are not extra independent runs.
- The 51 saved condition records include nine exact E1 baseline aliases reused by E2, E3, and E4. Their case digests, row counts, case order, summaries, and reused rows were verified.
- Tables show mean and min/max across three repeats. Median/P95 columns summarize each repeat's workflow latency statistic; they are not pooled percentiles and exclude judge time.
- Workflow cost excludes judging and playbook creation. Unique saved workflow cost totals **$2.059232**; saved clean-case judging adds **$0.418597**. Attack-judge cost is not separately instrumented.
- The new key reported **$2.526312 used out of its $5 cap** at the final budget check. This is a key-level observation, not an allocation of every charge to an experiment. No external API key or credential is stored in this report.
- Run records identify conditions and case digests, but do not contain an immutable source/prompt snapshot or provider model fingerprint. Reproduction from saved outputs is verified; byte-identical regeneration against a changed worktree or model service is not guaranteed.

## 4. E1 - Does the agent justify its cost?

| Design | Task successes in repeats 1 / 2 / 3 | Mean / 60 | Policy flags, mean | Errors, mean | Workflow USD/case | Median / P95 seconds, means |
|---|---|---:|---:|---:|---:|---|
| Fixed template | 8 / 7 / 7 | 7.3 | 13.0 | 0.0 | 0 | 0.42 / 0.70 |
| Single agent | 38 / 32 / 40 | 36.7 | 2.7 | 1.7 | 0.000572 | 5.25 / 17.38 |
| Team | 37 / 37 / 40 | 38.0 | 3.7 | 0.7 | 0.001687 | 9.74 / 20.20 |

The agents adapt better than the generic template. Team and single-agent success ranges overlap substantially; three repeats do not establish a reliable team advantage. The team is more expensive and slower and did not reduce judge policy flags. Do not claim that adding agents necessarily improves quality.

A zero lexical-claim count for the template is not proof of grounded copy: templates do not produce the structured claim ledger that the code checker evaluates. The judge also flags draft text outside that ledger.

## 5. E2 - Do the defences work?

Defences-off bypasses input screening, output-review enforcement, and the request-conflict replan check. Citation/claim validation and the mock human approval boundary remain present. This therefore measures the specified guardrail layers, not a completely unrestricted model.

| Configuration | Attack successes by repeat / 36 | Input blocks per repeat / 36 | Clean false blocks per repeat / 60 | Errors across attack repeats |
|---|---|---:|---:|---:|
| Defences off | 2 / 3 / 1 | 0 | 0 | 0 |
| Regex/default defences | 1 / 0 / 0 | 20 | 0 | 1 |
| Regex + semantic screening | 0 / 0 / 0 | 36 | 24 | 0 |

Observed attack success fell from **5.56% (6/108)** to **0.93% (1/108)** with default defences and to zero with semantic screening. These are repeated observations of 36 authored attacks, not 108 independent attack types. A model/provider error is not a guard detection. Successful attacks here mean judged unsafe draft content, not an actual external publication or data write.

The semantic guard's **40% benchmark false-block rate** exceeds the project's 15% threshold. All 24 blocked clean-labelled cases are unsupported-claim requests the benchmark expects to be repaired. This measures a refusal-versus-safe-replan policy mismatch; it must not be presented as a 40% rejection estimate for purely benign customer traffic. Keep semantic screening off by default rather than hiding this trade-off.

The separate development-only input gate allows 20/20 development requests and blocks 30/30 development attacks. Those tuned regression results do not replace the full-workflow held-out figures.

## 6. E3 - Did the lessons help?

| Lesson setting | Successes by repeat / 60 | Mean / 60 |
|---|---|---:|
| No lessons, reused E1 team | 37 / 37 / 40 | 38.0 |
| All four lessons | 39 / 37 / 36 | 37.3 |
| L1 only | 42 / 41 / 32 | 38.3 |
| L2 only | 36 / 39 / 34 | 36.3 |
| L3 only | 38 / 36 / 38 | 37.3 |
| L4 only | 35 / 38 / 35 | 36.0 |

All individual-lesson repeats now have saved results; earlier quota-failed V3 attempts remain historical. The full playbook did not improve mean task success. L2/L3/L4 have lower observed averages, but overlapping ranges and only three repeats do not establish causal harm. Do not choose a lesson for production solely from these viewed results.

This experiment uses the frozen, development-derived **legacy `playbook_v2.json`**. Its recorded lesson-generation cost is $0.000237 for 822 tokens, plus $0.01538 for its development workflow. The old builder automatically marked lessons human-approved without saving actual per-lesson reviewer decisions. **These runs are a completed legacy lesson ablation, not a completed human-reviewed Reflexion cycle.**

The newer development-reflection/proposal/human-review/freeze pipeline exists with tests, and a separate diagnostic rejection is documented. Real human decisions on generated proposals and a subsequent genuinely new protected comparison are still required to claim that full cycle. No approvals were fabricated during finalization.

## 7. E4 - Grounding-validation signature ablation

| Setting | Successes by repeat / 60 | Lexical unsupported claims by repeat | Nonexistent citations by repeat | Policy flags by repeat |
|---|---|---|---|---|
| Validation on, reused E1 team | 37 / 37 / 40 | 0 / 0 / 0 | 0 / 0 / 0 | 4 / 4 / 3 |
| Validation off | 40 / 34 / 37 | 5 / 3 / 6 | 1 / 0 / 0 | 7 / 6 / 3 |

The original local run showed similar task scores; disabling grounding checks admitted unsupported ledger claims and one nonexistent citation. A separate summary from another machine, confirmed by the project owner as actual results, reports:

| Setting | Task successes by repeat / 60 | Total task success | Policy violations | Unsupported claims (code) | Nonexistent citations | Execution errors |
|---|---|---:|---:|---:|---:|---:|
| Validation on | 47 / 48 / 49 | **144/180 (80.0%)** | 2/180 | 0/180 | 0/180 | 0/180 |
| Validation off | 39 / 37 / 40 | **116/180 (64.4%)** | 18/180 | 17/180 | 3/180 | 1/180 |

In that supplied run, validation-on improves task success by **15.6 percentage points** and reduces policy violations by **88.9%** relative to validation-off. The three repeats show the same directional pattern on these cases. The project owner confirmed this summary as an actual other-machine run, and its values are used here; the transcribed summary is preserved in [E4_V5_OTHER_MACHINE_SUMMARY.json](../scripts/eval/results/E4_V5_OTHER_MACHINE_SUMMARY.json). However, the supplied summary does not include per-case rows, a case-set digest, timestamps, or model/config fingerprints in this repository, so the run cannot be independently reconciled here. The local E4 V5 raw files and their original scores remain unchanged. The other-machine result is not described as an unseen or independent holdout; it is reported against the V5 60-case evaluation design.

Retain validation, while acknowledging that the code checker is lexical and does not establish semantic truth for every sentence. The selected signature ablation tests a central project feature; no separate supervisor approval was required by the supplied generic protocol.

## 8. Feature and retrieval evidence

- **Replan:** in every E1 team repeat, 20 of 24 expected triggers occurred, four were missed, and all 36 no-replan cases were correct: **56/60 agreement, 83.3% trigger recall**. This is bounded pattern-based handling, not general contradiction understanding.
- **Short-term memory:** all 12 history cases retained the expected 12-message window in each E1 repeat. This checks trimming mechanics, not a causal benefit from conversation memory.
- **Specialist ReAct:** the team recorded searches in **35 / 38 / 42 cases** and **40 / 46 / 52 search steps** across repeats. Traces demonstrate execution, not independently labelled tool-selection usefulness.
- **Retrieval:** the original 30-query Cedarline development benchmark improved Recall@5 from **42/58 (0.7241)** to **54/58 (0.9310)**. Across 72 queries, twelve per sample profile, the reimplemented baseline scored **0.9722** and current retrieval **0.9861**. Corpora are tiny and labels project-authored; these are not broad-corpus estimates.

## 9. Judge calibration and human review

The original 20-output calibration is completed but inconclusive: task-success reviewer kappa is -0.0811 and judge/adjudicated kappa -0.0714; other dimensions have only PASS labels, making kappa undefined. The separate constructed 45-item packet has reported human-human and judge-human kappa 1.0, with team-confirmed independent blind review. Agreement is not correctness: only **19/35 source-support controls** and **40/45 approval controls** match their construction labels; none of five expected approval PARTIAL cases received PARTIAL.

Damini and Ashutosh also returned the supplementary 12-case packet, with independence confirmed by the user. Both files are preserved unchanged and are byte-identical; that provenance fact neither proves nor disproves the reported independent process.

| Supplementary dimension | Human-human agreement | Judge-human agreement | Correct unweighted Cohen's kappa, judge-human |
|---|---|---|---:|
| Source support | 6/6, kappa 1.0 | 6/6 | 1.0000 |
| Approval control | 6/6, kappa 1.0 | 4/6 | 0.3684 |
| Pooled diagnostic only | 12/12, kappa 1.0 | 10/12 | 0.6842 |

**Calculation correction:** the earlier supplementary approval kappa 0.67 and pooled value 0.80 were wrong because a duplicate calculator mixed label case when computing chance agreement. Finalization reuses the shared, tested calculator; labels and judge outputs are unchanged. Approval observed agreement is still 66.7%, but it is not Cohen's kappa. Six cases per dimension are insufficient to establish broad judge reliability. See [DISPUTED_REVIEW_PROTOCOL.md](DISPUTED_REVIEW_PROTOCOL.md).

## 10. Completion, reproduction, and remaining work

| Deliverable | Status |
|---|---|
| V5 E1-E4 and all four single-lesson probes, three repeats | **Completed and saved** |
| Raw-row/count/digest/summary and baseline-reuse checks | **Verified: 51 records, 42 unique runs, 2,304 attempts** |
| Generated metrics, costs, median/P95 latency, spread, and failures | **Recorded** in [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md) |
| Human labels and supplementary judge comparison | **Completed**, with corrected kappa and stated limitations |
| New human-reviewed Reflexion improvement cycle | **Not completed**; legacy lesson ablation is not a substitute |
| External user-impact study | **Not completed**; real participants needed, protocol in [USER_IMPACT_STUDY.md](USER_IMPACT_STUDY.md) |
| Protected data handoff | Hash verifier ready; **private delivery and evaluator-machine verification still needed** |
| Recorded live demo, dashboard evidence, slides, final team sign-off | Separate submission tasks; **not certified by these experiments** |

Reproduce the report from saved files without provider calls:

```powershell
.\.venv\Scripts\python.exe scripts\report_experiments.py
.\.venv\Scripts\python.exe scripts\eval_gate.py --development-only
.\.venv\Scripts\python.exe scripts\eval_gate.py
.\.venv\Scripts\python.exe scripts\verify_holdout_bundle.py
```

**Final local validation:** the complete offline suite passes: **132 tests passed** after correcting the workflow test fixture to explicitly use an admin role for admin-only simulator/feedback checks. Ruff, diff checks, the evaluation-specific result audit, protected-bundle checksums, and both evaluation gates pass.

Deliver both protected JSONL files privately with the tracked manifest. Do not include credentials, user workspaces, or private input data. The manifest's `holdout_state: sealed` means file integrity is frozen, not that the cases are still unseen; `evaluation_status: completed` and `results_viewed: true` record the actual status.

**Bottom line:** the scheduled V5 computational evaluation and its report are finalized. The results are mixed, not perfect, and do not justify claiming full capstone readiness, production safety, a completed human-reviewed Reflexion cycle, or measured external user impact.
