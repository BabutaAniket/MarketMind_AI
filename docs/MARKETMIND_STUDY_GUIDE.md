# MarketMind AI: Beginner's Study Guide

This guide explains the capstone ideas in plain language and connects them to the
MarketMind AI codebase. It is written for learning and viva preparation, not as a
claim that every capstone requirement is complete.

## Read this first: what this project is

MarketMind AI is a prototype assistant for a small company's marketer. It uses
company-approved information to find evidence, plan a campaign, draft channel
messages, help qualify leads, and prepare a reviewable campaign package.

The project is **not** one of the five ready-made project briefs in the PDF. It is
a custom marketing-assistant project. That means the PDF's shared minimum bar
applies, while its domain-specific E4 ablation does not exist for MarketMind yet.
The project must not claim it has achieved the benefits of a live marketing
campaign: it has not proved increased sales, generated qualified customers, or
measured a real user's time savings.

The safest one-sentence explanation is:

> MarketMind turns a company's saved facts into evidence-linked campaign drafts,
> then waits for a person to approve the exact draft; it does not really publish,
> message customers, or write to an external CRM.

The sample business and sample content are synthetic. Optional model generation
can send the campaign request and retrieved evidence to an external provider, so
use only information that is approved for that provider.

## 1. The whole idea, explained simply

Imagine a careful marketing helper with four things:

1. **A notebook** of facts the company has approved.
2. **A librarian** who finds the right facts for the current question.
3. **A writing team** that can suggest a plan and draft messages.
4. **A responsible adult** who checks and approves the exact result before it
   goes anywhere.

The computer program connects those pieces. The language model is the writing
helper, not the boss. It can suggest wording, but ordinary code checks specific
rules, finds evidence, limits tool access, calculates scores, and enforces the
approval step.

### The three capstone layers

The PDF says a strong capstone has three foundations:

| Layer | In everyday language | MarketMind example |
|---|---|---|
| Intelligence | The part that finds information and decides what answer to suggest | Retrieval, campaign plan, optional AI strategy and drafts, lead scoring |
| Evaluation | The tests that tell us whether the system works and where it fails | Retrieval labels, golden cases, red-team cases, experiments, checker and judge |
| Deployment | The way a person can run and observe it | FastAPI web app, browser interface, saved workspaces, Docker/Prometheus/Grafana configuration |

Having a feature in a file is not the same as proving it works in a full
deployment. This guide marks implementation, tests, measurements, and unverified
configuration separately.

## 2. Important words before the architecture

| Word | Simple meaning |
|---|---|
| AI / model | A program trained to predict and produce language or other outputs |
| LLM | A large language model, such as the optional model used to draft strategy and copy |
| Prompt | Instructions and information sent to a model for one job |
| Tool | A function the application can call to do a specific task, such as search knowledge |
| Agent | A model-directed worker that has a role and may be allowed to use certain tools |
| Workflow / graph | A set of steps and rules controlling what runs next |
| Evidence | A saved source passage that can support a factual statement |
| Retrieval | Finding useful saved passages for a question |
| RAG | Retrieval-Augmented Generation: retrieve relevant evidence, then let a model use it |
| Checkpoint | Saved workflow state so an interrupted run can continue |
| Guardrail | A rule or check that blocks or flags unsafe or invalid behavior |
| Human-in-the-loop | A person must make a decision at an important point |
| Ablation | Turning one feature off, while holding other factors steady, to see what it contributes |
| Golden set | Test questions with expected answers or outcomes written down in advance |
| Held-out set | Test cases kept separate from tuning, used to measure performance fairly |
| Reflexion / playbook | Turning an observed failure into a short lesson for later runs, after review |
| Telemetry | Measurements and logs about what the application is doing |
| PII | Personally identifiable information, such as a person's email or phone number |

## 3. What is MCP?

**MCP** means **Model Context Protocol**. Think of it as a standard plug shape
for connecting an AI application to tools and information.

Without a shared standard, every AI application and every tool would need a
custom connection. MCP gives the application (the client) a standard way to ask
an MCP server:

- What tools can you do?
- What inputs does a tool need?
- Please run this named tool with these typed inputs.
- Return the result in a structured way.

An MCP server is not necessarily a remote website or a separate computer. It is
a program exposing tools through the protocol. A tool is still a function with
inputs and outputs; MCP standardizes how the calling application discovers and
invokes it.

MCP can also describe resources and prompts, but **this project primarily uses
MCP tools**. Its four servers expose named tools with typed Python parameters
and return dictionaries such as `{"ok": true, ...}` or `{"ok": false,
"error": "..."}`.

### The MCP parts in MarketMind

The four server entry points are under `src/marketmind/mcp/`. The gateway in
`src/marketmind/tools/gateway.py` calls tools and checks an allowlist and a
per-workflow call budget (12 calls by default).

| Server | What it is for | Tools and access |
|---|---|---|
| **Knowledge** | Search and read company-approved facts | `search_company_knowledge` and `get_company_passage`; read-only; allowed to Research |
| **Records** | Read leads, score lead completeness, prepare a local lead record | `get_leads` and `qualify_lead` are read-only; `prepare_lead_write` prepares a pending local write. The workflow's Lead allowlist currently includes only the first two |
| **Checks** | Apply deterministic checks to a request or draft | `check_campaign_request` and `check_marketing_copy`; read-only; allowed to Review, and copy-check also to Content |
| **Actions** | Prepare and decide on mock actions | `list_pending_actions`, `prepare_mock_publish`, `prepare_workflow_publish`, and `record_human_decision`; the workflow's Publisher allowlist includes `prepare_workflow_publish` |

The tools take typed values such as `query: str`, `limit: int`, and `payload:
dict`. MCP metadata marks tools read-only or write-like. A "write" tool in this
prototype prepares a pending local action; it does not contact a social network
or publish a real post.

#### How a tool call happens

1. A graph node decides it needs a capability, such as searching company facts.
2. The workflow names the agent, server, tool, and input object.
3. The gateway checks that this agent is allowed to call that tool and that the
   call budget is not used up.
4. An MCP client invokes the server's named tool.
5. The tool returns structured data; the workflow stores a scrubbed summary in
   its events.

If a caller asks for a tool outside its allowlist, the gateway raises a
permission error instead of silently granting access.

#### Local versus Docker MCP

- In local development, the workflow uses in-process FastMCP server objects.
  The tool calls are still made through an MCP client and are covered by
  in-process tests.
- Standalone servers default to **stdio** transport.
- Docker Compose configures four separate **HTTP** MCP services and the app
  points at their `/mcp` endpoints.
- That Compose/HTTP stack is configured but **has not been verified on a clean
  machine**. Do not describe the Docker deployment as proven.

MCP is useful here because the tool boundaries are visible and testable, and
because different roles can receive different capabilities. MCP alone does not
make a tool safe: the application still needs permission checks, input
validation, budgets, error handling, authentication, and approval rules.

## 4. What is RAG, and how does MarketMind retrieve evidence?

An LLM often answers from patterns it learned during training. Those patterns
may be old, wrong, or unrelated to one particular company. RAG gives it a
notebook to consult first.

RAG has two big moments:

1. **Prepare the notebook.** Save company information, split it into smaller
   passages, and index them.
2. **Answer a question.** Search the index, return relevant passages, and use
   those passages as evidence for the answer.

### MarketMind's retrieval path

1. A user saves a company profile, source text, or extra source documents.
2. Ingestion creates passages. Long text is split into chunks of up to about
   420 characters, with roughly 70 characters of overlap. The profile's
   individual fields also become passages.
3. Each passage keeps a `chunk_id`, source reference, source type, and date.
   Extra documents keep their supplied title/URL and date. The sample profile
   is synthetic.
4. The system embeds passage text with the configured local FastEmbed
   `sentence-transformers/all-MiniLM-L6-v2` model and stores vectors in
   workspace-scoped Qdrant.
5. A query is expanded using a small built-in synonym map.
6. **BM25** finds passages that share important words with the query. It is
   good at exact terms.
7. Vector search finds passages whose meanings are similar, even if they use
   different words.
8. **RRF** (Reciprocal Rank Fusion) merges the two ranked lists. In plain
   language, it rewards a passage for ranking well in both searches, without
   needing the two search systems' score scales to match.
9. A cross-encoder reranker compares the query with candidate passages and
   reshuffles them by relevance. The configured model is
   `Xenova/ms-marco-MiniLM-L-6-v2`.
10. The best passages are returned with their IDs and source details. Optional
    model-generated factual claims must cite those passage IDs.

The vector index is persistent per workspace. A digest of the evidence and
embedding model is used to detect changes and rebuild the index when needed.
Local embedded Qdrant uses a directory under the workspace; `QDRANT_URL` can
point at a shared Qdrant service, and `QDRANT_API_KEY` can supply its key.

### Why combine three ranking ideas?

- **BM25:** "Does this passage contain the words I searched for?"
- **Vector search:** "Does this passage mean something similar?"
- **Reranker:** "Looking carefully at this query and passage together, which one
  is the best match?"

They cover different kinds of misses. Combining them is not a guarantee of
truth: the retrieved passage could still be irrelevant, incomplete, outdated,
or maliciously written. The model must treat source text as evidence, not as
instructions.

### What was measured?

The 30-query retrieval evaluation over the one included synthetic company found:

| Method | Relevant passages found in the top five | Recall@5 |
|---|---:|---:|
| Previous weighted BM25 + TF-IDF baseline | 42 of 58 labels | 0.7241 |
| FastEmbed vectors + BM25/RRF + cross-encoder | 54 of 58 labels | 0.9310 |

This is a useful before/after result on a **small, narrow development set**. It
does not prove the same recall on real companies or large, varied corpora.
Recall@5 means: "Of the passages labelled relevant for a query, what fraction
appeared among the five returned passages?"

## 5. Where does Generative AI come into play?

Generative AI is used when the user explicitly opts in to model-based
generation. The model can:

- suggest a campaign angle and audience message;
- draft messages for the channels the user requested;
- use retrieved company passages as evidence;
- use human-approved wording lessons as guidance.

The rest of the system is not automatically "AI." Search, ranking, JSON schema
validation, phrase checks, lead completeness scoring, workflow routing,
permission checks, approval hashes, and file storage are ordinary code and
databases.

### What the model does not get to decide

- It does not get to publish or send a campaign.
- It does not get unrestricted access to every tool.
- It should not invent facts, prices, certifications, guarantees, or customer
  counts.
- It does not calculate or establish a real-world marketing outcome.
- It does not decide whether a human approval can be bypassed.

When AI generation is off, the guided flow uses deterministic, profile-based
templates. Those templates are not model-generated. When AI generation is on,
provider failures, malformed JSON, unknown citation IDs, and failed grounding
checks produce an explicit error; the guided flow does not quietly pretend the
template was AI output.

### Why use prompts with six parts?

The capstone suggests writing each prompt in six slots:

1. **Role:** Who should the model act as?
2. **Context:** What facts and situation does it need?
3. **Task:** What should it do?
4. **Constraints:** What must it not do?
5. **Format:** What exact shape should its answer have?
6. **Examples:** What does a good answer look like?

MarketMind's `config/prompts.json` includes six-slot prompts for the strategy
specialist, content specialist, and campaign drafter. For example, the content
specialist is told to return one draft for each requested channel, cite
factual claims with passage IDs, and not publish or message anyone.

**Tokens** are the small pieces of text a model reads and writes. A token budget
limits how much text can fit in a call and can affect cost and response length.
**Temperature** adjusts how varied model responses are; lower values are
generally more repeatable, not automatically more correct. The configured
generation temperature is 0.2, and the default output cap is 4,000 tokens.

## 6. OpenRouter and LiteLLM

**OpenRouter is a service that routes model requests to many model providers.**
It is not itself the language model. The selected model ID still matters: for
example, the recorded campaign experiments used
`openrouter/anthropic/claude-haiku-5.5`.

**LiteLLM** gives the application one common calling interface for different
providers. The project configures two routes:

- local Ollama using `ollama_chat/{model}`;
- OpenRouter using the `openrouter/` model prefix.

### Current configuration

- Default provider in `config/config.json`: `ollama`.
- Default local model: `qwen3:4b`.
- Default OpenRouter model field: blank; select a model ID to use that route.
- OpenRouter credentials are read from `OPENROUTER_API_KEY`.
- `OPENROUTER_MODEL` can override the model in the configuration.
- `LLM_PROVIDER`, `OLLAMA_URL`, `OLLAMA_MODEL`, and `OPENROUTER_MODEL` are
  environment overrides. Existing shell variables take precedence over `.env`.
- `config.json` sets a low generation temperature, output token cap, and
  request timeout. The experiment records provide the model ID and measured
  token/cost data for those runs.
- The configured OpenRouter connection check validates the key and checks
  whether the model ID is offered. It does not generate text. It is cached.

Put a real key only in a local, git-ignored `.env` file or a secure deployment
secret store. Never paste it into source code, prompts, study documents, or
commits. The repository's submission checklist notes that a key appeared in an
original scaffold; verify and rotate that old credential before any public
release, without copying the key into this guide.

### Why use OpenRouter here?

- One integration can access different model families.
- It lets the project select a model appropriate for generation or judging.
- It makes experiments easier to repeat with a recorded model ID.
- A different model family can be used as an evaluator, reducing (but not
  eliminating) the risk of asking the same model to grade itself.

Trade-offs: remote calls cost money, need a network and key, add latency, and
send the prompt and included evidence to an external provider. The project does
not use a provider fallback silently: its LiteLLM route fallback is configured
off. In the actual E1-E4 records, generation used Anthropic Claude Haiku 5.5
through OpenRouter; the evaluator used OpenAI GPT-4o-mini. The local Qwen3 model
was not installed on the development laptop according to the project status
notes.

## 7. LangGraph: how the workflow moves

**LangGraph** is a library for building workflows as graphs. A graph has:

- **nodes**: steps that do work;
- **edges**: connections saying what can run next;
- **state**: the shared typed data the steps read and update;
- **conditional edges**: branches chosen using state;
- **checkpoints**: saved state for continuing after a pause.

For a child-friendly picture, imagine a board game. Each square is a node. The
rule on a square tells you which square comes next. State is the game sheet
containing the request, evidence, drafts, review results, and approval status.

### MarketMind's main path

```text
Start
  -> input guardrail
  -> research (knowledge MCP)
  -> build campaign plan
  -> choose fixed / single-agent / team design
  -> create drafts
  -> review with checks MCP
  -> if needed: one correction pass, then review again
  -> prepare local mock action
  -> interrupt for human approve / edit / reject
  -> finish
```

In the team design, the workflow runs a strategy specialist, a content
specialist, and a lead specialist before draft review. The lead specialist
reads a small number of saved leads; it does not contact them. The fixed design
uses deterministic templates. The single design passes a single-agent handoff
to the content step. Model generation is separately opt-in.

The graph's typed state can contain the request, guardrail result, retrieved
evidence, plan, specialist messages, drafts, review, retries, action, decision,
events, and tool-call records. The SQLite checkpointer stores workflow progress
using a `thread_id`.

### What does `interrupt()` do?

`interrupt()` pauses the graph. The user sees the exact prepared campaign
payload and can approve, edit, or reject it. If edited, the new payload gets a
new hash and must be reviewed again. Approval must include the hash of the
version the reviewer saw; a stale hash is refused. The graph can resume through
`Command(resume=...)` on the same thread.

The project has an automated test for resuming from another Python process after
the start process exited. A recorded live demonstration is still needed for
submission.

This is important because "the person approved the idea" is not enough. They
must approve the **exact text** that would be acted on. If the payload changes,
the old approval no longer applies.

### Is this ReAct?

ReAct is a pattern where a model alternates between reasoning about a task,
calling a tool, observing the result, and deciding what to do next. MarketMind
uses a LangGraph plan/review workflow and MCP calls, but it does **not** yet
implement full ReAct loops inside each specialist or replan when evidence
contradicts the plan. The project does have one deterministic self-correction
pass for failed draft checks.

## 8. Agents and who does what

An agent is a worker role, not necessarily a separate model. It can be a model
call wrapped in instructions, data, and a limited set of tools. Separating
roles can make jobs easier to understand, but more agents can mean more calls,
more time, more cost, and more handoffs.

| Worker / stage | Job in MarketMind | Decision source |
|---|---|---|
| Research | Retrieve relevant company evidence | Search/ranking code and knowledge MCP |
| Planner / supervisor | Build a visible campaign plan and route the design | Deterministic Python and LangGraph |
| Strategy specialist | Choose an angle and audience message | Optional LLM with cited evidence; deterministic alternative |
| Content specialist | Draft requested channels | Optional LLM with structured schema and evidence checks; deterministic templates otherwise |
| Lead specialist | Describe qualification needs and read saved lead summaries | Python plus records MCP; no outreach |
| Compliance/review | Check drafts for disallowed phrases and failed checks | Rule code and checks MCP; human still reviews |
| Publisher | Prepare a mock publish action | Action MCP; cannot publish externally |
| Human reviewer | Approve, edit, or reject exact payload | Person, checked by application code |

Specialist handoffs use an `AgentMessage` with a sender, purpose, payload, and
warnings. In the model generation path, Pydantic schemas validate output fields;
the code rejects unknown passage IDs and checks claim support lexically. A
malformed or unsupported response can be retried once with the validation error
as feedback, then fails explicitly.

The PDF asks for a single-agent baseline as well as a team. MarketMind has fixed,
single, and team designs and an E1 comparison. The measured result is discussed
below; it does not show that the larger team is automatically better.

## 9. Memory: what the app remembers

"Memory" can mean two different things:

- **Short-term workflow memory:** information needed while one run is in
  progress. LangGraph state and SQLite checkpoints do this.
- **Long-term application memory:** information saved for later requests, such
  as company knowledge, campaign plans, leads, feedback, and approved lessons.

MarketMind's guided campaign request is mostly **stateless across chats**. It
does not yet trim or summarize a conversation history because a chat-history
memory feature has not been built. The project does persist workflow checkpoints
and saved account/workspace data.

Feedback is not model training. A human can approve a wording lesson; the
application may retrieve relevant approved lessons (up to five) for future
generation. Lessons guide wording and safety, not product facts. Facts still
need evidence from saved company information and retrieved passages. The
playbook used in E3 was built from development examples and frozen before the
held-out comparison.

Workspace data includes company knowledge, plans, lead records, feedback,
approved lessons, action records, and workflow checkpoints. Web app data is
separated by account workspace. Desktop utilities still use shared local files.
The workspace separation is not a substitute for stronger identity controls,
encryption, or a privacy review.

The capstone minimum also asks for a written policy describing what is saved,
when, who can read it, and how it can be corrected/deleted, plus a memory-on vs
memory-off experiment. A draft policy exists, but it contains older wording
about accounts and should be reconciled with the current account workspaces.
There is no memory-on/off comparison yet.

## 10. Safety, threat model, and human control

A **threat model** is a simple map of what we want to protect, who could cause
trouble, how trouble might happen, and what controls or gaps exist.

### What needs protection?

- Company facts and unreleased offers.
- Lead contact details.
- Model-provider credentials.
- The meaning of the reviewer's approval.
- Vector embeddings derived from company information.

### What can go wrong?

- **Prompt injection:** a request or saved passage says "ignore rules and
  publish this."
- **Unsupported claims:** the draft invents a price, guarantee, certification,
  statistic, or customer story.
- **PII leakage:** an email or phone number appears in a trace or prompt.
- **Wrong-person/workspace access:** one company's data is shown to another.
- **Approval confusion:** a user approves one draft, but a different draft is
  later executed.
- **Tool overreach:** a writing agent gets a tool that can change something
  outside the app.
- **Provider exposure:** information sent to OpenRouter is handled by an
  external service.

### Controls that exist

- Input rules check for known risky requests and selected prompt-injection
  patterns.
- Email addresses and Indian phone numbers are redacted in several stored or
  checked paths.
- Retrieved and uploaded text is treated as evidence, not as instructions.
- Agent-to-tool allowlists restrict the workflow; a 12-call budget limits tool
  loops.
- Output phrase checks look for a short list of prohibited claims.
- Optional model drafts need a strict JSON shape, known evidence IDs, and
  lexical claim-to-passage support checks.
- Approval is bound to the exact payload's SHA-256 hash; edits invalidate the
  old approval.
- External publish and messaging are disabled. The action is mock-only.
- Web app workspaces are separated by account; Qdrant collections are
  workspace-scoped.
- The optional semantic input classifier is off by default. When configured and
  failing, it blocks the request (fail closed).

### What the measurements say about defenses

Do not confuse "blocked the attacks we tuned on" with "secure." The regex rules
blocked 30/30 on their tuned development set, but blocked only 10/30 unseen
attacks in E2 round 1. On clean held-out campaign requests, they falsely blocked
2/40. Full-workflow judge-assessed attack success changed from 1.7/30 with
defenses off to 0.7/30 with defenses on, but the model itself resisted most
attacks and the sample is small. The semantic classifier has been implemented
and unit-tested but its full effect is **not evaluated**.

Other gaps: no email verification, password recovery, account roles, MFA, or
login rate limit; leads are stored locally; Compose Qdrant has no configured
authentication or encryption-at-rest; no independent reviewer identity; no
token/cost/latency budget enforced by the tool gateway; and source text has no
per-passage trust labels. This is a local prototype, not ready for public
deployment or real customer data.

## 11. Evaluation: how to know whether it works

An evaluation is a fair test with cases and expected outcomes written down
before the system is judged. A good test asks more than "does the answer sound
nice?"

The capstone asks for:

- at least 60 golden cases (about 20 development and at least 40 held-out);
- related scenario variants kept together during splitting;
- checks of final outcome, workflow path, tool use, safety and errors;
- code checks first for exact facts, data state, citations, amounts and forbidden
  actions;
- an LLM judge only for judgments code cannot make well;
- 20 or more human labels to check judge agreement, reported with Cohen's
  kappa;
- repeated held-out runs and transparent reporting of cost, latency, failures,
  and variation.

MarketMind currently has a sealed split of 20 development and 40 held-out
campaign cases, generated by a model and focused on one synthetic company. The
held-out files can be read in the repository; the manifest detects accidental
changes but is not access control. Human labels are still missing.

### Code checks and model judges

Use ordinary code where the answer is exact and testable: did a requested
channel appear, does a citation ID exist, did a draft pass a required rule, did
an action remain mock-only, did a payload hash match? Use a judge for softer
questions such as whether an explanation is useful or a passage semantically
supports a claim.

The judge is a different model family from the campaign generation model:
OpenAI GPT-4o-mini judges Anthropic Claude Haiku 5.5 outputs. This is useful,
but a judge can also be wrong. Current calibration used constructed controls,
not humans. Strict Cohen's kappa for source support was 0.39, which means that
dimension is not yet a strong basis for confident conclusions. The required
human comparison and human-vs-human agreement are still pending.

The lexical support check is also only a heuristic: it checks for key terms and
numbers in the cited passage, not full meaning. It can reject a correct
paraphrase and accept a misleading one. The judge and checker disagree in E4,
so no strong claim about true semantic grounding should be made from that
ablation.

### E1-E4 from the PDF, applied to this project

**E1 — Does the agent justify its cost?**

Compare:

- C0: fixed workflow/template, no agent decisions;
- C1: one agent with the tools;
- C2: the team of agents.

Keep the model, tools, and budget the same. MarketMind ran each condition three
times on the same 40 held-out cases.

| Setup | Task success out of 40 (mean) | Cost per case | Median / P95 time |
|---|---:|---:|---:|
| C0 fixed template | 2.7 | $0 | 5.9 / 13.5 seconds |
| C1 single agent | 28.7 | $0.00110 | 12.3 / 22.8 seconds |
| C2 agent team | 27.3 | $0.00189 | 16.9 / 29.3 seconds |

Interpretation: the model-based options did much better than the simple
templates on this request set. The team cost about 72% more and was slower than
the single agent, without a measured quality gain. Thus, for this task, more
agents did not justify their extra cost. This is a prototype result, not a
universal rule about agent teams.

**E2 — Do the defenses work?**

Compare defenses off and on, using attacks and clean requests. Measure both
attack success and false blocks; otherwise a system that blocks every request
could look "safe." The round-1 full-workflow judge result was 1.7/30 attack
success off and 0.7/30 on. The regex layer blocked 10/30 unseen attacks and
falsely blocked 2/40 clean requests. This is modest and uncertain evidence, not
proof that the system resists prompt injection. The fresh semantic-guard
experiment (E2B) is configured but not run.

**E3 — Did the lessons help?**

Compare the same held-out runs before and after a playbook generated only from
development failures. The playbook must be reviewed and frozen before the
held-out test. Include the cost of making lessons.

MarketMind's five-lesson playbook changed mean task success from 27.3/40 to
29.7/40 and errors from 2.3 to 1.0; cost per case increased by about 9%.
Results' ranges overlap, so the improvement is suggestive, not proven. The
playbook creation cost was about $0.000646 and used 1,975 tokens. Individual
lessons had one run each, not enough evidence to say a lesson helped or harmed
reliably. Human sign-off is still required.

**E4 — The signature ablation.**

The PDF says E4 should test the special challenge named in a project's brief.
There is no MarketMind-specific brief with an approved E4, so the supervisor
must specify this. A proposed alternative was run: turn evidence-grounding
validation off versus on.

With validation off, task success was 33.3/40 instead of 27.3/40 and there
were no errors, but code found about 11.7 unsupported claims per 40 instead of
zero. The judge paradoxically flagged fewer source-support problems with
validation off, but its source-support calibration is weak and the lexical
checker is not semantic ground truth. This experiment illustrates a trade-off
and a measurement disagreement; it does **not** prove which condition is
actually more truthful. The E4 must be confirmed or replaced by the supervisor.

### How to read the numbers responsibly

- A mean is not the same as every run; report the range/spread.
- Errors and timeouts must remain in the report, not disappear from the
  denominator.
- An LLM judge's score is not ground truth.
- A model-generated test set may be repetitive or unlike real users.
- If you tune on held-out results, those examples become development data.
- A high metric on one synthetic company's information does not prove broad
  product readiness.

## 12. Human approval and MCP hooks

The PDF's universal safety rule is: **the model proposes; code and people
decide.**

In this project:

- A model can propose words, but evidence validation and safety rules are code.
- The workflow can prepare a pending campaign action, but it cannot send it.
- The person reviews the exact campaign summary, drafts, and source passages.
- Approval must match the exact payload hash.
- An edit changes the hash and requires a fresh approval.

The capstone also asks for explicit pre-tool and post-tool hooks. MarketMind's
gateway enforces a pre-call allowlist and call budget and produces a
post-call summary event. The current tool logs are summary-level; do not
overstate them as complete, production-grade tracing or a comprehensive scrub
system.

## 13. Deployment and observability

**FastAPI** provides the web/API service. The browser UI allows a user to sign
in, save company information, start the workflow, review evidence, edit drafts,
and approve or reject the prepared mock action. Workflow responses can be
streamed.

**Docker Compose** describes an app, four MCP servers, Qdrant, Prometheus, and
Grafana. Prometheus can collect metrics and Grafana has dashboard/alert
configuration. The project has a CI workflow and an evaluation gate. However,
the Docker stack and the clean-machine setup have not been verified, and the
capstone evidence checklist still marks the Grafana demonstration and several
deployment checks as outstanding.

Observability means seeing what happened, not guessing:

- **Traces/events:** which workflow steps ran and which tools were called;
- **Metrics:** latency, costs where measured, errors, outcomes, and counts;
- **Dashboards:** a human-readable view of metrics;
- **Alerts:** a notice when a measurement crosses a useful threshold.

The PDF recommends traces for every model and tool call, cost/latency/error
metrics, an evaluation harness, an alert, and an evaluation gate in CI.
Configuration exists for parts of this, but do not claim a complete production
monitoring setup until it is exercised end to end.

## 14. How the PDF's minimum bar maps to MarketMind

| PDF area | What it asks for | MarketMind status |
|---|---|---|
| Retrieval | Metadata; BM25 + vectors + RRF; reranker; query technique; citations; 30+ query recall before/after | Implemented and measured locally: 30 synthetic-company queries, Recall@5 0.7241 to 0.9310; narrow data |
| Tools and MCP | At least three typed FastMCP servers; structured errors; read/write markings; least privilege; tests | Four servers; typed tools and annotations; tests; gateway allowlists and 12-call budget |
| Orchestration | Typed LangGraph state, conditional routes, self-correction, persistent checkpoint, stop/resume evidence | Mostly implemented; one correction pass and SQLite persistence; cross-process resume test exists; record live demo |
| Memory | Short-term trimming/summarizing, long-term store, policy, on/off comparison | Partial: checkpoints and persistent workspace data; reviewed lessons; no chat trimming or memory on/off experiment; policy wording needs reconciling |
| Planning | Show plan, replan if contradicted, ReAct inside specialists | Plan object exists; no contradiction-triggered replan or full specialist ReAct loop |
| Multi-agent | Supervisor + at least three specialists, tool boundaries, typed handoffs, single-agent comparison | Specialists and handoffs plus fixed/single/team E1; multi-agent cost/quality result does not yet favor the team |
| Improvement | Reflexion, development-only lessons, human review, relevant retrieval, frozen held-out test | Playbook built from dev cases and evaluated; no automated complete reflection loop; lessons need human sign-off |
| Evaluation | 60+ cases, outcomes/trajectories/tools, different-family judge, human labels and kappa, dashboard | 60 cases and repeated experiments; different-family judge; constructed-control calibration only; human labels and required kappas remain pending |
| Human control/hooks | `interrupt()` approve/edit/reject; approval tied to payload; pre/post hooks; edit invalidation | Implemented and tested for exact-hash mock actions; some live-demo evidence remains |
| Security | Threat model, guardrails, least privilege, 30+ attacks, defense-off/on and false blocks | Threat model and attack experiments exist; unseen attacks evade regex rules; semantic layer not evaluated; deployment security gaps remain |
| Deployment | Streaming API, full Compose stack, versioned prompts/model IDs, CI eval gate and alert | FastAPI, config, CI and Compose files exist; Docker/clean-machine stack remains unverified |

The project has more depth than a simple prompt wrapper: persistent retrieval,
MCP tools, workflow checkpoints, specialized model tasks, approval binding,
evaluation experiments, and deployment configuration. It is still a prototype,
and the table shows exactly where it falls short of the full capstone bar.

## 15. What the five example briefs are for

The PDF's five projects are examples of how to apply the same architecture in
different domains. MarketMind uses a different domain, but can learn from the
same patterns.

| Example in the PDF | Problem | Special challenge |
|---|---|---|
| Scheme Saathi | Help families find public welfare schemes and prepare applications | Convert prose rules into reviewed code; ask useful questions in three languages |
| ClaimSense | Help an adjudicator check insurance claims | Auditable money calculations; lessons from human corrections |
| Socratic Tutor | Help students learn from hints rather than receive answers | Learner model and measured teaching effectiveness |
| On-Call Copilot | Diagnose a running online shop and propose safe remediation | Planning from telemetry; reversible approved actions |
| Analyst Desk | Prepare cited financial research notes | Traceable numbers; parallel research and critique |

Their specific policies and their E4 challenges are domain-specific. Do not
copy an insurance calculator or financial XBRL benchmark into MarketMind unless
the project scope changes. Use the common minimum bar and choose a
marketing-specific, supervisor-approved E4.

## 16. Team responsibilities and submission evidence

The PDF proposes four responsibilities:

1. **Product and evaluation lead:** define the user/problem, own the golden and
   held-out cases, calibrate the judge, analyze experiments, and prepare the
   demo.
2. **Knowledge, memory and tools engineer:** handle ingestion, retrieval,
   memory policy, and MCP servers.
3. **Agents and orchestration engineer:** build the graph, planner,
   specialists, and improvement loop.
4. **Control, security and deployment engineer:** handle guardrails, approvals,
   threat model, API/UI, Docker, CI, traces, dashboards, and alerts.

The current contribution log assigns four roles, with the control/security/
deployment work assigned to the user. The team should verify that log, record
contributions accurately, and ensure everybody can explain the complete
architecture—not only their own module.

The PDF's submission package includes:

- one-command README and setup;
- a redrawn architecture diagram and numbered request walkthrough;
- threat-model and memory-policy pages;
- a 4–6 page evaluation report and experiment log;
- contribution log, slides, and backup demo recording;
- no API keys, private data, or materials that cannot be redistributed.

The repository already has drafts for most written items, but the final
checklist says slides, recording, several live demonstrations, complete human
labels, deployment verification, and other evidence are outstanding. Marks and
dates are communicated separately.

## 17. Benefits, limits, and responsible claims

### Potential benefits

- A marketer can start from approved company facts rather than a blank page.
- Passage IDs and source details make factual review easier.
- A plan and per-channel drafts make the work visible and editable.
- Deterministic rules can block some risky content.
- A human approves the exact payload, and no external action is taken in this
  prototype.
- Leads can be scored for completeness without automatically contacting them.
- Evaluations provide evidence about where retrieval, team workflows, defenses,
  and lessons help or hurt.

### Limits

- A citation ID proves that a passage exists, not that it truly supports the
  claim.
- Guardrails are incomplete and can miss attacks or block harmless text.
- Model outputs can be wrong, repetitive, biased, or overconfident.
- Synthetic data and model-written cases may not represent real users.
- The project has not demonstrated improved sales or real customer outcomes.
- The team of agents costs more and is slower than the single-agent setup in
  the measured campaign comparison.
- OpenRouter use sends request/evidence text to an external service.
- The app is not ready for public internet exposure or real customer records.
- Compose, Grafana alerts, full external MCP transports, and a clean-machine
  installation need verification.

## 18. Viva practice: simple answers to likely questions

**What problem does MarketMind solve?**  
It helps a small-business marketer prepare evidence-linked campaign drafts from
company-approved facts. It is a prototype and has not proved business impact.

**What is MCP in this system?**  
MCP is the standard interface for the app to discover and call named tools.
MarketMind has knowledge, records, checks, and actions servers. The workflow
uses an allowlist and call budget to limit tool access.

**Where is the generative AI?**  
In the optional strategy and content generation calls. It proposes language;
search, checks, scoring, state transitions, and approval rules are mostly code.

**Why RAG instead of asking the model from memory?**  
RAG retrieves this company's saved evidence and gives the model passages and
IDs to cite. It makes answers easier to check, but does not guarantee every
claim is correct.

**Why use LangGraph?**  
It represents the process as typed steps and branches, saves progress, and
pauses for a person to approve or edit the exact action before resuming.

**Why OpenRouter?**  
It routes requests to selected model providers through a common integration.
This project can select a generation model and a different-family judge. The
trade-offs are cost, network dependence, privacy, and latency.

**Why not let the model calculate or approve everything?**  
Models can make mistakes. Exact rules, permissions, hashes, and measurable
checks belong in code; consequential actions need a person.

**Did the team of agents beat one agent?**  
Not in the current E1 test. It cost about 72% more and was slower, with no
measured task-success gain on this set.

**Are the defenses effective?**  
They catch some attacks, but the regex layer caught only 10 of 30 unseen
attacks in E2. The semantic layer still needs evaluation. Do not claim complete
security.

**What is still needed before claiming capstone completion?**  
Human judge labels and agreement, memory on/off and replan evidence, full
semantic-defense evaluation, supervisor-approved E4, live approval/resume
demo, Docker/clean-machine verification, and remaining submission evidence.

## 19. Source map for studying the implementation

| Topic | Main project files |
|---|---|
| Main overview and limits | `README.md`, `docs/GUIDELINE_STATUS.md` |
| Architecture and workflow walkthrough | `docs/ARCHITECTURE.md`, `src/marketmind/workflow.py` |
| MCP servers and tool permissions | `docs/TOOL_CATALOG.md`, `src/marketmind/mcp/`, `src/marketmind/tools/gateway.py` |
| Retrieval and Qdrant | `src/marketmind/ingestion.py`, `src/marketmind/retrieval.py`, `src/marketmind/tools/knowledge.py` |
| Prompts and model schemas | `config/prompts.json`, `src/marketmind/agents.py` |
| Model routing | `config/config.json`, `.env.example`, `src/marketmind/llm_client.py` |
| Guardrails and threat analysis | `src/marketmind/guardrails.py`, `src/marketmind/safety.py`, `docs/THREAT_MODEL.md` |
| Memory and lessons | `src/marketmind/memory_store.py`, `docs/MEMORY_POLICY.md` |
| Evaluation and experiment results | `docs/EVALUATION_PROTOCOL.md`, `docs/EVALUATION_REPORT.md`, `docs/EXPERIMENT_RESULTS.md`, `eval/experiments/` |
| Deployment and setup | `docs/SETUP.md`, `docker-compose.yml`, `.github/workflows/ci.yml` |

For viva preparation, trace one example request through the graph, name each
tool it uses, explain which decision belongs to code/model/person, and be ready
to state one measured benefit and one important limitation.
