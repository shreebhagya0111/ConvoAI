
import asyncio
import time


async def process_customer(name, delay):

    print(f"{name}: Request started")

    await asyncio.sleep(delay)

    print(f"{name}: Response received")


async def main():

    start_time = time.perf_counter()

    await asyncio.gather(
        process_customer("Customer A", 2),
        process_customer("Customer B", 5),
        process_customer("Customer C", 1)
    )

    end_time = time.perf_counter()

    print(f"Total time: {end_time - start_time:.2f} seconds")


asyncio.run(main())
