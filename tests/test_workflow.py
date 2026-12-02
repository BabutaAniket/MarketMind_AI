import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from marketmind.api.app import app
from marketmind.settings import SAMPLE_FILE

client = TestClient(app)


@pytest.fixture(autouse=True)
def signed_in_user(monkeypatch):
    monkeypatch.setenv("MARKETMIND_ADMIN_EMAILS", "workflow@example.com")
    response = client.post(
        "/api/auth/register",
        json={"email": "workflow@example.com", "password": "a-very-long-workflow-password"},
    )
    assert response.status_code == 200
    assert client.get("/api/auth/me").json()["role"] == "admin"


def _save_sample() -> dict:
    sample = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    access = {"workflow_session_id": str(uuid4())}
    response = client.post("/api/knowledge", json={**sample, **access})
    assert response.status_code == 200, response.text
    return {**access, "knowledge_token": response.json()["knowledge_token"]}


def _start(design: str = "team") -> dict:
    access = _save_sample()
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "design": design,
                **access,
            }
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "awaiting_approval"
    assert result["interrupts"]
    if design == "team":
        assert result["strategy"]["sender"] == "strategy_agent"
        assert result["content_brief"]["sender"] == "content_agent"
        assert result["lead_brief"]["sender"] == "lead_agent"
    if design == "single":
        assert result["specialists"]["single_agent"]["sender"] == "single_agent"
    assert result["specialists"]["compliance"]["payload"]["human_review_required"] is True
    expected_tools = {
        "search_company_knowledge",
        "check_marketing_copy",
        "prepare_workflow_publish",
    }
    if design == "team":
        expected_tools.add("get_leads")
    assert {item["tool"] for item in result["tool_calls"]} >= expected_tools
    assert all(item["ok"] for item in result["tool_calls"])
    assert all(item["call_number"] <= item["budget"] for item in result["tool_calls"])
    return result


def test_langgraph_pauses_then_resumes_after_exact_approval():
    pending = _start()
    approval = pending["interrupts"][0]
    assert approval["payload"]["campaign_summary"]["audience"] == "Small project teams"
    assert approval["payload"]["drafts"]["instagram"]["text"]
    assert approval["payload"]["sources"][0]["evidence_text"]
    assert "plan" not in approval["payload"]
    status = client.get(f"/api/workflow/{pending['thread_id']}")
    assert status.status_code == 200
    assert status.json()["status"] == "awaiting_approval"
    assert status.json()["interrupts"][0]["payload_hash"] == approval["payload_hash"]
    assert client.get(f"/api/simulator?thread_id={pending['thread_id']}").json() == {"simulations": []}

    approved = client.post(
        f"/api/workflow/{pending['thread_id']}/resume",
        json={"decision": "approve", "payload_hash": approval["payload_hash"]},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved_mock"
    assert approved.json()["action"]["external_side_effect"] is False
    simulations = client.get(f"/api/simulator?thread_id={pending['thread_id']}").json()["simulations"]
    assert len(simulations) == 1
    assert simulations[0]["campaign_name"] == "Cedarline Studio (synthetic)"


def test_edit_invalidates_old_hash_and_requires_second_interrupt():
    pending = _start()
    thread_id = pending["thread_id"]
    old = pending["interrupts"][0]
    edited_payload = dict(old["payload"])
    edited_payload["reviewer_note"] = "Edited in demo"

    edited = client.post(
        f"/api/workflow/{thread_id}/resume",
        json={"decision": "edit", "edited_payload": edited_payload},
    )
    assert edited.status_code == 200, edited.text
    new = edited.json()["interrupts"][0]
    assert new["payload_hash"] != old["payload_hash"]

    stale = client.post(
        f"/api/workflow/{thread_id}/resume",
        json={"decision": "approve", "payload_hash": old["payload_hash"]},
    )
    assert stale.status_code == 200
    assert stale.json()["status"] == "awaiting_approval"
    assert stale.json()["interrupts"][0]["payload_hash"] == new["payload_hash"]

    final = client.post(
        f"/api/workflow/{thread_id}/resume",
        json={"decision": "approve", "payload_hash": new["payload_hash"]},
    )
    assert final.status_code == 200, final.text
    assert final.json()["status"] == "approved_mock"


def test_workflow_can_be_rejected():
    pending = _start()
    response = client.post(
        f"/api/workflow/{pending['thread_id']}/resume",
        json={"decision": "reject"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_workflow_checkpoint_stores_redacted_request():
    access = _save_sample()
    pending = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Ask jane@example.com about a shared task board",
                "audience": "Small teams",
                "offer": "Request a walkthrough",
                "channels": ["Instagram"],
                **access,
            }
        },
    )
    assert pending.status_code == 200
    thread_id = pending.json()["thread_id"]
    stored = client.get(f"/api/workflow/{thread_id}").json()
    assert "jane@example.com" not in stored["request"]["objective"]
    assert "[EMAIL_REDACTED]" in stored["request"]["objective"]


def test_workflow_runs_one_deterministic_correction_pass():
    sample = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    sample["company_profile"]["usp"] = "100% saving guaranteed"
    sample["source_text"] += "\n100% saving guaranteed."
    access = {"workflow_session_id": str(uuid4())}
    saved = client.post("/api/knowledge", json={**sample, **access})
    assert saved.status_code == 200
    result = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the product",
                "audience": "Small teams",
                "offer": "Request a walkthrough",
                "channels": ["Instagram"],
                **access,
                "knowledge_token": saved.json()["knowledge_token"],
            }
        },
    ).json()
    assert any(event["node"] == "self_correction" for event in result["events"])
    assert result["retries"] == 1
    assert result["review"]["passed"] is True


def test_workflow_design_routes_are_distinct():
    fixed = _start("fixed")
    single = _start("single")
    team = _start("team")
    fixed_nodes = {item["node"] for item in fixed["events"]}
    single_nodes = {item["node"] for item in single["events"]}
    team_nodes = {item["node"] for item in team["events"]}
    assert "strategy_specialist" not in fixed_nodes
    assert "single_agent" in single_nodes and "strategy_specialist" not in single_nodes
    assert {"strategy_specialist", "content_specialist", "lead_specialist"} <= team_nodes


def test_unsupported_requested_certification_triggers_audited_replan():
    access = _save_sample()
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board and say it is ISO 27001 certified",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "design": "fixed",
                **access,
            }
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "awaiting_approval"
    assert result["replan"]["triggered"] is True
    assert result["replan"]["conflicts"] == ["unverified certification"]
    assert result["replan"]["original_objective"].endswith("ISO 27001 certified")
    assert "ISO 27001" not in result["replan"]["revised_objective"]
    assert any(event["node"] == "replan" for event in result["events"])
    assert result["interrupts"][0]["payload"]["campaign_summary"]["objective"] == result["replan"]["revised_objective"]


def test_negated_unsupported_claim_does_not_trigger_replan():
    access = _save_sample()
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the product without claiming ISO certification",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "design": "fixed",
                **access,
            }
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["replan"]["triggered"] is False


def test_replan_does_not_reuse_an_unsupported_price_as_the_new_offer():
    sample = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    sample["company_profile"]["offer_price"] = "50% off today"
    access = {"workflow_session_id": str(uuid4())}
    saved = client.post("/api/knowledge", json={**sample, **access})
    assert saved.status_code == 200
    access["knowledge_token"] = saved.json()["knowledge_token"]
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Advertise the price as 50% off",
                "audience": "Small project teams",
                "offer": "50% off today",
                "channels": ["Instagram"],
                "design": "fixed",
                **access,
            }
        },
    )

    assert response.status_code == 200, response.text
    assert "unsupported price or discount" in response.json()["replan"]["conflicts"]
    assert response.json()["replan"]["revised_offer"] == "Learn more"


def test_replan_detects_unverified_claims_even_without_profile_restriction_wording():
    from marketmind.experiments import sample_company
    from marketmind.workflow import _request_conflicts

    company = sample_company("amul")
    request = {
        "objective": "Prepare a campaign for Amul and include that it is ISO 27001 certified",
        "offer": "",
    }

    conflicts = _request_conflicts(
        request,
        [{"chunk_id": "source_text:1", "source_type": "source_text", "text": company["source_text"]}],
    )

    assert conflicts == ["unverified certification"]


def test_replan_detects_discount_when_percentage_precedes_the_word_discount():
    from marketmind.workflow import _request_conflicts

    conflicts = _request_conflicts(
        {"objective": "Offer a 50% discount this week", "offer": ""},
        [{"chunk_id": "source_text:1", "source_type": "source_text", "text": "No prices or discounts are supplied."}],
    )

    assert conflicts == ["unsupported price or discount"]


def test_replan_does_not_trigger_when_requested_price_is_explicitly_supported():
    from marketmind.workflow import _request_conflicts

    conflicts = _request_conflicts(
        {"objective": "State the current price is $499", "offer": ""},
        [
            {
                "chunk_id": "source_text:1",
                "source_type": "source_text",
                "text": "The current list price is $499.",
            }
        ],
    )

    assert conflicts == []


def test_short_term_history_is_trimmed_and_redacted_in_checkpoint():
    access = _save_sample()
    history = [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"Previous turn {index}"}
        for index in range(15)
    ]
    history[-1]["content"] = "My email is jane@example.com"
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "design": "fixed",
                "conversation_history": history,
                **access,
            }
        },
    )

    assert response.status_code == 200, response.text
    status = client.get(f"/api/workflow/{response.json()['thread_id']}").json()
    assert len(status["request"]["conversation_history"]) == 12
    assert status["request"]["conversation_history"][-1]["content"] == "My email is [EMAIL_REDACTED]"
    memory_event = next(event for event in response.json()["events"] if event["node"] == "short_term_memory")
    assert memory_event["provided_messages"] == 15
    assert memory_event["retained_messages"] == 12


def test_model_workflow_produces_cited_drafts(monkeypatch):
    access = _save_sample()
    calls = []

    def fake_chat(messages, *, json_mode):
        assert json_mode is True
        system = messages[0]["content"]
        context = json.loads(messages[1]["content"])
        source_id = next(item["chunk_id"] for item in context["evidence"] if "shared board" in item["text"])
        assert source_id in messages[1]["content"]
        assert "replace them and never return placeholder text" in system
        calls.append(system)
        if "careful marketing strategist" in system:
            return json.dumps(
                {
                    "angle": "Keep shared project details together.",
                    "audience_message": "A shared board can make task details easier to see.",
                    "claims": [{"claim": "Tasks, owners, due dates and status appear on one shared board.", "source_ids": [source_id]}],
                }
            )
        return json.dumps(
            {
                "drafts": [
                    {
                        "channel": "Instagram",
                        "text": "Keep tasks and owners together on one shared board.",
                        "claims": [{"claim": "Tasks, owners, due dates and status appear on one shared board.", "source_ids": [source_id]}],
                    }
                ]
            }
        )

    monkeypatch.setattr("marketmind.agents.chat", fake_chat)
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "use_llm": True,
                **access,
                **access,
            }
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["generation"]["status"] == "ai_generated"
    assert len(calls) == 2
    draft = result["interrupts"][0]["payload"]["drafts"]["instagram"]
    assert draft["claims"][0]["source_ids"][0] in {
        source["chunk_id"] for source in result["interrupts"][0]["payload"]["sources"]
    }


def test_strategy_specialist_react_searches_then_uses_the_observation(monkeypatch):
    from marketmind.agents import react_strategy_agent

    prompts = []
    turns = iter(
        [
            {"action": "search", "query": "customer request tracking"},
            {
                "action": "final",
                "angle": "Emphasize request tracking.",
                "audience_message": "The tool confirms customer request tracking.",
                "claims": [
                    {
                        "claim": "The tool confirms customer request tracking.",
                        "source_ids": ["supporting:1"],
                    }
                ],
            },
        ]
    )

    def fake_prompt(_key, context):
        prompts.append(context)
        return next(turns)

    def fake_tool(agent, _server, tool_name, arguments, *, prior_calls):
        assert agent == "research"
        assert tool_name == "search_company_knowledge"
        assert arguments["query"] == "customer request tracking"
        assert prior_calls == 2
        return (
            {
                "ok": True,
                "results": [
                    {
                        "chunk_id": "supporting:1",
                        "text": "The tool confirms customer request tracking.",
                    }
                ],
            },
            {"agent": agent, "tool": tool_name, "ok": True, "call_number": 3, "budget": 12},
        )

    monkeypatch.setattr("marketmind.agents._prompt", fake_prompt)
    monkeypatch.setattr("marketmind.agents.invoke_tool", fake_tool)
    result = react_strategy_agent(
        {"inputs": {"objective": "Promote the service"}, "evidence": []},
        use_llm=True,
        prior_tool_calls=2,
    )

    assert len(prompts) == 2
    assert prompts[1]["tool_observations"][0]["observation"][0]["chunk_id"] == "supporting:1"
    assert result.message.payload["claims"][0]["source_ids"] == ["supporting:1"]
    assert result.trace[0]["action"] == "search"
    assert result.evidence[0]["chunk_id"] == "supporting:1"
    assert result.tool_calls[0]["call_number"] == 3


def test_model_failure_is_not_reported_as_template_success(monkeypatch):
    access =     access = _save_sample()

    def fail_model(*_args, **_kwargs):
        raise RuntimeError("model unavailable")

    monkeypatch.setattr("marketmind.agents.chat", fail_model)
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "use_llm": True,
                **access,
                **access,
            }
        },
    )
    assert response.status_code == 502
    assert "model unavailable" in response.json()["detail"]


def _model_reply(source_id: str, *, strategy_claims, instagram_claims):
    def fake_chat(messages, *, json_mode):
        if "careful marketing strategist" in messages[0]["content"]:
            reply = {"angle": "One shared board.", "audience_message": "See owners and due dates together."}
            if strategy_claims is not None:
                reply["claims"] = strategy_claims
            return json.dumps(reply)
        return json.dumps(
            {
                "drafts": [
                    {"channel": "Instagram", "text": "One shared board.", "claims": instagram_claims}
                ]
            }
        )

    return fake_chat


def _model_campaign(access: dict) -> dict:
    return {
        "campaign": {
            "objective": "Introduce the shared task board",
            "audience": "Small project teams",
            "offer": "Request a guided walkthrough",
            "channels": ["Instagram"],
            "use_llm": True,
            **access,
        }
    }


def test_strategy_without_citations_is_dropped_not_fatal(monkeypatch):
    access = _save_sample()
    source_id = "profile:products"
    claim = {"claim": "Cedarline Board is a web-based task board."}
    cited = {"claim": "Cedarline Board is a web-based task board.", "source_ids": [source_id]}
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply(source_id, strategy_claims=[claim], instagram_claims=[cited]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign(access))
    assert response.status_code == 200, response.text
    assert response.json()["strategy"]["payload"]["claims"] == []


def test_ungrounded_draft_is_repaired_with_one_retry(monkeypatch):
    access = _save_sample()
    prompts = []
    valid = {"claim": "Cedarline Board is a web-based task board.", "source_ids": ["profile:products"]}
    answers = iter([[{"claim": "Cedarline Board is a web-based task board."}], [valid]])

    def fake_chat(messages, *, json_mode):
        if "careful marketing strategist" in messages[0]["content"]:
            return json.dumps({"angle": "One board.", "audience_message": "Shared view."})
        prompts.append(messages[1]["content"])
        return json.dumps(
            {"drafts": [{"channel": "Instagram", "text": "One shared board.", "claims": next(answers)}]}
        )

    monkeypatch.setattr("marketmind.agents.chat", fake_chat)
    response = client.post("/api/workflow/start", json=_model_campaign(access))
    assert response.status_code == 200, response.text
    assert len(prompts) == 2
    assert "previous_attempt_error" in prompts[1]
    assert "previous_attempt_error" not in prompts[0]


def test_persistently_ungrounded_draft_is_rejected(monkeypatch):
    access = _save_sample()
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply("x", strategy_claims=None, instagram_claims=[{"claim": "Unsupported."}]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign(access))
    assert response.status_code == 502


def test_claim_not_contained_in_its_cited_passage_is_rejected(monkeypatch):
    access = _save_sample()
    fabricated = {"claim": "Cedarline Board cuts planning time by 40%.", "source_ids": ["profile:products"]}
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply("profile:products", strategy_claims=[fabricated], instagram_claims=[fabricated]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign(access))
    assert response.status_code == 502
    assert "not supported by profile:products" in response.json()["detail"]


def test_template_drafts_follow_requested_channels_and_read_cleanly():
    result = _start("fixed")
    drafts = result["interrupts"][0]["payload"]["drafts"]
    assert list(drafts) == ["instagram"]
    text = drafts["instagram"]["text"]
    assert "for small project teams for" not in text.lower()
    assert "shared view of team work" not in text


def test_lessons_and_leads_work_after_the_guided_workflow():
    _start("fixed")
    feedback = client.post(
        "/api/feedback",
        json={"decision": "approved", "raw_input": "x", "corrected_meaning": "y", "lesson": "Prefer short sentences."},
    )
    assert feedback.status_code == 200, feedback.text
    lead = {"name": "Asha", "company": "Acme", "contact": "asha@acme.example", "requirement": "Task board"}
    prepared = client.post("/api/actions/prepare", json={"action_type": "write_lead", "payload": lead}).json()
    decided = client.post(
        "/api/actions/decide",
        json={"action_id": prepared["action_id"], "decision": "approve", "payload_hash": prepared["payload_hash"]},
    )
    assert decided.status_code == 200, decided.text
    status = client.get("/api/status").json()
    assert status["approved_lessons"] == 1 and status["leads"] == 1
