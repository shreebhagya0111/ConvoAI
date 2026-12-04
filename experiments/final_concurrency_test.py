
import asyncio
import time
import uuid
from collections import Counter

import httpx


BASE_URL = "http://127.0.0.1:8000"


async def create_conversation(client, name):

    response = await client.post(
        f"{BASE_URL}/conversations",
        json={"customer_name": name}
    )

    response.raise_for_status()

    return response.json()["id"]


async def send_message(
    client,
    conversation_id,
    key,
    content,
    request_number
):

    start = time.perf_counter()

    response = await client.post(
        f"{BASE_URL}/conversations/{conversation_id}/messages",
        headers={"Idempotency-Key": key},
        json={"content": content}
    )

    elapsed = time.perf_counter() - start

    print(
        f"Request {request_number:02d} | "
        f"Status: {response.status_code} | "
        f"Time: {elapsed:.3f}s"
    )

    return response


async def get_messages(client, conversation_id):

    response = await client.get(
        f"{BASE_URL}/conversations/{conversation_id}/messages"
    )

    response.raise_for_status()

    return response.json()


async def test_duplicate_requests(client, count):

    print("\n" + "=" * 60)
    print(f"TEST: {count} CONCURRENT DUPLICATE REQUESTS")
    print("=" * 60)

    conversation_id = await create_conversation(
        client,
        f"Duplicate Test {count}"
    )

    key = str(uuid.uuid4())

    content = "Where is my order?"

    print("Conversation ID:", conversation_id)
    print("Idempotency key:", key)

    start = time.perf_counter()

    tasks = [
        send_message(
            client,
            conversation_id,
            key,
            content,
            i + 1
        )
        for i in range(count)
    ]

    responses = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - start

    statuses = Counter(
        response.status_code
        for response in responses
    )

    print("\nStatus distribution:", dict(statuses))
    print(f"Total execution time: {elapsed:.3f}s")

    messages = await get_messages(
        client,
        conversation_id
    )

    print("Total message records:", len(messages))

    successful = [
        response.json()
        for response in responses
        if response.status_code == 201
    ]

    assert len(successful) >= 1, (
        "No successful request"
    )

    assert all(
        response.status_code in (201, 409)
        for response in responses
    ), "Unexpected HTTP status"

    for response in responses:

        if response.status_code == 409:

            assert response.json()["detail"] == (
                "Request is already processing"
            )

    assert len(messages) == 2, (
        "Duplicate messages detected"
    )

    assert Counter(
        message["role"] for message in messages
    ) == {"customer": 1, "assistant": 1}

    original_response = successful[0]

    assert all(
        result == original_response
        for result in successful
    ), "Successful responses do not match"

    print("\nTesting cached response...")

    retry = await send_message(
        client,
        conversation_id,
        key,
        content,
        count + 1
    )

    assert retry.status_code == 201

    assert retry.json() == original_response, (
        "Cached response does not match"
    )

    messages_after_retry = await get_messages(
        client,
        conversation_id
    )

    assert len(messages_after_retry) == 2, (
        "Retry created duplicate messages"
    )

    print("Cached response verified")
    print("PASS: Duplicate protection successful")


async def test_different_keys(client, count=5):

    print("\n" + "=" * 60)
    print(f"TEST: {count} REQUESTS WITH DIFFERENT KEYS")
    print("=" * 60)

    conversation_id = await create_conversation(
        client,
        "Different Keys Test"
    )

    print("Conversation ID:", conversation_id)

    start = time.perf_counter()

    tasks = [
        send_message(
            client,
            conversation_id,
            str(uuid.uuid4()),
            "Where is my order?",
            i + 1
        )
        for i in range(count)
    ]

    responses = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - start

    statuses = Counter(
        response.status_code
        for response in responses
    )

    messages = await get_messages(
        client,
        conversation_id
    )

    print("\nStatus distribution:", dict(statuses))
    print(f"Total execution time: {elapsed:.3f}s")
    print("Total message records:", len(messages))

    assert all(
        response.status_code == 201
        for response in responses
    ), "Some independent requests failed"

    assert len(messages) == count * 2, (
        "Incorrect message count"
    )

    assert Counter(
        message["role"] for message in messages
    ) == {
        "customer": count,
        "assistant": count
    }

    print("PASS: Independent requests processed")


async def test_conflicting_content(client):

    print("\n" + "=" * 60)
    print("TEST: SAME KEY WITH DIFFERENT CONTENT")
    print("=" * 60)

    conversation_id = await create_conversation(
        client,
        "Conflicting Content Test"
    )

    key = str(uuid.uuid4())

    print("Conversation ID:", conversation_id)

    responses = await asyncio.gather(
        send_message(
            client,
            conversation_id,
            key,
            "Where is my order?",
            1
        ),
        send_message(
            client,
            conversation_id,
            key,
            "Cancel my order",
            2
        )
    )

    statuses = Counter(
        response.status_code
        for response in responses
    )

    print("\nStatus distribution:", dict(statuses))

    assert statuses == Counter({
        201: 1,
        409: 1
    }), "Unexpected conflict result"

    for response in responses:

        if response.status_code == 409:

            print(
                "Conflict response:",
                response.json()
            )

            assert response.json()["detail"] == (
                "Idempotency key already used "
                "with different request content"
            )

        else:

            print(
                "Winning message:",
                response.json()["customer_message"]["content"]
            )

    messages = await get_messages(
        client,
        conversation_id
    )

    assert len(messages) == 2, (
        "Conflicting request created messages"
    )

    print("Total message records:", len(messages))
    print("PASS: Conflicting content rejected")


async def main():

    limits = httpx.Limits(
        max_connections=50,
        max_keepalive_connections=20
    )

    async with httpx.AsyncClient(
        timeout=60.0,
        limits=limits
    ) as client:

        await test_duplicate_requests(client, 5)

        await test_duplicate_requests(client, 10)

        await test_duplicate_requests(client, 20)

        await test_different_keys(client, 5)

        await test_conflicting_content(client)

    print("\n" + "=" * 60)
    print("ALL CONCURRENCY TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
