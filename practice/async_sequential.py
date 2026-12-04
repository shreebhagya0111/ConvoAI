
import asyncio
import time


async def process_customer(name):

    print(f"{name}: Request started")

    await asyncio.sleep(3)

    print(f"{name}: Response received")


async def main():

    start = time.perf_counter()

    await process_customer("Customer A")
    await process_customer("Customer B")
    await process_customer("Customer C")

    print(f"Total time: {time.perf_counter() - start:.2f} seconds")


asyncio.run(main())
