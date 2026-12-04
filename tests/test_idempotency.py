
import app.api.messages as messages_module

from app.schemas import AIResponse


def test_same_key_same_content(
    client,
    conversation_id,
    monkeypatch
):

    ai_calls = 0

    async def counting_ai_response(
        content,
        history
    ):

        nonlocal ai_calls

        ai_calls += 1

        return AIResponse(
            intent="order_status",
            reply="Please provide your order ID."
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        counting_ai_response
    )

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    headers = {
        "Idempotency-Key": "test-key-101"
    }

    payload = {
        "content": "Where is my order?"
    }

    first = client.post(
        url,
        headers=headers,
        json=payload
    )

    second = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert first.status_code == 201

    assert second.status_code == 201

    assert first.json() == second.json()

    assert ai_calls == 1

    messages = client.get(url)

    assert len(messages.json()) == 2


def test_same_key_different_content(
    client,
    conversation_id
):

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    headers = {
        "Idempotency-Key": "test-key-102"
    }

    first = client.post(
        url,
        headers=headers,
        json={
            "content": "Where is my order?"
        }
    )

    second = client.post(
        url,
        headers=headers,
        json={
            "content": "Cancel my order"
        }
    )

    assert first.status_code == 201

    assert second.status_code == 409

    assert second.json()["detail"] == (
        "Idempotency key already used "
        "with different request content"
    )

    messages = client.get(url)

    assert len(messages.json()) == 2


def test_different_keys_same_content(
    client,
    conversation_id
):

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    payload = {
        "content": "Where is my order?"
    }

    first = client.post(
        url,
        headers={
            "Idempotency-Key": "key-one"
        },
        json=payload
    )

    second = client.post(
        url,
        headers={
            "Idempotency-Key": "key-two"
        },
        json=payload
    )

    assert first.status_code == 201

    assert second.status_code == 201

    assert (
        first.json()["customer_message"]["id"]
        !=
        second.json()["customer_message"]["id"]
    )

    messages = client.get(url)

    assert len(messages.json()) == 4


def test_without_idempotency_key(
    client,
    conversation_id
):

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    payload = {
        "content": "Hello"
    }

    first = client.post(
        url,
        json=payload
    )

    second = client.post(
        url,
        json=payload
    )

    assert first.status_code == 201

    assert second.status_code == 201

    messages = client.get(url)

    assert len(messages.json()) == 4


def test_blank_idempotency_key(
    client,
    conversation_id
):

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        headers={
            "Idempotency-Key": "   "
        },
        json={
            "content": "Hello"
        }
    )

    assert response.status_code == 400


def test_same_key_different_conversations(
    client,
    conversation_id
):

    new_conversation = client.post(
        "/conversations",
        json={
            "customer_name": "Second Customer"
        }
    )

    assert new_conversation.status_code == 201

    second_id = new_conversation.json()["id"]

    headers = {
        "Idempotency-Key": "shared-key"
    }

    payload = {
        "content": "Hello"
    }

    first = client.post(
        f"/conversations/{conversation_id}/messages",
        headers=headers,
        json=payload
    )

    second = client.post(
        f"/conversations/{second_id}/messages",
        headers=headers,
        json=payload
    )

    assert first.status_code == 201

    assert second.status_code == 201

    assert (
        first.json()["customer_message"]["id"]
        !=
        second.json()["customer_message"]["id"]
    )


def test_failed_request_can_be_retried(
    client,
    conversation_id,
    monkeypatch
):

    ai_calls = 0

    async def temporary_ai_failure(
        content,
        history
    ):

        nonlocal ai_calls

        ai_calls += 1

        if ai_calls == 1:

            raise RuntimeError(
                "Temporary AI failure"
            )

        return AIResponse(
            intent="order_status",
            reply="Please provide your order ID."
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        temporary_ai_failure
    )

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    headers = {
        "Idempotency-Key": "recovery-test-101"
    }

    payload = {
        "content": "Where is my order?"
    }

    # First request: AI fails
    first = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert first.status_code == 503

    # Verify no messages were saved
    history = client.get(url)

    assert history.status_code == 200
    assert history.json() == []

    # Second request: AI recovers
    second = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert second.status_code == 201

    # Third request: return cached response
    third = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert third.status_code == 201

    assert second.json() == third.json()

    # AI was called only twice
    assert ai_calls == 2

    # Only one successful message pair
    history = client.get(url)

    assert history.status_code == 200
    assert len(history.json()) == 2


def test_ai_timeout_recovery(
    client,
    conversation_id,
    monkeypatch
):

    async def timeout_ai_response(
        content,
        history
    ):

        raise TimeoutError(
            "AI request timed out"
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        timeout_ai_response
    )

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    response = client.post(
        url,
        headers={
            "Idempotency-Key": "timeout-test-101"
        },
        json={
            "content": "Hello"
        }
    )

    assert response.status_code == 503

    history = client.get(url)

    assert history.status_code == 200
    assert history.json() == []


def test_concurrent_retries_after_failure(
    client,
    conversation_id,
    monkeypatch
):

    import asyncio

    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock, Barrier

    ai_calls = 0
    counter_lock = Lock()

    async def temporary_ai_failure(
        content,
        history
    ):

        nonlocal ai_calls

        with counter_lock:

            ai_calls += 1
            current_call = ai_calls

        # First AI call deliberately fails
        if current_call == 1:

            raise RuntimeError(
                "Temporary AI failure"
            )

        # Simulate AI processing time
        await asyncio.sleep(1)

        return AIResponse(
            intent="order_status",
            reply="Please provide your order ID."
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        temporary_ai_failure
    )

    url = (
        f"/conversations/{conversation_id}/messages"
    )

    headers = {
        "Idempotency-Key": "concurrent-recovery-101"
    }

    payload = {
        "content": "Where is my order?"
    }

    # First request fails
    first = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert first.status_code == 503

    assert client.get(url).json() == []

    # Synchronize five retry requests
    barrier = Barrier(5)

    def send_retry():

        barrier.wait(timeout=10)

        return client.post(
            url,
            headers=headers,
            json=payload
        )

    # Send five concurrent retries
    with ThreadPoolExecutor(
        max_workers=5
    ) as executor:

        futures = [
            executor.submit(send_retry)
            for _ in range(5)
        ]

        responses = [
            future.result()
            for future in futures
        ]

    status_codes = [
        response.status_code
        for response in responses
    ]

    print("Retry status codes:", status_codes)
    print("Total AI calls:", ai_calls)

    # At least one successful response
    assert 201 in status_codes

    # Other requests must be conflicts
    # or successful cached responses
    assert all(
        code in (201, 409)
        for code in status_codes
    )

    # One failed AI call + one successful AI call
    assert ai_calls == 2

    # All successful responses must be identical
    successful_responses = [
        response.json()
        for response in responses
        if response.status_code == 201
    ]

    assert all(
        response == successful_responses[0]
        for response in successful_responses
    )

    # Verify cached response after completion
    cached = client.post(
        url,
        headers=headers,
        json=payload
    )

    assert cached.status_code == 201

    assert cached.json() == successful_responses[0]

    assert ai_calls == 2

    # Verify database records
    history = client.get(url)

    assert history.status_code == 200

    messages = history.json()

    assert len(messages) == 2

    assert messages[0]["role"] == "customer"

    assert messages[1]["role"] == "assistant"

