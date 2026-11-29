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
    P --> S[Strategy specialist: optional LLM]
    S --> C[Content specialist: optional LLM]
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

1. The user saves a company profile, source text, and optionally multiple approved documents with source references and dates. The demo sample is fictional. Source text is screened for selected injection risks.
2. `POST /api/workflow/start` starts a graph run with a unique `thread_id`.
3. The graph checks the request, then calls the read-only knowledge FastMCP tool through the tool gateway.
4. Retrieval preserves passage IDs, source references and dates. It combines BM25 and FastEmbed vectors with RRF, then applies the configured FastEmbed cross-encoder to the top candidate passages. Qdrant persists vectors per workspace and embedding/evidence version. Local runs use embedded on-disk storage; Compose uses a Qdrant service backed by a named volume.
5. The planner and lead specialist remain deterministic. With the opt-in model setting, the team route calls LiteLLM for a structured strategy and structured channel drafts. Each factual claim must cite a retrieved passage ID; malformed output, missing channels, unknown citations, or provider errors stop the workflow. With model generation off, the workflow uses deterministic templates.
6. The review node calls the Checks FastMCP server. A forbidden phrase can trigger one deterministic correction attempt. The approval payload includes drafts, their claim citations, and source passages.
7. The publisher role prepares a mock action through the Actions FastMCP server. The graph pauses at `interrupt()` and checkpoints the state in SQLite.
8. The reviewer sees the exact payload and hash. An edit changes the hash and returns the workflow to the interrupt. A stale hash, replay, or rejected action cannot execute.
9. Resume uses `Command(resume=...)` and the same `thread_id`. Approved publication is recorded as mock-only; no external system is contacted.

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

- Qdrant collections are workspace-scoped and persist across process restarts; evidence or embedding-model changes trigger a rebuild. The Compose Qdrant service and volume are configured but have not been verified on a clean machine. Embedded local storage supports one process at a time; multi-process deployments should use the shared service.
- The 30-query Recall@5 set is hand-labeled for the included synthetic company only; it is not evidence of retrieval quality across customer corpora.
- The cross-encoder weights are fetched on first use and cached locally. Model-generated copy is opt-in and still requires a person to verify the cited claims.
- No real Ollama or OpenRouter generation has been run here.
- Web accounts have private workspaces and approvals record the signed-in email. There is no email verification, password reset, role system, or login rate limit; desktop apps do not use these accounts.
- Compose, Grafana and external HTTP MCP transports still need a clean-machine test.
- Reflexion, E1-E4, the calibrated judge and full held-out evaluation remain pending.

Redraw this diagram by hand for the final review, as the guidelines require.
