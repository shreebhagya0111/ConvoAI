
import asyncio
import time

from app.services.ai_service import generate_ai_response


async def main():

    start = time.perf_counter()

    responses = await asyncio.gather(

        generate_ai_response(
            content="Where is my order?",
            history=[]
        ),

        generate_ai_response(
            content="I want a refund",
            history=[]
        ),

        generate_ai_response(
            content="My payment failed",
            history=[]
        )

    )

    for response in responses:

        print("Intent:", response.intent)
        print("Reply:", response.reply)
        print("--------------------")

    print(
        f"Total time: {time.perf_counter() - start:.2f} seconds"
    )


if __name__ == "__main__":
    asyncio.run(main())
