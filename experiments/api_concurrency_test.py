
import asyncio
import httpx
import time


BASE_URL = "http://127.0.0.1:8000"
TOTAL_REQUESTS = 5


async def create_conversation(client, customer_number):
    response = await client.post(
        f"{BASE_URL}/conversations",
        json={
            "customer_name": f"Concurrency Test {customer_number}"
        }
    )

    response.raise_for_status()

    return response.json()["id"]


async def send_message(client, conversation_id, customer_number):
    start = time.perf_counter()

    try:
        response = await client.post(
            f"{BASE_URL}/conversations/{conversation_id}/messages",
            json={
                "content": f"Where is my order? Test {customer_number}"
            }
        )

        elapsed = time.perf_counter() - start

        print(
            f"Customer {customer_number} | "
            f"Conversation {conversation_id} | "
            f"Status: {response.status_code} | "
            f"Time: {elapsed:.2f}s"
        )

        return response.status_code == 201

    except httpx.RequestError as error:
        print(f"Customer {customer_number}: {error}")
        return False


async def main():
    async with httpx.AsyncClient(timeout=30.0) as client:

        conversation_ids = []

        print("Creating test conversations...\n")

        for number in range(1, TOTAL_REQUESTS + 1):
            conversation_id = await create_conversation(
                client, number
            )

            conversation_ids.append(conversation_id)

        print(f"Created conversations: {conversation_ids}")

        print(f"\nSending {TOTAL_REQUESTS} concurrent requests...\n")

        start = time.perf_counter()

        tasks = [
            send_message(client, conversation_id, number)
            for number, conversation_id in enumerate(
                conversation_ids, start=1
            )
        ]

        results = await asyncio.gather(*tasks)

        elapsed = time.perf_counter() - start

        successful = sum(results)
        failed = TOTAL_REQUESTS - successful

        print("\n========== TEST RESULTS ==========")
        print(f"Total requests: {TOTAL_REQUESTS}")
        print(f"Successful requests: {successful}")
        print(f"Failed requests: {failed}")
        print(f"Total execution time: {elapsed:.2f}s")
        print(f"Throughput: {successful / elapsed:.2f} requests/sec")
        print("==================================")


asyncio.run(main())
