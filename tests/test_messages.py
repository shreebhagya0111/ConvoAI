
import pytest

import app.api.messages as messages_module


def test_send_message(
    client,
    conversation_id
):

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={
            "content": "Where is my order?"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["customer_message"]["content"] == (
        "Where is my order?"
    )

    assert data["customer_message"]["role"] == (
        "customer"
    )

    assert data["assistant_message"]["role"] == (
        "assistant"
    )

    assert data["assistant_message"]["intent"] == (
        "order_status"
    )

    assert data["assistant_message"]["content"] == (
        "Please provide your order ID."
    )


def test_get_messages(
    client,
    conversation_id
):

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={
            "content": "Hello"
        }
    )

    assert response.status_code == 201

    response = client.get(
        f"/conversations/{conversation_id}/messages"
    )

    assert response.status_code == 200

    messages = response.json()

    assert len(messages) == 2

    assert messages[0]["role"] == "customer"

    assert messages[1]["role"] == "assistant"


def test_empty_conversation(
    client,
    conversation_id
):

    response = client.get(
        f"/conversations/{conversation_id}/messages"
    )

    assert response.status_code == 200

    assert response.json() == []


def test_nonexistent_conversation(client):

    response = client.post(
        "/conversations/999999/messages",
        json={
            "content": "Hello"
        }
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"content": ""},
        {"content": "   "},
        {"content": "a" * 2001},
        {"content": {"message": "Hello"}},
        {}
    ]
)
def test_invalid_message(
    client,
    conversation_id,
    payload
):

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json=payload
    )

    assert response.status_code == 422


def test_ai_service_failure(
    client,
    conversation_id,
    monkeypatch
):

    async def failing_ai_response(
        content,
        history
    ):

        raise RuntimeError(
            "Simulated AI failure"
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        failing_ai_response
    )

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={
            "content": "Hello"
        }
    )

    assert response.status_code == 503

    history = client.get(
        f"/conversations/{conversation_id}/messages"
    )

    assert history.status_code == 200

    assert history.json() == []
