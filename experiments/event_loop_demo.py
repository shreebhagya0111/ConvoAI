
import asyncio
import time


async def process_customer(name, delay):
    print(f"{name}: Request started")

    await asyncio.sleep(delay)

    print(f"{name}: AI response received")

    return f"{name}: Completed"


async def main():
    start = time.perf_counter()

    task_a = asyncio.create_task(
        process_customer("Customer A", 2)
    )

    task_b = asyncio.create_task(
        process_customer("Customer B", 5)
    )

    task_c = asyncio.create_task(
        process_customer("Customer C", 3)
    )

    print("All tasks have been scheduled")

    results = await asyncio.gather(
        task_a, task_b, task_c
    )

    print("\nFinal results:")

    for result in results:
        print(result)

    end = time.perf_counter()

    print(f"\nTotal time: {end - start:.2f} seconds")


asyncio.run(main())
