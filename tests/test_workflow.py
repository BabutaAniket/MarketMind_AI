import json

import pytest
from fastapi.testclient import TestClient

from marketmind.api.app import app
from marketmind.settings import SAMPLE_FILE

client = TestClient(app)


@pytest.fixture(autouse=True)
def signed_in_user():
    response = client.post(
        "/api/auth/register",
        json={"email": "workflow@example.com", "password": "a-very-long-workflow-password"},
    )
    assert response.status_code == 200


def _save_sample() -> None:
    sample = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    assert client.post("/api/knowledge", json=sample).status_code == 200


def _start(design: str = "team") -> dict:
    _save_sample()
    response = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the shared task board",
                "audience": "Small project teams",
                "offer": "Request a guided walkthrough",
                "channels": ["Instagram"],
                "design": design,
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

    approved = client.post(
        f"/api/workflow/{pending['thread_id']}/resume",
        json={"decision": "approve", "payload_hash": approval["payload_hash"]},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved_mock"
    assert approved.json()["action"]["external_side_effect"] is False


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
    pending = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Ask jane@example.com about a shared task board",
                "audience": "Small teams",
                "offer": "Request a walkthrough",
                "channels": ["Instagram"],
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
    assert client.post("/api/knowledge", json=sample).status_code == 200
    result = client.post(
        "/api/workflow/start",
        json={
            "campaign": {
                "objective": "Introduce the product",
                "audience": "Small teams",
                "offer": "Request a walkthrough",
                "channels": ["Instagram"],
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


def test_model_workflow_produces_cited_drafts(monkeypatch):
    _save_sample()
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


def test_model_failure_is_not_reported_as_template_success(monkeypatch):
    _save_sample()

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


def _model_campaign() -> dict:
    return {
        "campaign": {
            "objective": "Introduce the shared task board",
            "audience": "Small project teams",
            "offer": "Request a guided walkthrough",
            "channels": ["Instagram"],
            "use_llm": True,
        }
    }


def test_strategy_without_citations_is_dropped_not_fatal(monkeypatch):
    _save_sample()
    source_id = "profile:products"
    claim = {"claim": "Cedarline Board is a web-based task board."}
    cited = {"claim": "Cedarline Board is a web-based task board.", "source_ids": [source_id]}
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply(source_id, strategy_claims=[claim], instagram_claims=[cited]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign())
    assert response.status_code == 200, response.text
    assert response.json()["strategy"]["payload"]["claims"] == []


def test_ungrounded_draft_is_repaired_with_one_retry(monkeypatch):
    _save_sample()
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
    response = client.post("/api/workflow/start", json=_model_campaign())
    assert response.status_code == 200, response.text
    assert len(prompts) == 2
    assert "previous_attempt_error" in prompts[1]
    assert "previous_attempt_error" not in prompts[0]


def test_persistently_ungrounded_draft_is_rejected(monkeypatch):
    _save_sample()
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply("x", strategy_claims=None, instagram_claims=[{"claim": "Unsupported."}]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign())
    assert response.status_code == 502


def test_claim_not_contained_in_its_cited_passage_is_rejected(monkeypatch):
    _save_sample()
    fabricated = {"claim": "Cedarline Board cuts planning time by 40%.", "source_ids": ["profile:products"]}
    monkeypatch.setattr(
        "marketmind.agents.chat",
        _model_reply("profile:products", strategy_claims=[fabricated], instagram_claims=[fabricated]),
    )
    response = client.post("/api/workflow/start", json=_model_campaign())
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

