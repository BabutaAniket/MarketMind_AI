# Guideline status

Checked against `capstone_fullstack_projects.pdf` (the minimum bar on page 3 and the evaluation protocol on pages 5-6). Status is based on what runs in this folder.

**Verified** means exercised on the build machine (tests, live server, browser), or explicitly identified as team-verified on a separate clean machine. **Written, unverified** means the files exist but could not be run in the current environment.

| Area | Minimum bar | Status | Evidence / gap |
|---|---|---|---|
| Retrieval | Source and date metadata; hybrid BM25 + vectors with RRF; reranker; one query-side technique; passage IDs; Recall@5 on 30+ queries before and after a change | **Implemented and measured; scope remains limited** | Original 30-query Cedarline comparison: 0.7241 to 0.9310. Added a 72-query benchmark across every sample profile (12 each): aggregate Recall@5 0.9722 baseline to 0.9861 current. Labels are author-created, small per profile, and not independently reviewed. Local Qdrant persists per workspace and rebuilds on evidence/model changes; team confirms clean-machine Compose |
| Tools and MCP | 3+ FastMCP servers, typed I/O, structured errors, read/write marks, one test per tool | **Done locally** | Four FastMCP servers, typed signatures, structured results, read/write annotations and in-process client tests. Agent allowlists and a 12-call budget are enforced in the gateway. Knowledge-server HTTP transport also passed a localhost smoke test; team confirms clean-machine Compose verification |
| Orchestration | LangGraph, typed state, conditional edges, self-correction loop, persistent checkpointer, stop and resume | **Implemented and tested; live evidence pending** | Typed LangGraph state, deterministic correction, SQLite checkpoint, exact-hash approve/edit/reject/resume; cross-process resume is tested. Record the live demo |
| Memory | Short-term trimming; long-term store; written policy; memory on/off comparison | **Bounded memory implemented; user impact unmeasured** | Optional history is PII-redacted and bounded to 12 messages/6,000 characters; V5 retained the expected 12/12 history messages. E3 measures prompt-level lesson ablation (all lessons 37.3/60 vs 38.0/60 off), not measured user benefit. External impact study remains pending |
| Planning | Plan object; replan on contradiction; ReAct in specialists | **Implemented and measured, bounded scope** | V5 replan matches 56/60 expectations: 20/24 required triggers and all 36 non-triggers. Strategy made searches in 35/38/42 cases across repeats; this proves loop execution, not usefulness of every search. Scenario families are related to development examples |
| Multi-agent | Supervisor + 3 specialists with own tools, typed hand-offs, single-agent baseline | **Implemented and measured; efficiency is a target** | V5 E1 scored 7.3/60 fixed, 36.7/60 single and 38.0/60 team. The team adds 1.3 successes for 2.95x single-agent workflow cost; preserve the specialist design as a clear optimization target rather than claiming the added cost is already justified |
| Security | Threat model; input/output guardrails; least privilege; 30+ attacks; attack success off vs on; false-block rate | **Measured, limitations remain** | V5 observed attack success 6/108 off, 1/108 regex on and 0/108 semantic on over repeated 36-case sets. Regex blocked 20/36 attacks with no clean blocks; semantic blocked 36/36 but also all 24 clean-labelled safe-replan cases (40% benchmark false blocks). Not a pure benign-traffic estimate. Semantic screening remains off |
| Improvement | Reflexion loop, human-reviewed lessons, frozen playbook, held-out before/after | **Legacy ablation complete; human-reviewed cycle pending** | V5 repeats all four individual lessons and the all-lessons comparison; the full playbook scored 37.3/60 versus 38.0/60 off. The legacy v2 builder automatically marked approvals without saving reviewer decisions. The new proposal/review/freeze path is implemented with tests, but real human review and a new protected comparison are still required; no approvals were fabricated |
| Evaluation | 60+ cases (about 20 dev / 40+ held-out), outcomes, trajectories, tool use, different-family judge, 20+ human labels, kappa | **Computational report finalized, qualifications apply** | 51 saved V5 condition records, 42 unique runs, 2,304 attempts; 23 execution errors and no recorded judge errors. Counts, summaries, hashes and exact baseline aliases verified. Source-support control accuracy remains 19/35. Supplementary approval judge kappa corrected to 0.3684 (4/6); sample is small. Scenario-family independence and external user impact are not established |
| Experiments E1-E5 | Fixed vs single vs team; defences off/on; playbook on/off; signature ablation; multi-company check | **V5 E1-E4 complete; E5/E2B pilot-only** | V5 E1: 7.3/60 fixed, 36.7/60 single, 38.0/60 team; team is about 3x the single cost for 1.3 extra successes. E2: attack success 2/36 off, 0.33/36 regex, 0/36 semantic; regex blocks 20/36, semantic blocks 36/36 but false-blocks 40% of clean requests. E3 all lessons: 37.3 vs 38.0 off. E4 validation off: 37/60 and 4.7 unsupported claims/60 vs on 38/60 and zero. Three repeats per condition; errors retained. V5 has been viewed; further tuning requires v6 |
| Human impact | External user-impact evidence | **Protocol ready; study pending** | [USER_IMPACT_STUDY.md](USER_IMPACT_STUDY.md) gives a consent-first paired task and analysis plan. No participant results are claimed; collect real data before reporting impact |
| Human control | `interrupt()` approve/edit/reject; exact payload; edit invalidates; pre/post hooks | **Partial** | LangGraph `interrupt()` pauses for approve/edit/reject; exact payload hashes, changed-hash reapproval and replay rejection are tested. Web approvals record the authenticated email; gateway enforces allowlists/budget and logs scrubbed tool summaries. A live recorded process-stop/resume demonstration remains pending |
| Deployment | FastAPI streaming; Compose with app, MCP servers, vector store, Prometheus, Grafana; versioned prompts/model IDs; CI eval gate; alert | **App and clean-machine Compose verified by team; observability demo partial** | FastAPI, NDJSON stream, `/metrics`; configured cross-encoder model ID/cache. Team confirms app + four MCP services + persistent Qdrant + Prometheus/Grafana Compose stack works on a clean machine. Preserve evidence and still demonstrate dashboard/alert. GitHub CI runs the development-only gate; the full local gate verifies the separately supplied protected bundle |
| Prompt foundations | Six-slot prompts for every agent, critic, judge, reflection | **Partial** | Six-slot campaign-drafter, strategy-specialist, content-specialist, and development-reflection prompts are in `config/prompts.json`. A dedicated judge prompt remains incomplete |
| Models | OpenRouter default, different-family judge | **Used in V5 experiments** | LiteLLM routed V5 generation through `claude-haiku-5.5` and judging through the different-family `gpt-4o-mini`; local Qwen3 was not evaluated. Judge/source-support limitations are reported in the evaluation report |
| Submission | One-command README, redrawn diagram, threat model, memory policy, 4-6 page report, experiment log, contribution log, slides, backup demo | **Partial** | README, architecture, report, experiment log, threat model, memory policy and final browser-ready slide deck are in `docs`. Team review/page-limit check, contribution confirmation, live/backup demo, license/data/credential review, and protected-bundle handoff remain |

## Requested stack versus this project

| Requested | In this folder |
|---|---|
| Ollama + Qwen3 | Configured route; local Qwen3 generation not run on this laptop |
| LiteLLM | Integrated in the model gateway; mock-tested, real provider unverified |
| LangGraph | Integrated with SQLite checkpoints and human interrupt/resume |
| PostgreSQL + pgvector or Qdrant | Workspace-scoped persistent Qdrant vectors are implemented locally; Compose config adds a persistent Qdrant service/volume. Team reports clean-machine Compose verification; no PostgreSQL records store |
| Unsloth + PEFT, MLflow | Not present |
| Feedback dashboard | Web app and desktop apps |

A separate repository, `marketmind-ai`, contains work toward the heavier stack (Qdrant index, ported retrieval and approval modules, FastMCP servers); it is not merged here.

## Product readiness P1

| P1 item | Status |
|---|---|
| Target-user validation | **Instrumented, not yet externally validated** — the Feedback page records participant tests, usefulness, clarity, evidence support, completion without help, and manual/assisted time. No external participant results are available; do not infer market fit. |
| Benefit measurement | **Implemented locally** — the app stores and summarizes median manual and assisted time and ratings per account workspace. |
| Editing and evidence review | **Implemented** — the campaign setup has a live preview, additional approved source documents preserve title/date metadata, workflow drafts show claim citations, evidence sources remain visible, and approval editing requires a fresh hash. Edited claims are cleared for re-verification. |
| Account scope | **Clarified** — the product exposes personal-account workspaces and explicitly does not claim organization accounts, roles, or team administration. |
| Real-world boundary | **Clearly enforced** — external publishing and messaging remain mock-only, and the UI and documentation state that the prototype is not ready for real customer-data pilots. |

## Highest-value next steps

1. Deliver the git-ignored protected golden and red-team bundle through the agreed secure channel, and retain the SHA-256 manifest with it.
2. Keep the fresh grouped E1-E4 results and the 45-item κ=1.0 judge calibration in the final presentation with their caveats: source-support accuracy is 19/35 against constructed labels, and none of five expected approval-control `partial` items received that rating.
3. Keep the E4 grounding-validation ablation as the chosen signature experiment and report its trade-off. The rubric says to use the project-brief ablation; it does not prescribe supervisor sign-off.
4. Preserve both E2B results: the tuned follow-up is 1/12 false blocks, while the original is 7/40. Run a larger fresh set before considering enabling the semantic guard.
5. Add external user-impact evidence only after real participant consent and data collection; do not populate the feedback system with fabricated responses.
6. The 72-query retrieval benchmark now covers all six checked-in sample profiles; improve diversity/independent adjudication if making stronger retrieval claims.
7. Record the live process-stop/restart/resume demo and retain the clean-machine Compose verification evidence; show Grafana dashboard/alert behavior.
8. Finish the contribution log, slides, backup demo, source/data license review, credential rotation and generated-output cleanup. Consider account verification/recovery/roles/rate limits before any real pilot.
