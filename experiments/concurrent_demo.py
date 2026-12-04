
import asyncio
import time


async def process_customer(customer_name):
    print(f"{customer_name}: Request started")

    await asyncio.sleep(3)

    print(f"{customer_name}: Request completed")


async def main():
    start_time = time.perf_counter()

    await asyncio.gather(
        process_customer("Customer A"),
        process_customer("Customer B"),
        process_customer("Customer C")
    )

    end_time = time.perf_counter()

    print(f"Total execution time: {end_time - start_time:.2f} seconds")


asyncio.run(main())
