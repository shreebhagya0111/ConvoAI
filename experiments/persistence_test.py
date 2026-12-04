
import sys
import json
import uuid
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"

TEST_FILE = Path(__file__).with_name(
    "persistence_test_data.json"
)


def setup_test():

    with httpx.Client(timeout=60.0) as client:

        conversation = client.post(
            f"{BASE_URL}/conversations",
            json={
                "customer_name": "Persistence Test"
            }
        )

        conversation.raise_for_status()

        conversation_id = conversation.json()["id"]

        key = str(uuid.uuid4())

        content = "Where is my order?"

        response = client.post(
            f"{BASE_URL}/conversations/{conversation_id}/messages",
            headers={
                "Idempotency-Key": key
            },
            json={
                "content": content
            }
        )

        assert response.status_code == 201

        data = {
            "conversation_id": conversation_id,
            "key": key,
            "content": content,
            "original_response": response.json()
        }

        TEST_FILE.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

        print("Original request completed")
        print("Conversation ID:", conversation_id)
        print("Idempotency key:", key)

        print(
            "Customer message ID:",
            response.json()["customer_message"]["id"]
        )

        print(
            "Assistant message ID:",
            response.json()["assistant_message"]["id"]
        )

        print("\nTest data saved successfully.")
        print("Now restart Uvicorn.")


def verify_test():

    if not TEST_FILE.exists():

        raise FileNotFoundError(
            "Run setup before verification."
        )

    data = json.loads(
        TEST_FILE.read_text(encoding="utf-8")
    )

    conversation_id = data["conversation_id"]

    with httpx.Client(timeout=60.0) as client:

        response = client.post(
            f"{BASE_URL}/conversations/{conversation_id}/messages",
            headers={
                "Idempotency-Key": data["key"]
            },
            json={
                "content": data["content"]
            }
        )

        assert response.status_code == 201

        assert response.json() == (
            data["original_response"]
        ), "Cached response changed after restart"

        messages = client.get(
            f"{BASE_URL}/conversations/{conversation_id}/messages"
        )

        messages.raise_for_status()

        assert len(messages.json()) == 2, (
            "Duplicate messages created after restart"
        )

        print("HTTP status:", response.status_code)

        print(
            "Customer message ID:",
            response.json()["customer_message"]["id"]
        )

        print(
            "Assistant message ID:",
            response.json()["assistant_message"]["id"]
        )

        print("Total messages:", len(messages.json()))

        print(
            "\nPASS: Idempotency survived server restart"
        )


if __name__ == "__main__":

    if len(sys.argv) != 2:

        print(
            "Usage: python -m experiments.persistence_test "
            "setup|verify"
        )

    elif sys.argv[1] == "setup":

        setup_test()

    elif sys.argv[1] == "verify":

        verify_test()

    else:

        print("Invalid command. Use setup or verify.")
