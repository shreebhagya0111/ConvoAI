
import asyncio
import time

from app.services.ai_service import generate_ai_response


async def main():

    start = time.perf_counter()

    response = await generate_ai_response(
        content="I want a refund",
        history=[]
    )

    print("Intent:", response.intent)

    print("Reply:", response.reply)

    print(
        f"Total time: {time.perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    asyncio.run(main())
