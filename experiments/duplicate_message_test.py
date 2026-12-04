
import asyncio
import httpx
import time


BASE_URL = "http://127.0.0.1:8000"
TOTAL_REQUESTS = 5

MESSAGE = "I want a refund for my order."


async def send_duplicate(client, conversation_id, number):

    response = await client.post(
        f"{BASE_URL}/conversations/{conversation_id}/messages",
        json={"content": MESSAGE}
    )

    print(
        f"Request {number} | "
        f"Status: {response.status_code}"
    )

    return response.status_code == 201


async def main():

    async with httpx.AsyncClient(timeout=30.0) as client:

        # Create a single conversation
        response = await client.post(
            f"{BASE_URL}/conversations",
            json={"customer_name": "Duplicate Test"}
        )

        response.raise_for_status()

        conversation_id = response.json()["id"]

        print(f"Conversation ID: {conversation_id}")

        print(
            f"\nSending {TOTAL_REQUESTS} "
            "duplicate requests...\n"
        )

        start = time.perf_counter()

        results = await asyncio.gather(
            *[
                send_duplicate(client, conversation_id, number)
                for number in range(1, TOTAL_REQUESTS + 1)
            ]
        )

        elapsed = time.perf_counter() - start

        # Retrieve saved messages
        response = await client.get(
            f"{BASE_URL}/conversations/{conversation_id}/messages"
        )

        response.raise_for_status()

        messages = response.json()

        customer_messages = [
            message for message in messages
            if message["role"] == "customer"
        ]

        assistant_messages = [
            message for message in messages
            if message["role"] == "assistant"
        ]

        print("\n========== TEST RESULTS ==========")
        print(f"Conversation ID: {conversation_id}")
        print(f"Requests sent: {TOTAL_REQUESTS}")
        print(f"Successful requests: {sum(results)}")
        print(f"Failed requests: {TOTAL_REQUESTS - sum(results)}")
        print(f"Customer messages: {len(customer_messages)}")
        print(f"Assistant messages: {len(assistant_messages)}")
        print(f"Total stored messages: {len(messages)}")
        print(f"Execution time: {elapsed:.2f}s")
        print("==================================")


asyncio.run(main())
