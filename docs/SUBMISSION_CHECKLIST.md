# Submission checklist

Tick only what exists and has been checked.

## Repository

- [x] README with a one-command start (`python -m marketmind`)
- [x] Setup guide ([SETUP.md](SETUP.md))
- [x] No keys in the repository (`.env.example` has placeholders)
- [x] Rotate any OpenRouter key that was exposed in the original scaffold; keep the replacement only in local ignored `.env`
- [ ] Confirm nothing in `data/input` or `scripts/eval` is private or non-redistributable
- [ ] Remove `data/output` contents before submitting

## Documents

- [x] Architecture diagram and numbered walkthrough (draft: [ARCHITECTURE.md](ARCHITECTURE.md)); redraw by hand
- [x] Focused editable presentation: [9-slide PowerPoint](FINAL_CAPSTONE_PROBLEM_ARCHITECTURE_DISCOVERIES.pptx), centered on the problem, architecture and evaluation discoveries; original [11-slide PowerPoint](FINAL_CAPSTONE_PRESENTATION.pptx), [PDF](FINAL_CAPSTONE_PRESENTATION.pdf), and interactive [HTML deck](FINAL_CAPSTONE_PRESENTATION.html) are also available
- [x] Evaluation protocol and blind judge-agreement tooling ([EVALUATION_PROTOCOL.md](EVALUATION_PROTOCOL.md)); broad judge correctness remains limited
- [x] FastMCP tool catalog ([TOOL_CATALOG.md](TOOL_CATALOG.md))
- [x] Threat model ([THREAT_MODEL.md](THREAT_MODEL.md))
- [x] Memory policy ([MEMORY_POLICY.md](MEMORY_POLICY.md))
- [x] Finalize the computational evaluation report and reconcile V5 figures ([EVALUATION_REPORT.md](EVALUATION_REPORT.md)); three repeats for every scheduled condition and single-lesson probe are saved
- [ ] Team review/sign-off and check the rendered report meets the required page limit
- [x] Experiment log with real runs ([EXPERIMENT_LOG.md](EXPERIMENT_LOG.md)); historical failures remain separate
- [ ] Contribution log kept from day one ([CONTRIBUTIONS.md](CONTRIBUTIONS.md))
- [x] Presentation files prepared; the focused deck uses editable PowerPoint shapes/text and includes speaker notes. Rehearse and confirm rendering on the viva machine
- [ ] Backup demo recording ([DEMO_SCRIPT.md](DEMO_SCRIPT.md))

## Evidence the reviewers ask for

- [x] Recall@5 before/after on the original 30-query Cedarline set and a 72-query set covering all six sample profiles (12 per profile; project-authored labels)
- [x] Separate development and protected held-out files; expected outcomes prewritten; scenario variants grouped; groups are disjoint across the split
- [ ] Include the git-ignored protected bundle in the secure submission handoff (not in Git); verify its SHA-256 manifest on the evaluator machine
- [x] Workflow receives only the current case input; expected labels are excluded from the campaign generation payload
- [x] Run v5 E1-E4 comparisons across six company profiles (60 clean, 36 attacks; three repeats; errors included); see [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md)
- [x] Freeze and verify the completed V5 bundle; manifest marks results viewed. New request/group IDs are not proof of independent scenario families
- [x] Four FastMCP servers with typed schemas, read/write annotations and in-process tests for each tool
- [ ] Record the LangGraph stop/restart/resume demo (cross-process resume is automated-tested)
- [x] Development-only reflection proposal, human-review, and frozen-v3 validation pipeline implemented and covered by automated tests
- [x] Historical memory/lesson on vs off comparison ([E3](EXPERIMENT_RESULTS.md)); `playbook_v2.json` was auto-marked approved by the old builder and does not satisfy the human-review requirement
- [x] Replan and bounded ReAct traces exposed in workflow; v5 measured replan expected-outcome agreement (56/60) and recorded ReAct search/tool steps
- [x] Single agent vs team comparison ([E1](EXPERIMENT_RESULTS.md))
- [x] Record one manual diagnostic rejection from the observed strategy-schema failure with reviewer rationale; see the diagnostic-only review/playbook files. This is not an LLM-generated lesson or E3 result.
- [ ] Complete the new human-reviewed Reflexion cycle: development proposals, real per-proposal review, frozen approvals, and genuinely new protected scenarios. V5's completed legacy-playbook ablation does not satisfy this separate requirement
- [x] Two-reviewer human judge calibration on 20 outputs completed; see [EVALUATION_REPORT.md](EVALUATION_REPORT.md) (agreement is inconclusive)
- [x] Varied judge calibration: 45-item blind human-human and judge-human κ=1.0, confirmed by team; see [EVALUATION_REPORT.md](EVALUATION_REPORT.md)
- [ ] Broader judge accuracy evidence and Grafana dashboard (45-item set is constructed; source-support control accuracy 19/35; none of five expected approval-control `partial` items received `partial`)
- [x] Have two real reviewers independently label disputed cases; judge comparison is recorded in [DISPUTED_REVIEW_PROTOCOL.md](DISPUTED_REVIEW_PROTOCOL.md) (12 items; small diagnostic sample)
- [x] Correct supplementary judge kappa arithmetic: approval 4/6, kappa 0.3684; pooled diagnostic 10/12, kappa 0.6842. Labels and judge outputs are unchanged
- [x] Resolve workflow-test account role setup; full suite now passes
- [ ] Run the consent-first external user study in [USER_IMPACT_STUDY.md](USER_IMPACT_STUDY.md); the protocol is ready, but no participant results exist
- [ ] Record a live demo of edit invalidation and resume (API tests prove edit invalidation, stale-hash refusal and mock-only approval)
- [x] Full-workflow attack success with defences off/on and clean false-block measurements ([EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md)); v5 E2 records off/on attack success, blocks, and false blocks separately. Semantic screening false-blocked 24/60 clean requests, so it remains off by default.
- [x] Multi-company held-out pilot: 12 requests across Cedarline, Amul, Fabindia and Decathlon India; exploratory only
- [x] E4 grounding-validation signature ablation selected and run; disclose trade-offs. Guideline does not require separate supervisor approval
- [x] Clean-machine Docker/Compose verification (team-confirmed; retain the run logs/screenshots with the submission)
- [ ] Evidence of a failed CI run with an explanation (development-only CI passes; retain historical split-integrity failure explanation)

## Before the viva

- [ ] Every member can redraw the architecture and explain their part
- [ ] Rehearse the eight questions in [DEMO_SCRIPT.md](DEMO_SCRIPT.md)
