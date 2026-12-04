
import hashlib


def generate_request_hash(content: str) -> str:

    encoded_content = content.encode("utf-8")

    request_hash = hashlib.sha256(
        encoded_content
    ).hexdigest()

    return request_hash
