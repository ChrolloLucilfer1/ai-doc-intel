from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.db.models import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.cache import check_rate_limit
from app.services.rag import answer_question

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, current_user: User = Depends(get_current_user)):
    if not check_rate_limit(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded, try again shortly",
        )

    result = answer_question(
        owner_id=current_user.id,
        question=payload.question,
        document_id=payload.document_id,
    )
    return result
