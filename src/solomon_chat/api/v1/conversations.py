from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from solomon_chat.api.dependencies import get_current_user
from solomon_chat.data.database import get_db
from solomon_chat.data.models import ConversationRecord
from solomon_chat.data.repositories.conversations import ConversationRepository
from solomon_chat.schemas.chat import ConversationCreate, ConversationResponse

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    conversation = ConversationRecord(
        id=str(uuid4()), owner_id=user.id, title=payload.title.strip()
    )
    return ConversationRepository(db).add(conversation)


@router.get("", response_model=list[ConversationResponse])
def list_conversations(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return ConversationRepository(db).list_for_user(user.id)


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    conversation = ConversationRepository(db).get_for_user(conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    repository = ConversationRepository(db)
    conversation = repository.get_for_user(conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    repository.delete(conversation)
