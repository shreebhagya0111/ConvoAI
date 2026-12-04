
import logging

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models import IdempotencyRequest, Message
from app.schemas import ChatResponse, MessageResponse, AIResponse


logger = logging.getLogger(__name__)


def claim_request(
    conversation_id: int,
    idempotency_key: str,
    request_hash: str
):

    with SessionLocal() as db:

        record = IdempotencyRequest(
            conversation_id=conversation_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            status="processing"
        )

        try:

            db.add(record)
            db.flush()

            record_id = record.id

            db.commit()

            logger.info(
                "New idempotency request claimed"
            )

            return record_id, None

        except IntegrityError:

            db.rollback()

            existing = (
                db.query(IdempotencyRequest)
                .filter(
                    IdempotencyRequest.conversation_id
                    == conversation_id,
                    IdempotencyRequest.idempotency_key
                    == idempotency_key
                )
                .first()
            )

            if existing is None:
                raise

            if existing.request_hash != request_hash:

                logger.warning(
                    "Idempotency request content mismatch"
                )

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Idempotency key already used "
                        "with different request content"
                    )
                )

            if existing.status == "completed":

                logger.info(
                    "Returning cached response"
                )

                return (
                    None,
                    ChatResponse.model_validate_json(
                        existing.response_json
                    )
                )

            if existing.status == "processing":

                logger.info(
                    "Duplicate request already processing"
                )

                raise HTTPException(
                    status_code=409,
                    detail="Request is already processing",
                    headers={"Retry-After": "2"}
                )

            if existing.status == "failed":

                existing_id = existing.id

                db.rollback()

                try:

                    result = db.execute(
                        update(IdempotencyRequest)
                        .where(
                            IdempotencyRequest.id
                            == existing_id,
                            IdempotencyRequest.status
                            == "failed",
                            IdempotencyRequest.request_hash
                            == request_hash
                        )
                        .values(
                            status="processing",
                            response_json=None
                        )
                    )

                    if result.rowcount == 1:

                        db.commit()

                        logger.info(
                            "Failed request reclaimed"
                        )

                        return existing_id, None

                    db.rollback()

                    latest = db.get(
                        IdempotencyRequest,
                        existing_id
                    )

                    if (
                        latest is not None
                        and latest.status == "completed"
                    ):

                        logger.info(
                            "Returning cached response "
                            "after concurrent retry"
                        )

                        return (
                            None,
                            ChatResponse.model_validate_json(
                                latest.response_json
                            )
                        )

                    logger.info(
                        "Concurrent retry already claimed"
                    )

                    raise HTTPException(
                        status_code=409,
                        detail="Request is already processing",
                        headers={"Retry-After": "2"}
                    )

                except Exception:

                    db.rollback()

                    raise

            logger.error(
                "Invalid idempotency request state"
            )

            raise HTTPException(
                status_code=500,
                detail="Invalid request state"
            )


def complete_request(
    request_id: int,
    conversation_id: int,
    content: str,
    ai_response: AIResponse
) -> ChatResponse:

    with SessionLocal() as db:

        try:

            record = db.get(
                IdempotencyRequest,
                request_id
            )

            if record is None:

                raise RuntimeError(
                    "Idempotency record not found"
                )

            if (
                record.status != "processing"
                or record.conversation_id != conversation_id
            ):

                raise RuntimeError(
                    "Invalid idempotency record"
                )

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

            record.response_json = response.model_dump_json()
            record.status = "completed"

            db.commit()

            logger.info(
                "Idempotency request completed"
            )

            return response

        except Exception as exc:

            db.rollback()

            logger.error(
                "Request completion failed: %s",
                type(exc).__name__
            )

            raise


def mark_request_failed(request_id: int):

    with SessionLocal() as db:

        try:

            record = db.get(
                IdempotencyRequest,
                request_id
            )

            if (
                record is not None
                and record.status == "processing"
            ):

                record.status = "failed"

                db.commit()

                logger.warning(
                    "Idempotency request marked failed"
                )

        except Exception as exc:

            db.rollback()

            logger.error(
                "Failed to update request status: %s",
                type(exc).__name__
            )

            raise
