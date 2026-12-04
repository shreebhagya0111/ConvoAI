
import asyncio
import time
import httpx


BASE_URL = "http://127.0.0.1:8000"


async def create_conversation(client, name):

    response = await client.post(
        f"{BASE_URL}/conversations",
        json={"customer_name": name}
    )

    response.raise_for_status()

    return response.json()["id"]


async def send_message(client, conversation_id, content):

    start = time.perf_counter()

    print(f"Started: {content}")

    response = await client.post(
        f"{BASE_URL}/conversations/{conversation_id}/messages",
        json={"content": content}
    )

    response.raise_for_status()

    result = response.json()

    elapsed = time.perf_counter() - start

    print(f"Completed: {content}")
    print(f"Intent: {result['assistant_message']['intent']}")
    print(f"Time: {elapsed:.2f} seconds")
    print("-" * 40)

    return result


async def main():

    async with httpx.AsyncClient(timeout=30.0) as client:

        conversation_a = await create_conversation(
            client, "Concurrency Test A"
        )

        conversation_b = await create_conversation(
            client, "Concurrency Test B"
        )

        conversation_c = await create_conversation(
            client, "Concurrency Test C"
        )

        start = time.perf_counter()

        results = await asyncio.gather(

            send_message(
                client,
                conversation_a,
                "I want a refund"
            ),

            send_message(
                client,
                conversation_b,
                "My payment failed"
            ),

            send_message(
                client,
                conversation_c,
                "Cancel my order"
            )
        )

        elapsed = time.perf_counter() - start

        print(f"Successful requests: {len(results)}")
        print(f"Total execution time: {elapsed:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())
