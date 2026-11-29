# Guideline status

Checked against `capstone_fullstack_projects.pdf` (the minimum bar on page 3 and the evaluation protocol on pages 5-6). Status is based on what runs in this folder.

**Verified** means exercised on the build machine (tests, live server, browser). **Written, unverified** means the files exist but could not be run there (no Docker).

| Area | Minimum bar | Status | Evidence / gap |
|---|---|---|---|
| Retrieval | Source and date metadata; hybrid BM25 + vectors with RRF; reranker; one query-side technique; passage IDs; Recall@5 on 30+ queries before and after a change | **Mostly implemented** | Verified: multiple source documents retain references/dates; FastEmbed MiniLM vectors, BM25+RRF, query expansion, passage IDs, and a FastEmbed cross-encoder. A fresh 30-query synthetic-profile run improved Recall@5 from 0.7241 to 0.9310 (54/58 labels). Local Qdrant vectors now persist per workspace and rebuild on evidence/model changes; restart reuse is covered by a test. Compose config adds a persistent Qdrant service/volume but remains unverified. The retrieval set is synthetic and narrow |
| Tools and MCP | 3+ FastMCP servers, typed I/O, structured errors, read/write marks, one test per tool | **Done locally** | Four FastMCP servers, typed signatures, structured results, read/write annotations and in-process client tests. Agent allowlists and a 12-call budget are enforced in the gateway. Knowledge-server HTTP transport also passed a localhost smoke test; the four-service Compose stack is unverified |
| Orchestration | LangGraph, typed state, conditional edges, self-correction loop, persistent checkpointer, stop and resume | **Mostly done** | Typed LangGraph state, conditional design routes, one deterministic correction pass, SQLite checkpoint, `interrupt()` approve/edit/reject and resume. Verified resume from a separate Python process after the start process exited. Record the demo for submission |
| Memory | Short-term trimming; long-term store; written policy; memory on/off comparison | **Partial** | Approved lessons are filtered for relevance before the prompt; written policy ([MEMORY_POLICY.md](MEMORY_POLICY.md)); no short-term chat trimming or memory on/off comparison |
| Planning | Plan object; replan on contradiction; ReAct in specialists | **Partial** | Plan object and evidence search are in the graph; contradiction-triggered replan and ReAct loops are not implemented |
| Multi-agent | Supervisor + 3 specialists with own tools, typed hand-offs, single-agent baseline | **Partial** | Strategy/content specialists now have opt-in LiteLLM generation with strict JSON schemas, retrieved-passage ID validation, approved-lesson context and visible model status; deterministic templates remain available. A real OpenRouter model run and E1 (fixed vs single vs team, 3 repeats) are recorded: the single agent matched the team at lower cost. Research/review/publisher use allowlisted tools |
| Security | Threat model; input/output guardrails; least privilege; 30+ attacks; attack success off vs on; false-block rate | **Partial** | [THREAT_MODEL.md](THREAT_MODEL.md); regex guardrails plus an optional semantic layer (off by default, not evaluated). The regex rules block 30/30 attacks they were tuned on but only 10/30 unseen ones, with 2/40 false blocks on held-out clean requests. Full-workflow attack success (judge): 1.7/30 with defences off, 0.7/30 on; the base model resists most attacks itself |
| Improvement | Reflexion loop, human-reviewed lessons, frozen playbook, held-out before/after | **Partial** | Frozen playbook v1 built from development cases only and evaluated on held-out (27.3 to 29.7 of 40, overlapping spread). Lessons are assistant-authored and need human sign-off; no automated reflection loop |
| Evaluation | 60+ cases (about 20 dev / 40+ held-out), outcomes, trajectories, tool use, different-family judge, 20+ human labels, kappa | **Mostly done; human calibration is weak/inconclusive** | 60 cases: 20 dev / 40 held-out with a sealed manifest; CI gate passes. The 20-case human packet is labeled and merged. Task-success inter-annotator kappa is -0.0811 and judge-vs-adjudicated-human kappa is -0.0714; both reviewers agreed on 80% of task-success ratings and the judge matched 85% of adjudicated ratings. For the other three dimensions, all labels were `pass`, so kappa is undefined. Held-out files are readable in the repository; cases cover only one synthetic company |
| Experiments E1-E4 | Fixed vs single vs team; defences off/on; playbook on/off; signature ablation; 3 repeats | **Mostly done** | E1, E2 round 1 and E3 run on the 40 held-out requests with 3 repeats, cost, median/P95 latency and errors ([EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md)). E4 needs the supervisor's ablation; a proposed one was run. E2 round 2 (semantic guard on a fresh attack set) is written but not run |
| Human control | `interrupt()` approve/edit/reject; exact payload; edit invalidates; pre/post hooks | **Partial** | LangGraph `interrupt()` pauses for approve/edit/reject; exact payload hashes, changed-hash reapproval and replay rejection are tested. Web approvals record the authenticated email; gateway enforces allowlists/budget and logs scrubbed tool summaries. No separate process-level stop/resume demonstration |
| Deployment | FastAPI streaming; Compose with app, MCP servers, vector store, Prometheus, Grafana; versioned prompts/model IDs; CI eval gate; alert | **Partial** | Verified: FastAPI, NDJSON stream, `/metrics`; configured cross-encoder model ID and cache. Compose now defines app + four MCP services + persistent Qdrant + Prometheus/Grafana and one alert; Docker services remain unverified. The CI gate passes on the regenerated, sealed 20/40 split |
| Prompt foundations | Six-slot prompts for every agent, critic, judge, reflection | **Partial** | Six-slot campaign-drafter, strategy-specialist and content-specialist prompts are in `config/prompts.json`. Judge and reflection prompts remain incomplete |
| Models | OpenRouter default, different-family judge | **Mostly done** | LiteLLM routes Ollama/Qwen3 and OpenRouter (live status check in the UI). Real generation with `claude-haiku-5.5` and a different-family judge (`gpt-4o-mini`) are used in E1-E4; the judge is calibrated only against constructed controls, not human labels. `qwen3:4b` is not installed on this laptop |
| Submission | One-command README, redrawn diagram, threat model, memory policy, 4-6 page report, experiment log, contribution log, slides, backup demo | **Partial** | README, diagram, threat model, memory policy, report, experiment log and contribution log drafts are in `docs`. Slides and demo recording are outside this folder |

## Requested stack versus this project

| Requested | In this folder |
|---|---|
| Ollama + Qwen3 | Configured route; model generation not run on this laptop |
| LiteLLM | Integrated in the model gateway; mock-tested, real provider unverified |
| LangGraph | Integrated with SQLite checkpoints and human interrupt/resume |
| PostgreSQL + pgvector or Qdrant | Workspace-scoped persistent Qdrant vectors are now implemented locally; Compose config adds a persistent Qdrant service/volume. The Compose deployment is unverified; no PostgreSQL records store |
| Unsloth + PEFT, MLflow | Not present |
| Feedback dashboard | Web app and desktop apps |

A separate repository, `marketmind-ai`, contains work toward the heavier stack (Qdrant index, ported retrieval and approval modules, FastMCP servers); it is not merged here.

## Product readiness P1

| P1 item | Status |
|---|---|
| Target-user validation | **Instrumented, not yet externally validated** — the Feedback page records participant tests, usefulness, clarity, evidence support, completion without help, and manual/assisted time. Pilot records do not prove market fit. |
| Benefit measurement | **Implemented locally** — the app stores and summarizes median manual and assisted time and ratings per account workspace. |
| Editing and evidence review | **Implemented** — the campaign setup has a live preview, additional approved source documents preserve title/date metadata, workflow drafts show claim citations, evidence sources remain visible, and approval editing requires a fresh hash. Edited claims are cleared for re-verification. |
| Account scope | **Clarified** — the product exposes personal-account workspaces and explicitly does not claim organization accounts, roles, or team administration. |
| Real-world boundary | **Clearly enforced** — external publishing and messaging remain mock-only, and the UI and documentation state that the prototype is not ready for real customer-data pilots. |

## Highest-value next steps

1. Run a process-stop / restart / resume demo, then verify the HTTP MCP services with Docker Compose on another machine.
2. Improve human-judge calibration: review the task-success disagreements and collect a more varied set of 20+ labeled outputs so all dimensions have meaningful variation; the current scores and undefined kappas are recorded in `eval/judge_calibration/human_agreement_report.json`.
3. Ask the supervisor for the E4 ablation; replace `eval/experiments/e4_grounding_ablation.json` if it differs.
4. Run `eval/experiments/e2b_layered_defences.json` to evaluate the semantic guard on the fresh attack set; enable it by default only if false blocks and latency are acceptable.
5. Relax the lexical claim-support check for honest "no claims about X" statements (it rejects them), then re-run E1 as a new, labelled iteration.
6. Independently label 30+ retrieval queries and rerun Recall@5; keep the current set as development evidence only.
7. Add email verification, account recovery, roles, and rate limiting; verify the persistent Qdrant Compose service on a clean machine.
8. Finish the contribution log, slides, backup demo, and source/data license review.
