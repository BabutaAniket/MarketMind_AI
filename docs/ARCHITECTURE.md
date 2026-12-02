# Architecture

## Diagram

```mermaid
flowchart TD
    U[Browser user] --> AUTH[Login and session cookie]
    AUTH --> API[FastAPI + workspace middleware]
    AUTH --> AC[(Accounts and sessions SQLite)]
    API --> UD[Per-user files and checkpoints]
    API --> G[LangGraph: typed state + SQLite checkpointer]
    G --> IG[Input guardrail]
    IG -->|blocked| STOP[Stop]
    IG --> R[Research specialist]
    R --> KM[Knowledge FastMCP]
    KM --> Q[Persistent FastEmbed vectors + workspace-scoped Qdrant]
    KM --> BM[BM25]
    Q --> RF[Reciprocal Rank Fusion]
    BM --> RF
    RF --> CE[FastEmbed cross-encoder]
    CE --> P
    P --> PC[Plan/evidence consistency check]
    PC -->|unsupported request conflicts with source restrictions| RP[Replan with source-grounded objective]
    PC -->|consistent| S
    RP --> S
    S -->|bounded ReAct: search| KM
    S -->|final strategy after observations| C[Content specialist: optional LLM]
    C --> L[Lead specialist]
    L --> D[Validated AI drafts or templates]
    D --> V[Review + Checks FastMCP]
    V -->|failed check, one retry| D
    V -->|passed| A[Prepare action via Actions FastMCP]
    A --> I[LangGraph interrupt: exact payload + SHA-256]
    H[Human reviewer] -->|approve / edit / reject| I
    I -->|approved exact hash| M[Mock action only]
    M --> LE[Local leads/actions JSON]
    U --> FB[Human feedback]
    FB --> MEM[Approved lesson JSONL]
    API --> MET[/metrics]
    MET --> PR[Prometheus]
    PR --> GR[Grafana + alert rule]
    API -. optional .-> LT[LiteLLM]
    LT -. local route .-> OL[Ollama + Qwen3]
    LT -. optional route .-> OR[OpenRouter]
```

## Walkthrough of the LangGraph workflow

1. The user saves a company profile, source text, and optionally multiple approved documents with source references and dates. Each new web campaign workflow requires an explicit save in the current browser session; a prior account profile is not active until the user deliberately loads/reviews and saves it again. The demo sample is fictional. Source text is screened for selected injection risks.
2. `POST /api/workflow/start` starts a graph run with a unique `thread_id`.
3. The graph checks the request, then calls the read-only knowledge FastMCP tool through the tool gateway.
4. Retrieval preserves passage IDs, source references and dates. It combines BM25 and FastEmbed vectors with RRF, then applies the configured FastEmbed cross-encoder to the top candidate passages. Qdrant persists vectors per workspace and embedding/evidence version. Local runs use embedded on-disk storage; Compose uses a Qdrant service backed by a named volume.
5. Before generation, the consistency node detects selected risky claim patterns and checks for positive support in retrieved source passages. If a certification, guarantee, quantified result, or price/discount request lacks support, the graph records one replan, replaces the risky objective/offer with a source-grounded alternative, and exposes both versions for reviewer inspection. This is a conservative pattern-based detector, not a general semantic contradiction solver.
6. With the opt-in model setting, the strategy specialist can choose the allowlisted read-only knowledge-search tool, observe the returned passages, and either search once more or return a final strategy; at most two tool searches are permitted. The strategy and content outputs are structured and every factual claim must cite a retrieved passage ID. Malformed output, missing channels, unknown citations, or provider errors stop the workflow. With model generation off, the workflow uses deterministic templates and does not run the LLM ReAct loop.
7. The review node calls the Checks FastMCP server. A forbidden phrase can trigger one deterministic correction attempt. The approval payload includes drafts, their claim citations, and source passages.
8. The publisher role prepares a mock action through the Actions FastMCP server. The graph pauses at `interrupt()` and checkpoints the state in SQLite.
9. The reviewer sees the exact payload and hash. An edit changes the hash and returns the workflow to the interrupt. A stale hash, replay, or rejected action cannot execute.
10. Resume uses `Command(resume=...)` and the same `thread_id`. An approved channel action is recorded in the local simulator feed with `status="simulated"` and `external_side_effect=false`; the UI filters the simulator to the current workflow action, while older receipts remain in account storage. No external system is contacted. Approved leads are written only to the local workspace.

The app also retains the simpler baseline routes: `/api/plan` and `/api/plan/stream`.

The workflow form can route to fixed-template, single-node, or team-node designs. Model generation is separately opt-in: the single route makes one model content call, while the team route uses separate strategy and content model calls. The fixed route is a deterministic baseline. No real campaign-generation provider run or cost/quality comparison has been recorded, so this is not the required fair E1 result.

## Tool gateway

| Agent | Allowed tools |
|---|---|
| Research | Search knowledge, get passage |
| Content | Check marketing copy |
| Review | Check request and marketing copy |
| Lead | Read leads, qualify a lead |
| Publisher | Prepare a mock publish action |

The gateway rejects calls outside an agent's allowlist and enforces the configured call budget. Tool results are structured. Four FastMCP servers have in-process tests. Compose configures HTTP transport, but that deployment path is not yet verified.

## Who decides

| Decision | Made by |
|---|---|
| Whether a request matches known unsafe patterns | Guardrail code |
| Which passages are retrieved | BM25, vector search, RRF and reranker code |
| Draft wording | Deterministic templates by default; optional LiteLLM strategy/content with schema-checked passage citations |
| Lead score | Deterministic code |
| Whether a prepared action runs | Human decision checked by code |
| Whether a lesson is stored for reuse | Human reviewer |

## Known limits

- Qdrant collections are workspace-scoped and persist across process restarts; evidence or embedding-model changes trigger a rebuild. The team confirms the Compose Qdrant service and volume were verified on a clean machine. Embedded local storage supports one process at a time; multi-process deployments should use the shared service.
- The original 30-query Recall@5 set is hand-labeled for the synthetic Cedarline profile. A second 72-query benchmark covers all six sample profiles (12 each); the small, project-authored sets are not evidence of retrieval quality across customer corpora.
- The cross-encoder weights are fetched on first use and cached locally. Model-generated copy is opt-in and still requires a person to verify the cited claims.
- Optional conversation history is bounded to 12 user/assistant messages and 6,000 characters. The replan detector covers selected conflict patterns only; the strategy ReAct loop has a two-search limit and is not an unrestricted autonomous agent.
- Real OpenRouter generation with `claude-haiku-5.5` is recorded in the experiment results; local Ollama/Qwen3 generation has not been run on this laptop.
- Web accounts have private workspaces and approvals record the signed-in email. There is no email verification, password reset, role system, or login rate limit; desktop apps do not use these accounts.
- The team reports clean-machine Compose verification; retain the actual run evidence. Grafana/dashboard proof and external HTTP MCP verification should be checked against the demo artifacts.
- E1-E5 and the E2B follow-up have recorded results, but E5 and the follow-up are small exploratory runs. The v3 multi-company evaluation is documented in the evaluation report. The 45-item packet shows κ=1.0 for human-human and judge-human ratings; this does not remove known source-support/approval-control weaknesses. The current ReAct and replan features have code tests, but their behavior has not been measured on a new protected evaluation set.

Redraw this diagram by hand for the final review, as the guidelines require.
