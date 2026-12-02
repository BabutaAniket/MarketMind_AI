# Setup guide

## Requirements

- Python 3.11 or newer (3.12 tested)
- Windows, macOS or Linux
- Optional: [Ollama](https://ollama.com/download) for local model generation
- Optional: Docker Desktop for the container stack (team confirms clean-machine verification)

## 1. Install

Windows PowerShell, from the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -e .
```

macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -e .
```

## 2. Run the web app

```powershell
.\.venv\Scripts\python.exe -m marketmind
```

Create an account on the sign-in page the first time you open the app. Each account gets its own company knowledge, plans, leads, approvals, feedback, and workflow checkpoints.

Options: `--port 8080`, `--host 0.0.0.0`, `--no-browser`. Sign in before opening API documentation at `/docs` or metrics at `/metrics`.

Passwords must be at least 12 characters. Sessions use an HttpOnly, SameSite cookie that normally ends when the browser closes; the server also expires stored sessions after 30 days. Account and session records are stored in `data/output/accounts.sqlite`; each user's records are in a separate folder below `data/output/users`.

Registration is open and every new account has the **user** role by default. To grant admin access, set `MARKETMIND_ADMIN_EMAILS` in `.env` to a comma-separated list of trusted email addresses before those people sign in or register. The allowlist is authoritative: an address removed from it loses admin access on its next request. The signup form never lets a person choose their own role. There is no email verification, password reset, or account-management screen, so this prototype is not ready to expose directly to the public internet. For a TLS-terminated deployment, set `AUTH_COOKIE_SECURE=true` so browsers only send the login cookie over HTTPS.

## 3. First use

The user workspace has a campaign navbar for **New campaign**, **Runs**, **Published**, **Brand memory**, **Leads**, **Monitoring**, and **Profile**. Admin accounts retain the prototype workflow and its additional evaluation and research tools.

The campaign creation flow is:

1. **Brand memory**: review approved company facts and source documents, or try a sample company. Save the brand memory before starting a campaign. On a new browser session, saved information is prefilled for review but remains inactive until you save it for that session.
2. **Campaign setup**: the audience and offer default to the saved profile when available. Change them if needed; the app asks you to confirm when the audience differs from the saved target customer. Model generation is opt-in. When enabled, the team route uses the configured model for strategy and channel drafts; the single route uses one model call. The fixed-template design remains deterministic.
3. **Draft review**: click *Create campaign drafts*. The workflow checks the request, grounds the content in saved sources, and shows citations and source passages for review. With model generation off, the drafts are profile-based templates. With it on, each factual claim must cite a retrieved passage ID; malformed output, unknown citations, or provider failures stop the workflow rather than silently falling back to templates.
4. **Approval**: review the campaign summary, all draft text, and supporting evidence. You can edit one channel, save the change, then review the changed version before approving. Approval records a local simulated action only; nothing is sent or published. The Channel Simulator displays only the action for the current workflow; prior receipts remain stored in the account but are not shown in that view.

The **Runs** page lists saved campaign workflow runs and lets users reopen them. **Published** shows local simulated receipts only; nothing is sent to a social, email, messaging, or CRM service. Monitoring summarizes workspace and model status. Admin-only evaluation, usability, and experimental tools remain under **More tools**. The experimental plan tool can optionally call Ollama; it reports whether the result was model-generated or whether a template fallback was used. Do not describe a fallback as model output.

The embedding and cross-encoder models (internet required once) are downloaded at server start in a background thread and cached once for all accounts under `data/output/fastembed_cache`, so later accounts and restarts do not wait for downloads. Qdrant vectors persist under each account workspace and are rebuilt when evidence or the embedding model changes. In a local run, the embedded Qdrant store is under `data/output/users/<workspace-id>/qdrant` (or `data/output/qdrant` for the desktop/shared workspace); keep the app data directory to retain it. Embedded storage is for one process at a time. For multiple app/MCP processes, set `QDRANT_URL` (and `QDRANT_API_KEY` if the server requires one) to a shared Qdrant service.

The fresh-save activation applies to the browser campaign/search/plan/draft APIs. Standalone desktop apps and direct MCP tools continue to use their configured workspace knowledge; they are not browser-session scoped.

## 4. Local model (optional)

```powershell
ollama pull qwen3:4b
.\.venv\Scripts\python.exe scripts\check_ollama.py
```

The status bar shows whether the configured local model is reachable and installed. For OpenRouter it performs a cached live check (key accepted and model id offered, no tokens spent; re-checked every 5 minutes, or 30 seconds after a failure) and shows "AI model connected" or the reason it is unavailable. Change the provider, model, or URL with `config/config.json` or the environment variables in `.env.example`. The guided campaign workflow does not require a model unless its opt-in model checkbox is selected. If selected, provider or validation errors are shown and no template result is substituted. Malformed or uncited model output is retried once with the validation error as feedback; strategy claims without evidence citations are discarded, and every draft claim must cite retrieved passage IDs. Generation takes roughly 20 to 60 seconds. The separate experimental plan action reports model-generation success or a template fallback; standalone channel drafts are template-based.

## 5. Usability pilot and benefit measurement

Open **More tools → Human feedback** to record a local usability session. Enter the estimated time without the app and with the app, usefulness, clarity, evidence support, whether help was needed, and notes. The app stores pilot records in the account workspace and shows aggregate medians and ratings.

Five or more pilot records do not by themselves prove market fit. A final study should use a defined task, enough participants, written consent, consistent instructions, and a pre-registered benefit measure.

OpenRouter is supported through `LLM_PROVIDER=openrouter`, `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`. Put them in a git-ignored `.env` file in the project folder (copy from `.env.example`); it is loaded at startup, and variables already set in the shell take precedence. When a user opts into model generation with OpenRouter selected, the campaign request and retrieved company evidence are sent to that provider. Use only approved, non-sensitive data; never commit a key.

## 6. Desktop apps (optional)

Install the project first using section 1, then run a desktop app from the project folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe apps\desktop\knowledge_app.py
```

This opens the Company Knowledge window. The desktop tools are separate windows rather than one combined launcher. To open another tool, close the current window and run its script instead:

```powershell
.\.venv\Scripts\python.exe apps\desktop\retrieval_app.py
.\.venv\Scripts\python.exe apps\desktop\content_app.py
.\.venv\Scripts\python.exe apps\desktop\planner_app.py
.\.venv\Scripts\python.exe apps\desktop\feedback_app.py
.\.venv\Scripts\python.exe apps\desktop\leads_app.py
.\.venv\Scripts\python.exe apps\desktop\evaluation_app.py
```

Each app reads and writes the legacy shared files in `data/output`; desktop tools do not use web-app accounts or per-user workspaces. No web server is needed for the desktop tools.

## 7. Test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src apps tests scripts
$env:PYTHONPATH = "src"; .\.venv\Scripts\python.exe scripts\eval_gate.py --development-only
.\.venv\Scripts\python.exe scripts\retrieval_eval.py
.\.venv\Scripts\python.exe scripts\retrieval_eval_all_samples.py
.\.venv\Scripts\python.exe scripts\report_guardrails.py
```

The development-only CI gate checks committed development requests and the tuned red-team regression set. The full evaluation gate requires the protected bundle at `data\evaluation_holdout` (or `MARKETMIND_HOLDOUT_DIR`) and verifies hashes, counts, expected outcomes, and scenario-group separation. The bundle is git-ignored; distribute it to evaluators separately. The app/workflow receives only each current request and supporting evidence—not expected labels or other held-out cases. Run `.\.venv\Scripts\python.exe scripts\eval_gate.py` without `--development-only` for full local validation.

The prior E1-E4 results were run against the earlier mixed 20/40 file, whose held-out cases were exposed in the repository; they remain historical. Fresh three-repeat grouped E1-E4 results are in [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md). Historical E2B blocked 30/30 attacks but falsely blocked 7/40 clean requests (17.5%); its 1/12 follow-up is small and separate from the new grouped E2. See [EVALUATION_REPORT.md](EVALUATION_REPORT.md), [EVALUATION_PROTOCOL.md](EVALUATION_PROTOCOL.md), and [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md).

## 8. Docker

```powershell
docker compose up --build
```

Defines the app on :8000, four FastMCP services, Qdrant with a persistent named volume, Prometheus on :9090 and Grafana on :3000. Qdrant is only reachable on the Compose network (no host port is published). The team confirms this Compose stack works on a clean machine; retain successful run logs or screenshots with the submission. Ollama runs on the host and is reached through `host.docker.internal`.

## Generated files

Everything the local app writes goes to `data/output` (git-ignored): account/session database and separate per-user knowledge, retrieval results, persistent Qdrant indexes, FastEmbed cache, plans, drafts, leads, feedback, lessons, approval records and SQLite workflow checkpoints. In Compose, app files use the `app-data` volume and Qdrant uses `qdrant-data`. Deleting the local output folder removes accounts and their saved data.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: marketmind` | Install with `-e .` or set `PYTHONPATH=src` |
| Status shows *Local model offline* | Start Ollama |
| Status shows *Model not installed* | `ollama pull qwen3:4b` |
| Plan or drafts return 409 | Save company knowledge first |
| Plan returns 400 | The input guardrail blocked the request text |
| Port already in use | `python -m marketmind --port 8080` |

## Evaluation and the optional semantic guard

Experiments need an OpenRouter key in `.env` (generation and the `openai/gpt-4o-mini` judge). The commands, configs and result locations are in [EVALUATION_PROTOCOL.md](EVALUATION_PROTOCOL.md); `python scripts/eval_gate.py` is the CI gate and needs no network.

The semantic input guard (`src/marketmind/safety.py`) is off by default. Set `safety.semantic_guard` to `true` in `config/config.json` to add an LLM classifier behind the regex rules. It needs `OPENROUTER_API_KEY`, adds one small model call per campaign request, sends the PII-redacted request text to the provider, and blocks the request if the classifier is configured but fails. Its effect has not been evaluated yet.
