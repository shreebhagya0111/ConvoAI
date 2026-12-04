
from app.utils.idempotency import generate_request_hash


message_a = "Where is my order?"
message_b = "Where is my order?"
message_c = "Cancel my order"


hash_a = generate_request_hash(message_a)
hash_b = generate_request_hash(message_b)
hash_c = generate_request_hash(message_c)


print("Message A:", message_a)
print("Hash A:", hash_a)

print("\nMessage B:", message_b)
print("Hash B:", hash_b)

print("\nMessage C:", message_c)
print("Hash C:", hash_c)


print("\nA and B match:", hash_a == hash_b)
print("A and C match:", hash_a == hash_c)

print("Hash length:", len(hash_a))
