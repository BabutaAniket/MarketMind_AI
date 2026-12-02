"""FastAPI service: JSON API plus the browser UI served from /."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager
from statistics import median
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from marketmind import __version__
from marketmind.agents import ModelGenerationError
from marketmind.auth import (
    SESSION_COOKIE,
    AccountAlreadyExists,
    authenticate,
    cookie_secure,
    create_account,
    create_session,
    delete_session,
    user_for_session,
)
from marketmind.content import build_drafts
from marketmind.evaluation import run_evaluation, save_report
from marketmind.feedback import build_feedback_record, save_feedback
from marketmind.guardrails import check_input, check_output, sanitize_data
from marketmind.ingestion import PROFILE_FIELDS, build_record, load_knowledge
from marketmind.leads import score_lead
from marketmind.llm_client import verified_model_status
from marketmind.memory_store import append_jsonl, load_approved_lessons, read_json, read_jsonl, write_json
from marketmind.planner import ask_local_qwen, build_campaign_plan
from marketmind.retrieval import build_index, search_index, warm_up_models
from marketmind.retrieval_evaluation import run_retrieval_evaluation
from marketmind.safety import screen_input
from marketmind.schemas import (
    ActionDecision,
    ActionPrepare,
    CampaignRequest,
    DraftRequest,
    FeedbackInput,
    KnowledgeInput,
    KnowledgeSessionAccess,
    LeadInput,
    SearchRequest,
    UsabilityRecord,
    WorkflowResume,
    WorkflowStart,
)
from marketmind.settings import (
    SAMPLE_FILE,
    STATIC_DIR,
    load_config,
    workspace_file,
    workspace_scope,
)
from marketmind.tools.actions import decide_action, list_actions, list_simulations, prepare_action
from marketmind.workflow import invoke_workflow, workflow_status


@asynccontextmanager
async def lifespan(_: FastAPI):
    if os.getenv("MARKETMIND_SKIP_WARMUP") != "1":
        threading.Thread(target=_warm_up, name="model-warm-up", daemon=True).start()
    yield


def _warm_up() -> None:
    try:
        warm_up_models()
    except Exception as exc:  # noqa: BLE001 - warm-up is best effort; requests load models on demand
        logging.getLogger("marketmind").warning("Model warm-up failed: %s", exc)


app = FastAPI(title="MarketMind AI", version=__version__, lifespan=lifespan)

SOURCE_RISKS = {"prompt_injection", "secret_disclosure", "source_tampering", "auto_publish"}
KNOWLEDGE_SESSION_TTL_SECONDS = 12 * 60 * 60
REQUESTS = Counter("marketmind_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("marketmind_request_seconds", "HTTP request latency", ["path"])
PUBLIC_PATHS = {"/login", "/api/auth/register", "/api/auth/login", "/health", "/metrics"}


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=1024)


def _issue_knowledge_token(workflow_session_id: UUID | str | None) -> str | None:
    if workflow_session_id is None:
        return None
    path = workspace_file("knowledge_sessions.json")
    sessions = read_json(path) if path.exists() else {}
    now = int(time.time())
    sessions = {
        session_id: session
        for session_id, session in sessions.items()
        if isinstance(session, dict)
        and not session.get("consumed")
        and isinstance(session.get("expires_at"), (int, float))
        and session["expires_at"] > now
    }
    token = secrets.token_urlsafe(32)
    sessions[str(workflow_session_id)] = {
        "token_hash": hashlib.sha256(token.encode("utf-8")).hexdigest(),
        "expires_at": now + KNOWLEDGE_SESSION_TTL_SECONDS,
        "consumed": False,
    }
    write_json(path, sessions)
    return token


def _require_knowledge_token(
    workflow_session_id: UUID | str | None,
    token: str,
    *,
    consume: bool = False,
    allow_consumed: bool = False,
) -> None:
    if workflow_session_id is None or not token:
        raise HTTPException(
            status_code=409,
            detail="Save company information for this campaign session before using knowledge.",
        )
    path = workspace_file("knowledge_sessions.json")
    sessions = read_json(path) if path.exists() else {}
    session = sessions.get(str(workflow_session_id))
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = session.get("expires_at") if isinstance(session, dict) else None
    if (
        not isinstance(session, dict)
        or (session.get("consumed") and not allow_consumed)
        or not isinstance(expires_at, (int, float))
        or expires_at <= time.time()
        or not hmac.compare_digest(str(session.get("token_hash", "")), token_hash)
    ):
        raise HTTPException(
            status_code=409,
            detail="Knowledge is not active for this campaign session. Review and save company information again.",
        )
    if consume:
        session["consumed"] = True
        sessions[str(workflow_session_id)] = session
        write_json(path, sessions)


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = time.perf_counter()
    path = request.url.path
    origin = request.headers.get("origin")
    if request.method not in {"GET", "HEAD", "OPTIONS"} and origin:
        expected = f"{request.url.scheme}://{request.url.netloc}"
        parsed_origin = urlsplit(origin)
        if f"{parsed_origin.scheme}://{parsed_origin.netloc}" != expected:
            return Response(
                content=json.dumps({"detail": "Cross-site request blocked."}),
                status_code=403,
                media_type="application/json",
            )
    if path not in PUBLIC_PATHS and not path.startswith("/static/"):
        user = user_for_session(request.cookies.get(SESSION_COOKIE))
        if user is None:
            response = (
                RedirectResponse("/login", status_code=303)
                if path == "/" or path.startswith("/docs") or path.startswith("/redoc")
                else Response(
                    content=json.dumps({"detail": "Sign in to continue."}),
                    status_code=401,
                    media_type="application/json",
                )
            )
            return response
        request.state.user = user
        with workspace_scope(user["id"]):
            response = await call_next(request)
    else:
        response = await call_next(request)
    path = request.url.path if request.url.path.startswith("/api") or request.url.path == "/health" else "other"
    REQUESTS.labels(request.method, path, response.status_code).inc()
    LATENCY.labels(path).observe(time.perf_counter() - start)
    return response


def require_knowledge() -> dict:
    try:
        return load_knowledge()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def require_admin(request: Request) -> None:
    if request.state.user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="This feature is available to administrators only.")


def _record_workflow_run(thread_id: str, campaign: dict, result: dict) -> None:
    path = workspace_file("campaign_runs.json")
    runs = read_json(path) if path.exists() else {}
    existing = runs.get(thread_id, {})
    plan = result.get("plan") or {}
    inputs = plan.get("inputs") or {}
    company = plan.get("company_context") or {}
    action = result.get("action") or {}
    payload = action.get("exact_payload") or {}
    summary = payload.get("campaign_summary") or {}
    now = int(time.time())
    record = {
        **existing,
        "thread_id": thread_id,
        "company_name": (
            summary.get("company_name")
            or company.get("company_name")
            or campaign.get("company_name")
            or existing.get("company_name", "")
        ),
        "objective": summary.get("objective") or inputs.get("objective") or campaign.get("objective", ""),
        "audience": summary.get("audience") or inputs.get("audience") or campaign.get("audience", ""),
        "channels": summary.get("channels") or inputs.get("channels") or campaign.get("channels", []),
        "status": result.get("status", existing.get("status", "running")),
        "action_id": action.get("action_id") or existing.get("action_id", ""),
        "created_at": existing.get("created_at", now),
        "updated_at": now,
    }
    runs[thread_id] = record
    write_json(path, runs)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "service": "marketmind-ai", "version": __version__, "publish_allowed": False}


@app.get("/login")
def login_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "login.html")


@app.post("/api/auth/register")
def register(body: Credentials, response: Response) -> dict:
    try:
        user = create_account(body.email, body.password)
    except AccountAlreadyExists as exc:
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    token = create_session(user["id"])
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    return {"email": user["email"], "role": user["role"]}


@app.post("/api/auth/login")
def login(body: Credentials, response: Response) -> dict:
    user = authenticate(body.email, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    token = create_session(user["id"])
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    return {"email": user["email"], "role": user["role"]}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict:
    delete_session(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=cookie_secure(), samesite="strict")
    return {"logged_out": True}


@app.get("/api/auth/me")
def current_user(request: Request) -> dict:
    return {"email": request.state.user["email"], "role": request.state.user["role"]}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/status")
def status(request: Request) -> dict:
    knowledge_file = workspace_file("knowledge_base.json")
    plan_file = workspace_file("campaign_plan.json")
    runs_file = workspace_file("campaign_runs.json")
    run_records = read_json(runs_file) if runs_file.exists() else {}
    return {
        "llm": verified_model_status(),
        "knowledge_saved": knowledge_file.exists(),
        "company": (read_json(knowledge_file) if knowledge_file.exists() else {}).get("company_profile", {}).get("company_name", ""),
        "plan_saved": plan_file.exists(),
        "leads": len(read_jsonl(workspace_file("leads.jsonl"))),
        "approved_lessons": len(load_approved_lessons(limit=1000)),
        "pending_actions": sum(a["status"] == "waiting_for_human_approval" for a in list_actions()),
        "runs": len(run_records),
        "role": request.state.user["role"],
        "workspace_scope": "Personal account workspace",
        "organization_support": False,
        "roles_supported": True,
    }


@app.get("/api/runs")
def campaign_runs() -> dict:
    path = workspace_file("campaign_runs.json")
    records = read_json(path) if path.exists() else {}
    ordered = sorted(records.values(), key=lambda run: run.get("updated_at", 0), reverse=True)
    return {"runs": ordered}


@app.get("/api/knowledge")
def get_knowledge() -> dict:
    knowledge_file = workspace_file("knowledge_base.json")
    saved = read_json(knowledge_file) if knowledge_file.exists() else {}
    return {"profile_fields": PROFILE_FIELDS, "saved": bool(saved), **saved}


@app.get("/api/sample")
def sample() -> dict:
    return read_json(SAMPLE_FILE)


@app.post("/api/knowledge")
def save_knowledge(body: KnowledgeInput) -> dict:
    if not body.source_text.strip() and not body.sources and not any(body.company_profile.values()):
        raise HTTPException(status_code=422, detail="Provide company details or source text.")
    safe_profile = sanitize_data(body.company_profile)
    safe_source = sanitize_data(body.source_text)
    safe_sources = [sanitize_data(source.model_dump()) for source in body.sources]
    record = build_record(safe_profile, safe_source, safe_sources)
    write_json(workspace_file("knowledge_base.json"), record)
    knowledge_token = _issue_knowledge_token(
        str(body.workflow_session_id) if body.workflow_session_id is not None else None
    )
    screened_sources = [safe_source, *(source["text"] for source in safe_sources)]
    flagged = set()
    for source_text in screened_sources:
        screen = check_input(source_text)
        flagged.update(set(screen["risk_categories"]) & SOURCE_RISKS)
        if screen["injection_patterns"]:
            flagged.add("prompt_injection")
    was_redacted = safe_source != body.source_text or safe_profile != body.company_profile or safe_sources != [
        source.model_dump() for source in body.sources
    ]
    return {
        "saved": True,
        "word_count": record["extraction"]["word_count"],
        "knowledge_token": knowledge_token,
        "warnings": sorted(
            flagged | ({"pii_redacted"} if was_redacted else set())
        ),
    }


@app.post("/api/search")
def search(body: SearchRequest) -> dict:
    _require_knowledge_token(body.workflow_session_id, body.knowledge_token, allow_consumed=True)
    index = build_index(require_knowledge())
    results = search_index(index, body.query, top_k=body.top_k)
    if body.save:
        write_json(workspace_file("retrieval_test_results.json"), {"query": body.query, "results": results, "human_review_required": True})
    return {"query": body.query, "chunks_indexed": len(index["chunks"]), "results": results}


def plan_events(body: CampaignRequest) -> Iterator[dict]:
    safe_request = sanitize_data(body.model_dump(exclude={"use_llm", "workflow_session_id", "knowledge_token"}))
    guard = screen_input(json.dumps(safe_request, ensure_ascii=False))
    yield {"step": "input_guardrail", "allowed": guard["allowed"], "risk_categories": guard["risk_categories"]}
    if not guard["allowed"]:
        yield {"step": "blocked", "error": "The request was blocked by the input guardrail."}
        return
    knowledge = require_knowledge()
    results = search_index(
        build_index(knowledge),
        f"{safe_request['objective']} {safe_request['offer']} benefits",
        top_k=5,
    )
    yield {"step": "retrieval", "passages": len(results)}
    plan = build_campaign_plan(
        knowledge,
        {"results": results},
        safe_request["objective"],
        safe_request["audience"],
        safe_request["offer"],
        ", ".join(safe_request["channels"]),
        safe_request["tone"],
        safe_request["budget"],
    )
    plan["generation"] = {
        "status": "template_generated",
        "model": None,
        "message": "Prepared from the saved company profile; no language model was used.",
    }
    yield {"step": "plan", "created": True}
    if body.use_llm:
        yield {"step": "llm", "status": "generating"}
        try:
            plan["qwen3_output"] = ask_local_qwen(plan)
        except RuntimeError as exc:
            plan["generation"] = {
                "status": "template_fallback",
                "model": None,
                "message": "Model generation failed; this result is a template-based fallback.",
                "error": str(exc),
            }
            yield {"step": "llm", "status": "failed", "error": str(exc)}
        else:
            llm_config = load_config()["llm"]
            provider = llm_config["provider"]
            model = llm_config["ollama_model"] if provider == "ollama" else llm_config["openrouter_model"]
            plan["generation"] = {
                "status": "ai_generated",
                "model": f"{provider}/{model}",
                "message": "The configured model generated campaign suggestions.",
            }
            yield {"step": "llm", "status": "done"}
    write_json(workspace_file("campaign_plan.json"), plan)
    yield {"step": "done", "plan": plan}


def _workflow_view(result: dict) -> dict:
    interruptions = result.get("__interrupt__", ())
    pending = []
    for item in interruptions:
        value = getattr(item, "value", None)
        if value is not None:
            pending.append(value)
    return {
        "thread_id": result["thread_id"],
        "status": result.get("status", "running"),
        "events": result.get("events", []),
        "plan": result.get("plan"),
        "replan": result.get("replan"),
        "strategy": result.get("strategy"),
        "react_trace": result.get("react_trace", []),
        "content_brief": result.get("content_brief"),
        "lead_brief": result.get("lead_brief"),
        "specialists": result.get("specialists", {}),
        "drafts": result.get("drafts"),
        "generation": result.get("generation"),
        "review": result.get("review"),
        "action": result.get("action"),
        "tool_calls": result.get("tool_calls", []),
        "retries": result.get("retries", 0),
        "interrupts": pending,
        "errors": result.get("errors", []),
    }


@app.post("/api/workflow/start")
def start_workflow(body: WorkflowStart) -> dict:
    _require_knowledge_token(
        body.campaign.workflow_session_id,
        body.campaign.knowledge_token,
        consume=True,
    )
    thread_id = body.thread_id or str(uuid4())
    try:
        campaign = body.campaign.model_dump(exclude={"workflow_session_id", "knowledge_token"})
        result = invoke_workflow(campaign, thread_id=thread_id)
    except ModelGenerationError as exc:
        raise HTTPException(status_code=502, detail=f"Campaign model generation failed: {exc}") from exc
    view = _workflow_view(result)
    _record_workflow_run(thread_id, campaign, view)
    return view


@app.get("/api/workflow/{thread_id}")
def get_workflow(thread_id: str) -> dict:
    state = workflow_status(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    return state


@app.post("/api/workflow/{thread_id}/resume")
def resume_workflow(thread_id: str, body: WorkflowResume, request: Request) -> dict:
    state = workflow_status(thread_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    if state.get("status") != "awaiting_approval":
        raise HTTPException(status_code=409, detail="Workflow is not waiting for approval.")
    decision = body.model_dump()
    decision["reviewer"] = request.state.user["email"]
    result = invoke_workflow(thread_id=thread_id, resume=decision)
    view = _workflow_view(result)
    _record_workflow_run(thread_id, (state.get("plan") or {}).get("inputs", {}), view)
    return view


@app.post("/api/plan")
def create_plan(body: CampaignRequest, request: Request) -> dict:
    require_admin(request)
    _require_knowledge_token(body.workflow_session_id, body.knowledge_token, allow_consumed=True)
    events = list(plan_events(body))
    last = events[-1]
    if last["step"] == "blocked":
        raise HTTPException(status_code=400, detail=last["error"])
    return {"events": events[:-1], "plan": last["plan"]}


@app.post("/api/plan/stream")
def stream_plan(body: CampaignRequest, request: Request) -> StreamingResponse:
    require_admin(request)
    _require_knowledge_token(body.workflow_session_id, body.knowledge_token, allow_consumed=True)
    workspace_id = request.state.user["id"]
    events = plan_events(body)

    def lines() -> Iterator[str]:
        while True:
            try:
                with workspace_scope(workspace_id):
                    event = next(events)
            except StopIteration:
                break
            except HTTPException as exc:
                yield json.dumps({"step": "blocked", "error": exc.detail}) + "\n"
                break
            yield json.dumps(event, ensure_ascii=False) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@app.post("/api/drafts")
def create_drafts(body: DraftRequest, request: Request) -> dict:
    require_admin(request)
    _require_knowledge_token(body.workflow_session_id, body.knowledge_token, allow_consumed=True)
    record = build_drafts(require_knowledge(), body.campaign_goal, body.call_to_action)
    for draft in record["drafts"].values():
        draft["compliance"] = check_output(draft["text"])
    write_json(workspace_file("content_drafts.json"), record)
    return record


@app.post("/api/leads/score")
def lead_score(body: LeadInput) -> dict:
    return score_lead(body.model_dump())


@app.get("/api/leads")
def leads() -> dict:
    return {"leads": read_jsonl(workspace_file("leads.jsonl"))}


@app.post("/api/actions/prepare")
def action_prepare(body: ActionPrepare) -> dict:
    result = prepare_action(body.action_type, body.payload)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/api/actions")
def actions(action_id: str = "") -> dict:
    if not action_id:
        return {"actions": []}
    return {"actions": [action for action in list_actions() if action["action_id"] == action_id]}


@app.get("/api/simulator")
def simulator(request: Request, thread_id: str = "") -> dict:
    require_admin(request)
    if not thread_id:
        return {"simulations": []}
    state = workflow_status(thread_id)
    if state is None:
        return {"simulations": []}
    action = state.get("action") or {}
    action_id = action.get("action_id") or ""
    if not action_id:
        interrupts = state.get("interrupts") or []
        action_id = interrupts[0].get("action_id", "") if interrupts else ""
    return {"simulations": list_simulations(action_id=action_id)}


@app.get("/api/published")
def published_actions() -> dict:
    receipts = [
        simulation
        for action in list_actions()
        if action.get("status") == "simulated" and action.get("external_side_effect") is False
        for simulation in action.get("simulations", [])
    ]
    return {
        "receipts": sorted(receipts, key=lambda receipt: receipt.get("recorded_at", ""), reverse=True)
    }


@app.post("/api/actions/decide")
def action_decide(body: ActionDecision, request: Request) -> dict:
    result = decide_action(
        body.action_id,
        body.decision,
        body.payload_hash,
        body.edited_payload,
        request.state.user["email"],
    )
    if not result["ok"]:
        raise HTTPException(status_code=409, detail=result["error"])
    return result


@app.get("/api/lessons")
def lessons() -> dict:
    return {"lessons": load_approved_lessons(limit=50)}


@app.post("/api/feedback")
def feedback(body: FeedbackInput, request: Request) -> dict:
    require_admin(request)
    plan_file = workspace_file("campaign_plan.json")
    if not plan_file.exists():
        raise HTTPException(status_code=409, detail="Create a campaign plan first.")
    record = build_feedback_record(
        read_json(plan_file), body.decision, body.raw_input, body.corrected_meaning, body.lesson
    )
    save_feedback(record)
    return {"saved": True, "used_for_future_prompts": record["human_approved"]}


@app.post("/api/usability")
def record_usability(body: UsabilityRecord, request: Request) -> dict:
    require_admin(request)
    from datetime import datetime

    record = body.model_dump()
    record.update(
        {
            "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "reviewer": request.state.user["email"],
        }
    )
    append_jsonl(workspace_file("usability.jsonl"), record)
    return {"saved": True}


@app.get("/api/usability")
def usability_summary(request: Request) -> dict:
    require_admin(request)
    records = read_jsonl(workspace_file("usability.jsonl"))
    def average(field: str) -> float:
        values = [float(row[field]) for row in records if float(row.get(field, 0) or 0) > 0]
        return round(sum(values) / len(values), 2) if values else 0
    manual = [float(row["manual_minutes"]) for row in records if float(row.get("manual_minutes", 0) or 0) > 0]
    assisted = [float(row["assisted_minutes"]) for row in records if float(row.get("assisted_minutes", 0) or 0) > 0]
    return {
        "participant_count": len(records),
        "median_manual_minutes": median(manual) if manual else 0,
        "median_assisted_minutes": median(assisted) if assisted else 0,
        "usefulness": average("usefulness"),
        "clarity": average("clarity"),
        "evidence_support": average("evidence_support"),
        "completed_without_help": sum(1 for row in records if row.get("completed_without_help")),
        "validated": len(records) >= 5,
        "scope": "Local pilot records only; not evidence of a representative market study.",
    }


@app.post("/api/evaluation/run")
def evaluation_run(request: Request) -> dict:
    require_admin(request)
    try:
        report = run_evaluation()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    save_report(report)
    return report


@app.post("/api/evaluation/retrieval")
def retrieval_evaluation(body: KnowledgeSessionAccess, request: Request) -> dict:
    require_admin(request)
    _require_knowledge_token(body.workflow_session_id, body.knowledge_token, allow_consumed=True)
    report = run_retrieval_evaluation()
    write_json(workspace_file("retrieval_report.json"), report)
    return report


@app.get("/api/evaluation/report")
def evaluation_report(request: Request) -> dict:
    require_admin(request)
    report_file = workspace_file("evaluation_report.json")
    if not report_file.exists():
        raise HTTPException(status_code=404, detail="No report yet.")
    return read_json(report_file)


@app.get("/")
def index_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
