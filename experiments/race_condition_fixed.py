
import asyncio


balance = 1000
lock = asyncio.Lock()


async def withdraw(name, amount):
    global balance

    async with lock:

        print(f"{name}: Checking balance")

        current_balance = balance

        if current_balance >= amount:

            print(f"{name}: Withdrawal approved")

            await asyncio.sleep(1)

            balance = current_balance - amount

            print(f"{name}: Withdrawn Rs.{amount}")
            print(f"{name}: Remaining balance Rs.{balance}")

        else:
            print(f"{name}: Insufficient balance")


async def main():
    print(f"Initial balance: Rs.{balance}\n")

    await asyncio.gather(
        withdraw("Person A", 800),
        withdraw("Person B", 800)
    )

    print(f"\nFinal balance: Rs.{balance}")


asyncio.run(main())
