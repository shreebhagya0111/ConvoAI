
import time


def process_customer(name):

    print(f"{name}: Request started")

    time.sleep(3)

    print(f"{name}: Response received")


start_time = time.perf_counter()

process_customer("Customer A")
process_customer("Customer B")
process_customer("Customer C")

end_time = time.perf_counter()

print(f"Total time: {end_time - start_time:.2f} seconds")
