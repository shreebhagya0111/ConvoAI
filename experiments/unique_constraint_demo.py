
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import Base
from app.models import Conversation, IdempotencyRequest
from app.utils.idempotency import generate_request_hash


# Create a temporary database
engine = create_engine("sqlite:///:memory:")

Base.metadata.create_all(bind=engine)


with Session(engine) as db:

    # Create two conversations
    conversation_a = Conversation(
        customer_name="Test Customer A"
    )

    conversation_b = Conversation(
        customer_name="Test Customer B"
    )

    db.add_all([
        conversation_a,
        conversation_b
    ])

    db.commit()

    conversation_a_id = conversation_a.id
    conversation_b_id = conversation_b.id


    def insert_request(conversation_id, key):

        record = IdempotencyRequest(
            conversation_id=conversation_id,
            idempotency_key=key,
            request_hash=generate_request_hash(
                "Where is my order?"
            )
        )

        try:

            db.add(record)
            db.commit()

            print(
                f"SUCCESS: Conversation "
                f"{conversation_id}, Key {key}"
            )

        except IntegrityError:

            db.rollback()

            print(
                f"REJECTED: Conversation "
                f"{conversation_id}, Key {key}"
            )


    print("\n--- Test 1: New key ---")

    insert_request(conversation_a_id, "key-101")


    print("\n--- Test 2: Duplicate key ---")

    insert_request(conversation_a_id, "key-101")


    print("\n--- Test 3: Different key ---")

    insert_request(conversation_a_id, "key-102")


    print("\n--- Test 4: Different conversation ---")

    insert_request(conversation_b_id, "key-101")


    print("\n--- Final record count ---")

    print(db.query(IdempotencyRequest).count())


engine.dispose()
