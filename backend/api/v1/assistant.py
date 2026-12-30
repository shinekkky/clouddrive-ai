"""AI assistant endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.assistant import (
    AssistantMessageOut,
    AssistantQueryRequest,
    AssistantQueryResponse,
    CompareRequest,
    ConversationListResponse,
    MessageListResponse,
    SummaryRequest,
)
from backend.services import assistant_service, comparison_service, llm_service, summary_service

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/query", response_model=AssistantQueryResponse)
def query(
    request: AssistantQueryRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> AssistantQueryResponse:
    result = assistant_service.submit_question(db, user_id, request.conversation_id, request.query, request.file_ids)
    return AssistantQueryResponse(**result)


@router.get("/conversations", response_model=ConversationListResponse)
def conversations(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> ConversationListResponse:
    from backend.schemas.assistant import ConversationSummary

    items = assistant_service.list_conversations(db, user_id)
    return ConversationListResponse(items=[ConversationSummary(**i) for i in items])


@router.post("/conversations", response_model=dict)
def create_conversation(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    conv = assistant_service.create_conversation(db, user_id)
    return {"id": conv.id, "title": conv.title}


@router.get("/conversations/{conversation_id}/messages", response_model=MessageListResponse)
def messages(
    conversation_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> MessageListResponse:
    msgs = assistant_service.get_messages(db, user_id, conversation_id)
    return MessageListResponse(items=[AssistantMessageOut.model_validate(m) for m in msgs])


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> None:
    if not assistant_service.delete_conversation(db, user_id, conversation_id):
        raise HTTPException(404, "Conversation not found")


@router.post("/summary", response_model=dict)
def summary(req: SummaryRequest, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return summary_service.summarize_file(db, user_id, req.file_id)


@router.post("/compare", response_model=dict)
def compare(req: CompareRequest, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return comparison_service.compare_files(db, user_id, req.file_ids)


@router.get("/llm-status", response_model=dict)
def llm_status() -> dict:
    return llm_service.status()


@router.post("/citations/{citation_id}/click", response_model=dict)
def citation_click(
    citation_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> dict:
    from backend.models.assistant_extra import AssistantCitation
    from backend.services import event_service

    c = db.get(AssistantCitation, citation_id)
    if c is not None:
        c.clicked = True
        db.commit()
        event_service.record_event(db, user_id, "assistant.citation.clicked", {"citation_id": citation_id, "file_id": c.file_id})
    return {"status": "recorded"}
