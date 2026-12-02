"""Typed request models for the API."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

DEFAULT_CHANNELS = ["Instagram", "Facebook", "WhatsApp", "Email"]


class KnowledgeSource(BaseModel):
    source_ref: str = Field(min_length=1, max_length=300)
    source_date: str = Field(default="", max_length=80)
    text: str = Field(min_length=1, max_length=40000)

    @field_validator("source_ref", "text")
    @classmethod
    def require_nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class KnowledgeInput(BaseModel):
    company_profile: dict[str, str] = Field(default_factory=dict)
    source_text: str = Field(default="", max_length=100000)
    sources: list[KnowledgeSource] = Field(default_factory=list, max_length=20)
    workflow_session_id: UUID | None = None


class KnowledgeSessionAccess(BaseModel):
    workflow_session_id: UUID | None = None
    knowledge_token: str = Field(default="", max_length=128)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class SearchRequest(KnowledgeSessionAccess):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)
    save: bool = False


class CampaignRequest(KnowledgeSessionAccess):
    objective: str
    audience: str
    offer: str
    channels: list[str] = Field(default_factory=lambda: list(DEFAULT_CHANNELS))
    tone: str = "Professional, clear, trustworthy"
    budget: str = "Small test budget"
    use_llm: bool = False
    design: Literal["fixed", "single", "team"] = "team"
    conversation_history: list[ConversationMessage] = Field(default_factory=list, max_length=32)


class WorkflowStart(BaseModel):
    campaign: CampaignRequest
    thread_id: str | None = None


class WorkflowResume(BaseModel):
    decision: Literal["approve", "edit", "reject"]
    payload_hash: str = ""
    edited_payload: dict[str, Any] | None = None
    reviewer: str = "human"


class DraftRequest(KnowledgeSessionAccess):
    campaign_goal: str = ""
    call_to_action: str = ""


class LeadInput(BaseModel):
    name: str = ""
    company: str = ""
    contact: str = ""
    location: str = ""
    requirement: str = ""
    timeline: str = ""


class ActionPrepare(BaseModel):
    action_type: Literal["publish_draft", "send_message", "write_lead", "save_note"]
    payload: dict[str, Any]


class ActionDecision(BaseModel):
    action_id: str
    decision: Literal["approve", "edit", "reject"]
    payload_hash: str = ""
    edited_payload: dict[str, Any] | None = None
    reviewer: str = "human"


class FeedbackInput(BaseModel):
    decision: Literal["approved", "rejected"]
    raw_input: str = ""
    corrected_meaning: str = ""
    lesson: str = ""


class UsabilityRecord(BaseModel):
    participant: str = ""
    manual_minutes: float = Field(default=0, ge=0)
    assisted_minutes: float = Field(default=0, ge=0)
    usefulness: int = Field(default=0, ge=0, le=5)
    clarity: int = Field(default=0, ge=0, le=5)
    evidence_support: int = Field(default=0, ge=0, le=5)
    completed_without_help: bool = False
    notes: str = ""
