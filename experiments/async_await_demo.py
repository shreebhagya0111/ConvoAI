
import asyncio
import time


async def process_customer(name):
    print(f"{name}: Started")
    await asyncio.sleep(3)
    print(f"{name}: Completed")


async def main():
    start = time.perf_counter()

    await process_customer("Customer A")
    await process_customer("Customer B")
    await process_customer("Customer C")

    end = time.perf_counter()

    print(f"Total time: {end - start:.2f} seconds")


asyncio.run(main())
