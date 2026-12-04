
import logging

from fastapi import APIRouter, Depends, HTTPException, status, Header
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Conversation, Message

from app.schemas import (
    MessageCreate,
    MessageResponse,
    ChatResponse,
    AIResponse
)

from app.services.ai_service import generate_ai_response

from app.utils.idempotency import generate_request_hash

from app.services.idempotency_service import (
    claim_request,
    complete_request,
    mark_request_failed
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/conversations",
    tags=["Messages"]
)


def load_history(conversation_id: int) -> list[dict]:

    with SessionLocal() as db:

        conversation = db.get(
            Conversation,
            conversation_id
        )

        if conversation is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        records = (
            db.query(Message)
            .filter(
                Message.conversation_id == conversation_id
            )
            .order_by(Message.id.desc())
            .limit(10)
            .all()
        )

        records.reverse()

        history = [
            {
                "role": (
                    "user"
                    if record.role == "customer"
                    else "assistant"
                ),
                "content": record.content
            }
            for record in records
        ]

        logger.debug(
            "Conversation history loaded"
        )

        return history


def save_messages(
    conversation_id: int,
    content: str,
    ai_response: AIResponse
) -> ChatResponse:

    with SessionLocal() as db:

        customer_message = Message(
            conversation_id=conversation_id,
            role="customer",
            content=content
        )

        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=ai_response.reply,
            intent=ai_response.intent
        )

        try:

            db.add_all([
                customer_message,
                assistant_message
            ])

            db.flush()

            db.refresh(customer_message)
            db.refresh(assistant_message)

            response = ChatResponse(
                customer_message=MessageResponse.model_validate(
                    customer_message
                ),
                assistant_message=MessageResponse.model_validate(
                    assistant_message
                )
            )

            db.commit()

            logger.info(
                "Messages saved successfully "
                "without idempotency key"
            )

            return response

        except Exception:

            db.rollback()

            raise


@router.post(
    "/{conversation_id}/messages",
    response_model=ChatResponse,
    status_code=status.HTTP_201_CREATED
)
async def send_message(
    conversation_id: int,
    request: MessageCreate,
    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128
    )
):

    request_id = None

    # Step 1: Validate the idempotency key
    if idempotency_key is not None:

        if not idempotency_key.strip():

            logger.warning(
                "Blank idempotency key rejected"
            )

            raise HTTPException(
                status_code=400,
                detail="Idempotency key cannot be blank"
            )

    # Step 2: Load history and validate conversation
    history = await run_in_threadpool(
        load_history,
        conversation_id
    )

    # Step 3: Claim the idempotency key
    if idempotency_key is not None:

        request_hash = generate_request_hash(
            request.content
        )

        request_id, cached_response = await run_in_threadpool(
            claim_request,
            conversation_id,
            idempotency_key,
            request_hash
        )

        # Step 4: Return cached response if available
        if cached_response is not None:

            return cached_response

    # Step 5: Generate AI response
    try:

        logger.info(
            "Generating AI response"
        )

        ai_response = await generate_ai_response(
            content=request.content,
            history=history
        )

    except Exception as exc:

        logger.error(
            "AI service failed: %s",
            type(exc).__name__
        )

        if request_id is not None:

            try:

                await run_in_threadpool(
                    mark_request_failed,
                    request_id
                )

            except Exception as mark_exc:

                logger.error(
                    "Could not mark request as failed: %s",
                    type(mark_exc).__name__
                )

        raise HTTPException(
            status_code=503,
            detail="AI service temporarily unavailable"
        ) from exc

    # Step 6: Save messages and response
    try:

        if request_id is not None:

            response = await run_in_threadpool(
                complete_request,
                request_id,
                conversation_id,
                request.content,
                ai_response
            )

            return response

        # Requests without an idempotency key
        return await run_in_threadpool(
            save_messages,
            conversation_id,
            request.content,
            ai_response
        )

    except Exception as exc:

        logger.error(
            "Failed to save messages: %s",
            type(exc).__name__
        )

        if request_id is not None:

            try:

                await run_in_threadpool(
                    mark_request_failed,
                    request_id
                )

            except Exception as mark_exc:

                logger.error(
                    "Could not mark request as failed: %s",
                    type(mark_exc).__name__
                )

        raise HTTPException(
            status_code=500,
            detail="Unable to save messages"
        ) from exc


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageResponse]
)
def get_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    conversation = db.get(
        Conversation,
        conversation_id
    )

    if conversation is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    messages = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation_id
        )
        .order_by(Message.id.asc())
        .all()
    )

    logger.debug(
        "Conversation messages retrieved"
    )

    return messages
