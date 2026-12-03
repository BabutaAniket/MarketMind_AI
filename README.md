# MarketMind AI

Grounded campaign planning and lead qualification for a company's own marketing. Every draft is traceable to saved company information, and nothing is sent or published without a human approving the exact payload. All external actions are mocked.

## Quick start

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -e .
.\.venv\Scripts\python.exe -m marketmind
```

The browser opens at <http://127.0.0.1:8000>. New accounts are regular users by default. Configure `MARKETMIND_ADMIN_EMAILS` in `.env` to grant admin access; signup never allows self-assigned admin roles. Users get a focused campaign workspace, while admins retain evaluation and research tools. See [docs/SETUP.md](docs/SETUP.md) for role setup and the full walkthrough. Each account has a separate workspace. Standalone desktop tools and direct MCP calls remain workspace-scoped and are not browser-session scoped.

For a repeatable Docker demo walkthrough, preflight script, and presentation talking points, see [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## What is included

| Area | Where |
|---|---|
| Web app (FastAPI + browser UI) | `src/marketmind/api`, `src/marketmind/web/static` |
| Desktop apps (Tkinter) | `apps/desktop` |
| Core logic: ingestion, hybrid retrieval, planning, drafts, leads, feedback, evaluation | `src/marketmind` |
| LangGraph workflow, SQLite checkpoint and approval interrupt | `src/marketmind/workflow.py` |
| FastMCP knowledge, records, checks and actions servers | `src/marketmind/mcp` |
| Tool allowlists, call budget and scrubbed audit summaries | `src/marketmind/tools/gateway.py` |
| Guardrails and specialist agents | `src/marketmind/guardrails.py`, `agents.py`, `orchestrator.py` |
| Evaluation development data, configs and historical reports | `scripts/eval` |
| Protected final held-out bundle | `data/evaluation_holdout` (git-ignored; distribute separately) |
| Tests and CI gate | `tests`, `scripts/eval_gate.py`, `.github/workflows/ci.yml` |
| Docker, Prometheus, Grafana | `Dockerfile`, `docker-compose.yml`, `config` |
| Submission documents | `docs` |

## Layout

```
MarketMind_AI/
├── src/marketmind/        application package
│   ├── api/               FastAPI app
│   ├── mcp/               four FastMCP server entry points
│   ├── tools/             logic, gateway and approval records
│   ├── workflow.py        LangGraph graph and SQLite checkpoint
│   └── web/static/        browser UI
├── apps/desktop/          Tkinter apps (same logic as the web app)
├── config/                config.json, Prometheus, alerts, Grafana
├── data/
│   ├── input/             source documents
│   ├── sample/            synthetic sample company
│   ├── evaluation_holdout/ protected final cases (git-ignored; separate delivery)
│   └── output/            generated files (git-ignored)
├── scripts/eval/          development cases, configs, reports and historical runs
├── docs/                  setup, architecture, policies, reports
├── scripts/               Ollama check, CI evaluation gate
└── tests/
```

## Status

MarketMind AI is a GenAI capstone prototype for evidence-linked campaign drafting with human approval. It combines source retrieval, optional specialist LLM generation, bounded replan and ReAct behavior, short-term context trimming, selected guardrails, and an exact-payload approval checkpoint. Retrieval improved Recall@5 from 0.7241 to 0.9310 on 30 Cedarline queries and reached 0.9861 on a separate 72-query check across six sample profiles (project-authored labels). On the final V5 set (60 clean requests and 36 attacks across six demo profiles), both agent designs substantially outperformed the fixed template. The team configuration scored 1.3 cases higher than the single agent at about 2.95x workflow cost, making efficiency a clear next design opportunity. Regex defenses reduced observed attack success; semantic screening blocked every tested attack but also blocked 40% of clean-labelled safe-replan requests, so it remains disabled by default. With grounding validation disabled, the code checker found 14 unsupported structured claims and one nonexistent citation over 180 runs; with it on, it found none. The judge review has strong human agreement on constructed items, with remaining source-support and approval-boundary limitations. The report presents measured results and trade-offs, not production readiness or external user impact. The [focused, editable nine-slide PowerPoint](docs/FINAL_CAPSTONE_PROBLEM_ARCHITECTURE_DISCOVERIES.pptx) emphasizes the problem, architecture and evaluation discoveries. The original [11-slide PowerPoint](docs/FINAL_CAPSTONE_PRESENTATION.pptx) and [PDF](docs/FINAL_CAPSTONE_PRESENTATION.pdf) are also available; the [interactive HTML version](docs/FINAL_CAPSTONE_PRESENTATION.html) supports arrow-key navigation. The team confirms clean-machine Docker/Compose verification. See [docs/GUIDELINE_STATUS.md](docs/GUIDELINE_STATUS.md) and [docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md).

Evaluation split rules, protected bundle instructions, judge-labeling procedure, agreement tooling, and fresh experiment definitions are in [docs/EVALUATION_PROTOCOL.md](docs/EVALUATION_PROTOCOL.md). Full local gate and final experiments require the separately distributed bundle; CI is development-only.

## Safety boundary

No social post, message, email or CRM write reaches an external system. Approved channel actions create a clearly labeled local simulator receipt (`SIMULATED - NOT SENT`) in the account's action record; approved leads are written only to a local file.
