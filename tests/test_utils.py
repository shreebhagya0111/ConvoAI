
from app.utils.idempotency import generate_request_hash


def test_same_content_same_hash():

    first_hash = generate_request_hash(
        "Where is my order?"
    )

    second_hash = generate_request_hash(
        "Where is my order?"
    )

    assert first_hash == second_hash


def test_different_content_different_hash():

    first_hash = generate_request_hash(
        "Where is my order?"
    )

    second_hash = generate_request_hash(
        "Cancel my order"
    )

    assert first_hash != second_hash


def test_hash_length():

    result = generate_request_hash(
        "Hello"
    )

    assert len(result) == 64


def test_hash_is_string():

    result = generate_request_hash(
        "Hello"
    )

    assert isinstance(result, str)
