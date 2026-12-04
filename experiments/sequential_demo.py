
import time


def process_customer(customer_name):
    print(f"{customer_name}: Request started")

    time.sleep(3)

    print(f"{customer_name}: Request completed")


start_time = time.perf_counter()

process_customer("Customer A")
process_customer("Customer B")
process_customer("Customer C")

end_time = time.perf_counter()

print(f"Total execution time: {end_time - start_time:.2f} seconds")
