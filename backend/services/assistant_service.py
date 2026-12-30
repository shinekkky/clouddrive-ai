"""Assistant conversation management + Q&A orchestration."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.assistant import AssistantConversation, AssistantMessage
from backend.services import answer_service, event_service


def create_conversation(db: Session, user_id: str, title: str | None = None) -> AssistantConversation:
    conv = AssistantConversation(id=new_id("conv_"), user_id=user_id, title=title or "新对话")
    db.add(conv)
    db.commit()
    event_service.record_event(db, user_id, "assistant.conversation.created", {"conversation_id": conv.id})
    return conv


def list_conversations(db: Session, user_id: str) -> list[dict]:
    rows = db.execute(
        select(AssistantConversation, func.count(AssistantMessage.id))
        .outerjoin(AssistantMessage, AssistantMessage.conversation_id == AssistantConversation.id)
        .where(AssistantConversation.user_id == user_id, ~AssistantConversation.id.like("eval_%"))
        .group_by(AssistantConversation.id)
        .order_by(AssistantConversation.updated_at.desc())
    ).all()
    return [
        {"id": c.id, "title": c.title, "message_count": n, "created_at": c.created_at, "updated_at": c.updated_at}
        for c, n in rows
    ]


def get_messages(db: Session, user_id: str, conversation_id: str) -> list[AssistantMessage]:
    conv = db.get(AssistantConversation, conversation_id)
    if conv is None or conv.user_id != user_id:
        return []
    return list(
        db.scalars(
            select(AssistantMessage).where(AssistantMessage.conversation_id == conversation_id).order_by(AssistantMessage.created_at)
        ).all()
    )


def delete_conversation(db: Session, user_id: str, conversation_id: str) -> bool:
    conv = db.get(AssistantConversation, conversation_id)
    if conv is None or conv.user_id != user_id:
        return False
    db.delete(conv)  # cascades messages + citations via relationships
    db.commit()
    return True


def submit_question(db: Session, user_id: str, conversation_id: str | None, query: str, file_ids: list[str] | None) -> dict:
    if conversation_id is None:
        conv = create_conversation(db, user_id, query[:30] or "新对话")
        conversation_id = conv.id
    else:
        conv = db.get(AssistantConversation, conversation_id)
        if conv is None or conv.user_id != user_id:
            return {"status": "not_found"}

    # Store the user's message.
    user_msg = AssistantMessage(id=new_id("m_"), conversation_id=conversation_id, role="user", content=query)
    db.add(user_msg)
    db.commit()
    conv.updated_at = user_msg.created_at
    db.commit()

    event_service.record_event(db, user_id, "assistant.question.submitted", {"conversation_id": conversation_id})
    result = answer_service.answer(db, user_id, conversation_id, query, file_ids)
    result["conversation_id"] = conversation_id
    return result
