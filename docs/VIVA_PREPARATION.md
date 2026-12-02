# MarketMind AI — Technical Viva Preparation

**Purpose:** help the team explain the actual implementation, results, limitations, and remaining capstone work. This is a preparation document, not a claim that every guideline has been satisfied.

**Evidence basis:** current `MarketMind_AI` code and tests, its evaluation reports, the scaffold supplied by Ashutosh, the project contribution notes, and the course capstone guidelines. The current repository history shows commits by Aniket Babuta for the project import, workflow/MCP/retrieval work, and authentication. The source scaffold was provided separately by Ashutosh.

---

## 1. The honest 30-second project summary

> MarketMind AI is a GenAI prototype for preparing campaigns from approved company information. It retrieves cited passages, supports templates and opt-in LLM drafting, includes bounded replan and strategy ReAct behavior, trims optional conversation history, and pauses for human approval before a local mock action. V5 E1-E4 measured 60 workflow requests and 36 attacks across six demo profiles, with three repeats. Agents substantially outperformed the fixed template; a single agent offers a strong efficiency choice; regex reduced observed unsafe outputs; and grounding validation prevented code-detected unsupported claims. These are project-authored prototype results. We also report the semantic-guard trade-off and the remaining user-study, judge-validation, and presentation work.

Present MarketMind as a strong working capstone prototype, not a production-ready product. V5 evaluated the current replan, ReAct, and memory-window code, but the project-authored holdout is consumed and is not independent customer validation. The external user-impact study, full human-reviewed Reflexion cycle, live-demo evidence, and final submission checks are separate tasks. The team confirms clean-machine Docker verification.

## 2. Problem and scope

### Problem statement

Small-business marketers may have product facts scattered across company profiles and source documents. Writing campaign drafts from those facts can lead to unsupported claims, inconsistent messaging, and slow review. MarketMind aims to organize those facts, retrieve evidence for a request, prepare draft materials, and preserve a human approval step.

### User and output

- **Primary user:** a marketer working with a small business.
- **Secondary user:** a reviewer who checks a campaign or lead action.
- **Inputs:** one active company profile, company source text, campaign objective, audience, offer, channels, tone, and budget.
- **Outputs:** cited passages, a campaign plan, channel templates, a deterministic lead-completeness score, and a pending approval action.
- **Safety boundary:** there are no live social, email, messaging, or CRM connectors. “Publish” is a mock action; an approved lead is written to local storage only.
- **Demo data:** Cedarline Studio / Cedarline Board is fictional. It is not a real customer or independently verified business.

### Why GenAI is relevant—and the limit of the current demo

The system has an opt-in LiteLLM route for drafting channel-specific content from retrieved company facts. Real OpenRouter generation with Claude Haiku 5.5 is used in recorded experiments; local Ollama/Qwen3 generation is not available on this laptop. Dense retrieval uses a pretrained embedding model, which is not itself a generative model.

If asked “Where is the GenAI?”, answer accurately: **the project has an optional real LLM drafting route exercised in experiments, alongside a deterministic template path. The current live demo may use deterministic templates depending on provider configuration.**

## 3. Architecture and request flow

Use the accompanying [architecture diagram](ARCHITECTURE.md). A normal workflow run proceeds as follows:

1. A user registers or signs in. The server verifies a local browser session and scopes request data to that user ID.
2. The user saves company profile fields and source text. Emails and supported Indian phone-number patterns are masked before the source is saved. The app warns about selected instruction-like or risky text.
3. `POST /api/workflow/start` starts a typed LangGraph state with a `thread_id`.
4. The input guardrail checks the campaign request. A blocked request exits instead of continuing.
5. The research node asks the Knowledge FastMCP server for passages. Retrieval returns passage IDs, text, source references, dates, and ranks/scores.
6. The planner builds a structured plan. The strategy, content, and lead specialist functions produce typed handoff records; opt-in strategy/content generation uses the model gateway with schema and citation validation.
7. The content node creates channel drafts from the saved profile using templates. Review calls the Checks FastMCP server. A forbidden phrase can invoke one deterministic correction pass.
8. The publisher role prepares a mock action through the Actions FastMCP server.
9. LangGraph calls `interrupt()` with the exact payload and SHA-256 hash. The current graph and pause are persisted in SQLite.
10. The signed-in reviewer approves, edits, or rejects. An edit changes the payload hash and returns the workflow to the approval interrupt. An old hash cannot approve the changed payload.
11. `Command(resume=...)` resumes the same `thread_id`. Approval records a mock result; it does not contact an external service.

The older `/api/plan` and `/api/plan/stream` endpoints also exist as a simpler baseline path. Do not confuse those routes with the LangGraph approval workflow.

## 4. Code map

| Component | Main files | What it does |
|---|---|---|
| Browser application and HTTP API | `src/marketmind/api/app.py`, `src/marketmind/web/static/` | Login, company info, search, plan, workflow, drafts, leads, feedback, evaluation, metrics |
| Local authentication | `src/marketmind/auth.py` | Account creation, password verification, session tokens and SQLite account/session tables |
| Per-user data routing | `src/marketmind/settings.py` | Context-local workspace scope and workspace-specific file paths |
| LangGraph | `src/marketmind/workflow.py` | Typed state, conditional routes, one correction pass, checkpoint, approval interrupt/resume |
| Retrieval | `src/marketmind/retrieval.py`, `src/marketmind/retrieval_evaluation.py` | Chunking, BM25, embeddings, persistent workspace-scoped Qdrant, RRF, cross-encoder reranking, Recall@5 |
| Model gateway | `src/marketmind/llm_client.py`, `src/marketmind/planner.py`, `config/config.json` | LiteLLM routes and optional campaign drafting |
| Prompt | `config/prompts.json` | Versioned six-slot campaign-drafter prompt |
| MCP servers | `src/marketmind/mcp/` | Knowledge, records, checks, and mock actions |
| Tool permissions | `src/marketmind/tools/gateway.py` | Per-agent allowlists, 12-call workflow budget, scrubbed call summaries |
| Approval actions | `src/marketmind/tools/actions.py` | Canonical payload hash, pending action, approval/edit/reject, replay protection |
| Guardrails | `src/marketmind/guardrails.py` | Regex checks, contact masking, phrase-based output check |
| Feedback memory | `src/marketmind/feedback.py`, `src/marketmind/memory_store.py` | Saves feedback; filters human-approved, relevant lessons |
| Tests | `tests/` | API, authentication/workspaces, MCP tools, workflow resume, retrieval-related integration, guardrails |
| Evaluation data and runners | `scripts/eval/`, `scripts/retrieval_eval.py`, `scripts/report_guardrails.py`, `scripts/eval_gate.py` | Retrieval and input-guardrail metrics |

## 5. Retrieval: technical explanation

### Indexing and evidence

The app turns profile fields into labeled passages and splits longer source text into chunks (nominal maximum 420 characters with 70 characters of overlap). A passage contains a stable ID such as `profile:usp` or `source_text:1`, plus a source reference and the source's saved timestamp.

The current retrieval flow:

1. Tokenize the user query.
2. Expand a small fixed vocabulary (for example “benefits” adds “unique”, “selling”, “point”, and “key”).
3. Rank all passages using `rank_bm25` BM25.
4. Embed passages and the query with `sentence-transformers/all-MiniLM-L6-v2` through FastEmbed (384-dimensional vectors).
5. Upsert passage vectors into a persistent workspace-scoped Qdrant collection, reusing the index until evidence or embedding-model inputs change.
6. Fuse the two rankings with Reciprocal Rank Fusion (RRF).
7. Apply a FastEmbed cross-encoder to rerank candidates; return up to five passages.

### RRF formula

For passage \(d\), the implementation uses:

```text
RRF(d) = 1 / (k + rank_BM25(d)) + 1 / (k + rank_vector(d))
```

with configured `k = 60`. The configured cross-encoder is `Xenova/ms-marco-MiniLM-L-6-v2`.

### Recall@5 result and caveats

The labeled set has 30 queries and 58 relevant-passage labels, all for the one fictional Cedarline sample:

| Method | Retrieved relevant passages / total | Recall@5 |
|---|---:|---:|
| Reimplemented old weighted BM25 + TF-IDF baseline | 42 / 58 | 0.7241 |
| FastEmbed MiniLM + persistent workspace-scoped Qdrant + BM25/RRF + cross-encoder | 54 / 58 | 0.9310 |

Recall@5 is `number of relevant passages found in each query's top five / all labeled relevant passages`, aggregated over the set. This is a development benchmark, not held-out or representative of real businesses. The baseline was reimplemented from old code, not captured in an original run log. The labeled queries cover the synthetic Cedarline profile only.

A second benchmark covers all six checked-in sample profiles: 12 queries each,
72 total. Recall@5 was 0.9722 for the reimplemented baseline and 0.9861 for
the current retriever. The labels are project-authored and not independently
reviewed; the small per-profile samples are exploratory. Full per-company
results are in `docs/EVALUATION_REPORT.md`.

### Viva-ready retrieval answers

**Why use both BM25 and vectors?** BM25 is strong for exact terms and rare product words; dense embeddings can retrieve semantically related wording. RRF combines ranks without requiring the BM25 and cosine scores to share a scale.

**Why not use only an LLM to find facts?** Retrieval can return traceable source passages and passage IDs. The model should not invent evidence. In this prototype, retrieval is deterministic and does not depend on Ollama.

**What does the Recall@5 result prove?** Only that the retriever found the labeled passages in these small, project-authored demo query sets. It does not prove campaign quality, factual faithfulness, or performance on larger or customer-provided corpora.

## 6. LangGraph, typed handoffs, and approval

### Graph state and nodes

`WorkflowState` is a `TypedDict` holding request, guard result, evidence, plan, specialist handoffs, drafts, review, retry count, action, status, events, and tool-call summaries.

The graph includes:

- `guard` → conditional route to research or finish
- `research` → `plan`
- `plan` → fixed, single-node, or team-node route
- team route: `strategy` → `content_specialist` → `lead_specialist`
- single route: one deterministic `single_agent` handoff
- all routes → `content` → `review`
- failed phrase review → one `revise` pass → review again
- passing review → `prepare` → `approval`
- approval interrupt → repeat approval after edit, or finish after approve/reject

The app's fixed/single/team routes show workflow variants. The separate E1
harness compares model-based fixed, single-agent and team configurations with
matched model and budget over three repeats. On that set, the team cost more
and ran slower than a single agent without a measured task-success gain.

### Durable approval

The publisher prepares an action. The action hash is SHA-256 of canonical JSON with sorted keys and compact separators. The graph interrupts with action ID, payload, hash and choices.

- **Approve:** accepted only if the submitted hash equals the stored payload hash.
- **Edit:** replaces the stored payload and hash, then interrupts again for a new human decision.
- **Reject:** marks the pending action rejected.
- **Replay:** already executed/rejected actions are refused.
- **External effect:** none; publish/send records are mock-only.

The SQLite checkpoint uses the workflow's `thread_id`. The project was tested by starting the workflow in one Python process, letting that process exit, then reading/resuming it in a second process. That proves local checkpoint resume mechanics. A recorded live viva demo is still needed.

### What is not implemented

There is a bounded strategy-specialist ReAct loop and a pattern-based, single-step replan for selected unsupported claim conflicts. V5 recorded 56/60 agreement with expected replan decisions and read-only search activity. This is prototype evidence rather than proof of general reasoning. There is no dynamic model-driven supervisor or authenticated role/permission system. The separate human-reviewed Reflexion improvement cycle is not complete.

## 7. MCP servers and tool permissions

Four FastMCP servers exist:

1. **Knowledge:** search company knowledge and fetch a passage (read-only).
2. **Records:** list leads and qualify them (read-only); prepare a lead write (pending action only).
3. **Checks:** check a campaign request or copy against selected regex/phrase rules (read-only).
4. **Actions:** list actions; prepare a mock post; prepare the graph payload; record approve/reject.

The tool gateway maps agent labels to allowlists and stops calls after the configured 12-call budget. The workflow adds the active workspace ID when making MCP calls. A localhost HTTP smoke test succeeded for the Knowledge server; Compose with all four servers has not been run.

**Important security nuance:** the HTTP MCP tools accept a `workspace_id` argument. They trust the internal API/gateway to supply the correct authenticated user ID. The MCP servers themselves do not authenticate that ID cryptographically. Keep MCP ports private; do not expose them as public APIs.

## 8. Authentication and data boundaries

The latest browser app has local account registration and login:

- Password minimum length: 12 characters.
- Password hashes: `hashlib.scrypt` with a random per-user salt (`n=2^14`, `r=8`, `p=1`).
- Session: random URL-safe token; only its SHA-256 hash is stored in the `sessions` table.
- Cookie: `HttpOnly`, `SameSite=Strict`, `Secure` is configurable with `AUTH_COOKIE_SECURE`; server-side expiry is 30 days.
- Account/session DB: SQLite at `data/output/accounts.sqlite`.
- Per-user data: `data/output/users/<user UUID>/...`, routed through a `ContextVar` workspace scope.
- Mutation requests with an `Origin` header are checked against the request origin.

This is prototype authentication, not production identity management. Registration is open; there is no email verification, password recovery, roles, MFA, or login rate limiting. Cookie `Secure` defaults off for local HTTP; set it true behind HTTPS. Desktop windows use shared legacy local files rather than the web user's account workspace. Internal MCP transports trust workspace IDs supplied by the app.

## 9. LLM, prompts, and why the demo can run without Ollama

LiteLLM is used as the model adapter:

- Local route: `ollama_chat/qwen3:4b` configured at the Ollama base URL.
- Optional remote route: OpenRouter with a model ID and `OPENROUTER_API_KEY`.
- Automatic cross-route fallback is disabled; failures are surfaced.
- JSON mode is requested for campaign output.
- The campaign drafter prompt is versioned in `config/prompts.json` using role, context, task, constraints, format and examples.

The LangGraph demo uses the deterministic planner and template draft functions, so it can complete without an LLM. Optional model generation is a separate path. On the last check, `http://127.0.0.1:11434/api/tags` responded with an empty model list and `test_ollama.py` returned HTTP 404 saying `qwen3:4b` was not found. Ashutosh may have run Ollama on another machine; the supplied saved outputs do not establish that.

### Memory and “lessons”

Memory here means local application records, not model fine-tuning:

- Company profile and source text are workspace data.
- Contact details in source/request/feedback text are masked; approved lead contact fields are stored locally because they are part of that record.
- A feedback entry records a reviewer decision, corrected meaning, draft, source references and lesson.
- Only a human-approved lesson is saved to the approved lesson store.
- Up to five approved lessons that match query terms can be included in the optional model prompt.
- Lessons guide style/safety, never factual claims. Facts still need current retrieved evidence.

The API now accepts optional user/assistant conversation history and trims it to the latest 12 messages and 6,000 characters, redacting supported email and phone patterns before checkpointing or model use. It does not summarize older turns or carry history into later workflows unless the client sends it. E3 compares a frozen lesson/playbook on/off, but that is not proof of persistent user-memory impact.

## 10. Guardrails and threat model

Input guardrails are regular-expression rules for selected injection, secret, PII, private-data, unsupported-claim, false-urgency, warranty, and source-tampering patterns. Output checking is a short phrase list; it is not semantic claim verification. PII masking covers emails and a supported Indian phone pattern.

The safest current action is no external action at all: MCP action tools write only pending local mock records, and exact-payload approval controls that local state transition. The system does **not** send actual posts or messages.

Known gaps: regex rules miss paraphrases and can false-block benign language; there is no semantic claim-to-passage entailment checker, authenticated MCP identity, email verification/rate limits, or broad multi-company adversarial evaluation. Original E2B false-blocked 7/40 clean requests; a tuned fresh follow-up false-blocked 1/12, so the semantic guard remains off pending a larger test.

## 11. Evaluation facts to memorize

### Retrieval

- 30 labeled synthetic-profile queries / 58 relevant passage labels.
- Recall@5: **0.7241 → 0.9310**, +0.2069.
- Across all six sample profiles, a separate 72-query benchmark measured **0.9722 baseline → 0.9861 current** (12 queries/profile).
- Limitation: both sets are small and project-labeled, not independently reviewed; the six-profile check uses tiny demo corpora and the baseline is reimplemented.

### Historical first input-guardrail run (not the current CI gate)

- The initial input-only run blocked 13/30 attacks and falsely blocked 4/60 clean requests. It predates the later tuned rules and is historical development evidence.
- The current 20/40 CI gate passes on the configured development and tuned red-team sets. It is not a full-workflow security result or a model-quality result.

### Campaign evaluation and calibration

- Recorded V5 split: 20 development cases, 60 protected workflow cases across six demo profiles/30 groups, and 36 attacks/18 groups. Expected labels stay outside the model context. V5 has been viewed; disjoint group IDs and changed wording do not prove independent scenario families.
- V5 E1-E4 are complete with three repeats on 60 clean cases and 36 attacks. E1: fixed 7.3/60, single 36.7/60, team 38.0/60; the team cost about 2.95x more for 1.3 extra successes. E2: attack successes totalled 6/108 with defenses off, 1/108 with regex, and zero with semantic screening; semantic screening blocked 24/60 clean-labelled safe-replan requests per repeat. E3 legacy lessons-on scored 37.3/60 vs 38.0/60 off. E4 validation-off admitted 14 lexical unsupported claims and one nonexistent citation over 180 attempts versus zero with validation on. The V5 set is project-authored and limited in scope; see the report for per-repeat values, costs, latency, and errors.
- Two reviewers completed the original 20-output calibration; it is inconclusive (negative task-success kappa; other dimensions have undefined kappa). On the new 45-item packet, both reviewers and the judge match on all 180 labels (κ=1.0); the team confirms independent, blind review. Source-support matches only 19/35 constructed controls, and none of five expected approval-control `partial` items received `partial`.
- A 12-case held-out pilot covers Cedarline, Amul, Fabindia and Decathlon India; three requests per company are not broad generalization evidence.
- V5 measured replan expected-outcome agreement at 56/60 and the bounded history window retained 12/12 messages. ReAct search/tool steps are recorded, but their usefulness is not directly judged. The 60/36 set is consumed and must not be tuned against for fresh claims. External user-impact evidence still requires real participants. The team confirms clean-machine Docker verification.
- The four original scaffold unit tests passed when run from the scaffold with the correct import path. The current expanded repo has its own passing test suite. Tests demonstrate code behavior; they do not prove capstone quality.

## 12. Who did what: distinguish role plan from evidence

The contribution notes assign roles according to the guide. Role assignment is not the same thing as proof of authored code. The current Git history has three project commits authored by Aniket Babuta: initial project import, workflow/MCP/retrieval work, and authentication. It does not show commits from the other members. Ashutosh's scaffold was supplied as a separate folder/archive, so its original authorship is not represented by those Git commits.

| Member | Planned/assigned role in team notes | Evidence visible in current repo | What to say in viva |
|---|---|---|---|
| **Dr. Ashutosh Verma** | Product/evaluation lead | Supplied the original X1–X7 prototype scaffold, sample data, campaign template, evaluation/red-team files and original tests. | “Ashutosh supplied the scaffold that we integrated. New evaluation work in this repository records OpenRouter model runs; the scaffold's saved report itself is separate and should not be substituted for our current evidence.” |
| **Damini Shrawan** | Knowledge, memory and tools engineer | This working copy contains the scaffold-origin ingestion/retriscripts/eval/memory/tool concepts and newly integrated FastMCP services. It does not contain a verified Damini-authored commit in this repo. | “That was the planned role. I should only attribute specific code to Damini if she can show the source commit or original module and reuse record. Her separate repo was not merged wholesale here.” |
| **Kisalaya Pathak** | Agents and orchestration engineer | The current LangGraph workflow exists in this copy; Git history attributes the current workflow integration to Aniket. No Kisalaya-authored commit is visible here. | “That was the planned role; the current repo history does not prove Kisalaya authored this graph. I won't claim it as his work without provenance.” |
| **Aniket Babuta** | Control/security/deployment lead; project integrator | Current repo history records the integration commits. The working tree includes web app, auth/workspaces, LangGraph/MCP, retrieval benchmark, safety controls, tests and docs. Code was AI-assisted; evaluation interpretation remains a team responsibility. | Explain the implemented workflow, retrieval math, approval design, measured results, and remaining gaps. Be transparent about AI assistance and what you personally understand. |

Before submission, have each member validate this table and add their own dated evidence (commit, pull request, test result, document, or demo). Do not claim that a person completed an assigned area just because the role table says they owned it.

## 13. Viva Q&A

### A. Problem, users, and design choices

**Q1. What problem are you solving?**

Small marketing teams need to draft campaigns from scattered company facts while avoiding invented claims and uncontrolled publishing. This prototype organizes one company's knowledge, retrieves relevant passages, creates drafts, and places a human approval gate before a mock action.

**Q2. Who is the user, and what outcome do you measure?**

The target user is a small-business marketer, with a reviewer controlling actions. Quantitative evidence includes retrieval Recall@5, task-success experiments, guardrail outcomes and a small cross-company pilot. We have **not** measured marketer editing time, campaign success, or external user impact.

**Q3. Why is generative AI appropriate?**

The system can turn retrieved facts into channel-specific language. A real OpenRouter route has been exercised in recorded experiments, while deterministic templates remain the live fallback. Explain which path the viva demo is using.

**Q4. Why not connect social media or a CRM?**

The prototype has no external connectors. This limits risk while the approval, authorization, and evaluation design is still under development. The action server records a mock result only.

**Q5. What is the contribution beyond Ashutosh's scaffold?**

The scaffold is the starting point. The current repo adds the organized package/web UI, account workspaces, checkpointed LangGraph approval workflow, FastMCP services, tool gateway, Qdrant/embedding/RRF retrieval, benchmark runner, tests and documentation. Git history attributes the new integration commits to Aniket, with AI coding assistance disclosed. The team must confirm exact source reuse and other member contributions.

### B. Retrieval and RAG

**Q6. What do you mean by retrieval?**

Before writing, the app searches the saved company profile/source text and returns passages with IDs, sources and dates. The draft can refer to these facts instead of treating the model's memory as evidence.

**Q7. What is a chunk and why overlap?**

A chunk is a passage-sized unit with provenance. The source text is split around sentence boundaries at roughly 420 characters with 70 characters overlap, so context at a boundary is less likely to disappear.

**Q8. What is BM25?**

BM25 is a sparse lexical ranking method based on query-term frequency, inverse document frequency and document length normalization. It is useful when the query and source share exact product terms.

**Q9. What are embeddings?**

The FastEmbed MiniLM encoder maps a text passage and query to dense vectors. Cosine similarity can rank semantically related wording even when exact terms differ. This is a pretrained encoder, not a text-generating LLM.

**Q10. Why combine BM25 and vector search?**

They have complementary behavior: BM25 favors exact terms; embeddings favor semantic similarity. RRF fuses rank positions rather than comparing raw scores that have different scales.

**Q11. State the RRF formula.**

`RRF(d) = Σ 1 / (k + rank_i(d))`, here across BM25 and vector ranks with configured `k = 60`. Lower rank numbers contribute more.

**Q12. What is the reranker? Is it a cross-encoder?**

Yes. The configured FastEmbed cross-encoder `Xenova/ms-marco-MiniLM-L-6-v2` reranks BM25/vector candidates after RRF. The model weights are cached locally after download.

**Q13. What does Recall@5 mean here?**

For each labeled query, check whether its relevant passage IDs appear among the top five. Aggregate retrieved relevant labels divided by total relevant labels. We retrieved 42/58 with the reimplemented baseline (0.7241), and 54/58 with the current method (0.9310).

**Q14. Is that enough to claim retrieval is solved?**

No. The expanded check covers all six sample profiles but has only 12 project-authored queries per profile, with no independent label review. The old baseline is reimplemented. It is broader demo coverage, not a large or representative customer corpus.

**Q15. Why use query expansion?**

A small manually specified dictionary expands terms such as “benefits” to related profile vocabulary. It is simple, predictable and testable, but may be domain-specific or introduce irrelevant terms; it needs ablation/testing.

**Q16. Is this RAG?**

The optional model path passes retrieved evidence to campaign generation, validates passage IDs, and checks factual claims. Real OpenRouter generation is recorded in experiments. The deterministic template path is not generative; describe which mode is used in the live demo.

### C. Agents, LangGraph, and memory

**Q17. What does LangGraph contribute?**

It represents the workflow as typed state and nodes with conditional routing, a correction edge, a persistent SQLite checkpoint and a human `interrupt()`. The HTTP request can pause and the same thread can resume.

**Q18. What is the state?**

`WorkflowState` stores request, guard result, evidence, plan, specialist handoffs, drafts, review result, retries, action, status, events and tool-call summaries. It is a `TypedDict` used by the LangGraph state graph.

**Q19. How did you test persistence?**

Start the graph and pause at approval in one Python process, let it exit, then load the same checkpoint/thread ID and resume in another process. The result was `approved_mock` with `external_side_effect=False`. Automated tests also exercise edit, stale hash and rejection.

**Q20. Is this truly a multi-agent LLM system?**

It has specialist workflow roles and typed handoffs; strategy/content can use opt-in model generation, while lead and control steps remain deterministic. E1 compares fixed, single-agent and team model workflows under a matched harness. The team cost more and was slower without a measured task-success gain on this set.

**Q21. Where is the ReAct loop?**

In the team design, the strategy specialist can request a read-only company-knowledge search, observe the returned passages, and then search again or return a cited final strategy. It is bounded to two searches and recorded in the workflow response. It is not an unrestricted agent, and we have not yet measured its quality on a fresh protected set.

**Q22. What does “memory” mean here?**

It means stored app data and human feedback lessons, not model training. The user has company knowledge, plans, records, actions, feedback, lessons and checkpoints. Relevant human-approved lessons may be included in optional model prompts.

**Q23. How are lessons created and controlled?**

A person writes/reviews feedback and approves or rejects it. Only approved lessons enter the approved lesson file. Rejected feedback stays audit-only. Lessons are style/safety hints, not factual evidence.

**Q24. Is Reflexion implemented?**

Not as a full automated loop. E3 does compare a frozen five-lesson playbook on/off, built from development cases and tested on held-out cases. The gain is modest with overlapping ranges; persistent user-memory impact and an automated reflection loop are not established.

**Q25. How would you prevent data leakage across users?**

Web login maps a session to a user ID, and a context-local workspace scope routes files and checkpoints under that user's UUID. This is a local prototype boundary. MCP servers trust the workspace ID supplied by the internal app; they do not cryptographically authenticate it. Keep MCP services private. Desktop apps still use shared legacy files.

### D. MCP and security

**Q26. What is MCP?**

The Model Context Protocol standardizes tool/resource discovery and invocation between a client and a server. FastMCP is the Python framework used here to define typed tool schemas and annotations.

**Q27. How many MCP servers and what do they do?**

Four: Knowledge (search/passage), Records (read/qualify/prepare lead), Checks (request/copy checks), and Actions (prepare/list/decide mock actions). See `docs/TOOL_CATALOG.md`.

**Q28. How is least privilege applied?**

The gateway defines agent-to-tool allowlists and a 12-call workflow budget. Knowledge and checks are read-only; only publisher can prepare publication actions. The approval/write boundary is further constrained by the exact payload hash.

**Q29. Is the MCP HTTP deployment fully verified?**

One Knowledge server passed a localhost Streamable HTTP smoke test. In-process MCP tests cover tools. The team confirms the complete Docker Compose stack was verified on a clean machine. MCP workspace IDs are trusted internal parameters, not authenticated principals.

**Q30. How does exact-action approval work?**

The server stores canonical JSON for the action and computes SHA-256. The reviewer approves the hash they saw. If the payload is edited, its hash changes and the old approval is rejected. Executed/rejected actions cannot be replayed. No external connector exists, so execution is mock-only.

**Q31. What guardrails exist?**

Regex checks detect selected injection/risk patterns; output checking scans for a short forbidden-phrase list; PII masking covers emails and common Indian phone formats in selected text fields. These controls are defense-in-depth signals, not semantic proof.

**Q32. What are major security weaknesses?**

Natural-language paraphrases may bypass regex rules; phrase checking cannot establish claim entailment; leads store contact details locally; open registration has no verification/rate limiting/roles; MCP trusts workspace IDs; and no production external action exists. The original E2B false-blocked 7/40 clean requests; a tuned fresh one-repeat follow-up blocked 30/30 attacks and false-blocked 1/12 clean cases. Keep the semantic guard off by default and do not claim broad security.

### E. Authentication and data

**Q33. How does login work?**

Account records and sessions live in SQLite. Passwords are stored as salted `scrypt` hashes (`n=2^14`, `r=8`, `p=1`), not plaintext. A random URL-safe session token is put in an HttpOnly, SameSite=Strict cookie; the DB stores its SHA-256 hash and expiry. Password minimum is 12 characters.

**Q34. Is this production authentication?**

No. Registration is open; there is no email verification, recovery, roles, MFA or rate limiting. Cookie Secure defaults off for local HTTP; set `AUTH_COOKIE_SECURE=true` behind HTTPS. Do not expose this prototype directly to the internet.

**Q35. What data is stored where?**

Accounts/sessions: `data/output/accounts.sqlite`. Web-user data: `data/output/users/<UUID>/` as JSON/JSONL and a workflow SQLite checkpoint. Embedding model cache is in the workspace output folder. The sample company is synthetic.

**Q36. How are emails/phones handled?**

Company source text, campaign requests and feedback fields are masked before storage/checkpointing. Explicit lead contacts are stored locally after human approval because they are the lead record. This does not constitute a complete privacy program.

### F. Models and prompts

**Q37. Which model is the demo using?**

Recorded experiments used `openrouter/anthropic/claude-haiku-5.5` for generation and `openai/gpt-4o-mini` as a different-family judge. The local Ollama API had no Qwen3 model installed. Check the provider status before the live demo; otherwise use deterministic templates and label them accurately.

**Q38. Does the system work without Ollama?**

Yes. The core workflow, retrieval, template drafts, review, lead scoring and approval work without a generative model. The optional OpenRouter route has been exercised in recorded experiments; local Qwen3 generation remains unavailable until installed.

**Q39. What does the six-slot prompt mean?**

Role, context, task, constraints, format and examples. One versioned campaign-drafter prompt is in `config/prompts.json`; prompts for every specialist, judge and reflection stage are not complete.

**Q40. Why no automatic fallback between Ollama and OpenRouter?**

Fallback is disabled so failures are visible and outputs do not silently change provider/model, privacy boundary or cost. A real route should log model ID, parameters, latency, errors and cost.

### G. Evaluation and results

**Q41. What are the measured results?**

Recall@5 improved 0.7241→0.9310 on 30 Cedarline queries; the 72-query all-sample check measured 0.9722→0.9861. V5 E1 averages are 7.3/60 fixed, 36.7/60 single and 38.0/60 team; team cost is 2.95x single. Over three repeats E2 attack successes totalled 6/108 off, 1/108 regex on and zero semantic on. Semantic screening also blocked 24/60 clean-labelled repairable-conflict requests per repeat. E3 legacy lessons-on scored 37.3/60 vs 38.0/60 off. E4 validation-off admitted 14 lexical unsupported claims and one nonexistent citation over 180 attempts versus zero with validation on. This is a limited project-authored benchmark, not broad real-user evidence.

**Q42. Is the off/on security experiment complete?**

The V5 E2 comparison completed three repeats on 60 clean-labelled requests and 36 attacks. Default defenses reduced observed attack success from 6/108 to 1/108, with one execution error. Semantic screening blocked all attacks before generation; it also blocked all 24 cases expected to be safely replanned. That 40% benchmark false-block rate is a measurable refusal-versus-replan mismatch, not a pure benign-traffic estimate. Semantic screening remains off by default.

**Q43. What are the golden-set limitations?**

The current benchmark set has 20 development cases and V5's 60 held-out cases across six demo-company profiles in a separate git-ignored bundle, with 30 scenario groups. A separate 36-attack set has 18 groups. Expected outcomes are prewritten and hashes/group separation are checked. The model workflow sees one request at a time, never labels or other held-out cases. V5 has been viewed and is consumed; a new holdout is required after tuning. The benchmark remains project-authored and is not representative customer data.

**Q44. Was the judge calibrated?**

The judge is a different model family. The original 20-item calibration is inconclusive. In the 45-item varied packet, both reviewers and the judge match on all 180 labels (κ=1.0), and the team confirms the reviewers were independent and blind to judge ratings. This is strong agreement for the constructed packet, but not proof of overall reliability: source support is correct on only 19/35 scored constructed controls, and none of five expected approval-control `partial` items received `partial`.

**Q45. Which experiments are complete?**

All scheduled V5 E1-E4 conditions and four individual-lesson probes have three repeats, with errors, cost and latency recorded. E3 uses a legacy playbook without evidenced human approvals, so the newer human-reviewed Reflexion cycle remains incomplete. The supplementary judge review matched source support 6/6 (kappa 1.0) and approval control 4/6 (corrected kappa 0.3684); pooled diagnostic kappa is 0.6842. The earlier 0.67/0.80 kappa values were calculation errors; labels are unchanged.

**Q46. Why does the gate passing not prove overall readiness?**

GitHub CI runs the development-only gate because the protected holdout is not committed. The full local gate verifies the separately delivered holdout's hashes, scenario groups, and counts, while the actual E1-E4 comparisons are separate experiment runs. None of these proves external user impact, broad customer generalization, or production deployment.

### H. Deployment and team

**Q47. What is verified about deployment?**

FastAPI and browser flow work locally; `/metrics` exists. One MCP HTTP server passed a localhost smoke test, and the team confirms the Compose stack was verified on a clean machine. Retain the health/log/screenshot evidence and separately demonstrate Grafana dashboard and alert behavior.

**Q48. Why use SQLite now instead of PostgreSQL?**

SQLite makes the local prototype/checkpoint straightforward to run without external infrastructure. The requested production-style stack includes PostgreSQL/Qdrant; the current account/records/checkpoint implementation is not that final stack. Qdrant vectors persist per workspace locally; the team reports that the Compose/shared-service stack works on a clean machine.

**Q49. Who did what?**

The team's role plan assigns Ashutosh product/evaluation; Damini knowledge/memory/tools; Kisalaya agents/orchestration; Aniket control/security/deployment. In the current repo, Git history shows Aniket-authored integration commits; Ashutosh supplied the original scaffold separately. The current repo history does not prove Damini or Kisalaya authored particular files. Confirm individual contributions with each member's commits or artifacts instead of equating planned ownership with authorship.

**Q50. What is the biggest honest limitation?**

The central end-to-end workflow is not a validated multi-agent LLM system: deterministic specialist/template behavior works, but Qwen3 is not installed here and the course-required held-out experiments, judge calibration and full security evaluation are unfinished.

**Q51. Is this ready for real customer data?**

No. It is a local prototype with open registration, no email verification or roles, local JSON records, incomplete semantic claim checks, and no full security/deployment review. Use synthetic data for the demo.

## 14. The eight course viva questions: short answer anchors

1. **Trace one request:** Login/workspace → guard → research MCP → BM25+vector/RRF evidence → plan/specialist nodes → template draft → checks → action preparation → exact-hash interrupt → human decision → mock-only resume.
2. **Who decides?** Code handles retrieval, phrase rules, score, permissions/hash. The optional model proposes wording. A human decides approval and lesson inclusion.
3. **Single-agent baseline?** A deterministic single-node route exists to show graph routing, but it is not a fair same-model/tool/budget comparison. E1 remains pending.
4. **Which experiment changed design?** The retrieval development benchmark improved Recall@5 from 0.7241 to 0.9310 on 30 synthetic-profile queries. E4 also supports keeping grounding validation despite more rejected drafts: disabling it raised judged success but admitted more code-detected unsupported claims. Both findings are narrow and should be presented with their limits.
5. **Missing evidence/tool failure/injection?** Show a missing-knowledge 409 or workflow stop; show a structured MCP error; submit a red-team injection and show the regex block. Explain that indirect attacks can still pass.
6. **What does memory retain/delete?** Workspace profile, records, action/checkpoint state, redacted feedback; approved lessons only guide prompts. Delete workspace files/records according to policy; backup/persistence deletion needs careful handling.
7. **What did the improvement loop learn?** It does not have an automated Reflexion loop yet. Human-approved lessons are manually added and filtered; no unseen-set benefit is established.
8. **What before pilot?** Verified auth/roles, secure MCP identity and deployment, privacy policy, stronger claim verification, complete held-out/security/model evaluation, monitoring/backup/deletion, and review of data licenses.

## 15. What to say when you do not know

Use this answer pattern:

1. State the observed implementation or result.
2. State the limitation.
3. Say how you would test or improve it.

Example:

> “The retrieval demo combines BM25 and MiniLM vectors with RRF and cross-encoder reranking, reaching Recall@5 of 0.9310 versus 0.7241 on 30 synthetic-profile queries. That set is narrow development evidence, not proof of broad generalization. We need an independent larger benchmark.”

Do not:

- claim a real Qwen3 response when the output came from templates;
- call deterministic helper functions autonomous LLM agents;
- say all 60 cases were held out;
- call the 13/30 result a passed security test;
- claim Docker/Grafana works without running it;
- claim a teammate authored code based only on the assigned role;
- imply the mock approval sends an actual campaign.

## 16. One-minute closing

> “The current prototype demonstrates a grounded campaign workflow with typed tool boundaries, per-account local workspaces, retrieval, and an exact-payload human approval checkpoint. We measured a retrieval change on a small synthetic set and measured that the input regex guardrail is not sufficient. We are not claiming full capstone completion: the real-model route, fair agent comparisons, protected held-out evaluation, judge calibration, full security experiment, and clean deployment remain. The next step is to finish those evaluations and report both benefits and failures honestly.”

---

## Before the viva

- Run the current test suite and the retriscripts/eval/security report scripts.
- Rehearse a full start-to-resume workflow from the browser, then capture the recording.
- Preserve the team-confirmed clean-machine Docker/Compose run evidence with the final submission.
- Agree the contribution table with every member and append verifiable evidence.
- Rotate the exposed key from the original scaffold; do not put it in slides or demo logs.
- Use only synthetic company and lead data.
