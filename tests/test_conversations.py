
def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200


def test_create_conversation(client):

    response = client.post(
        "/conversations",
        json={
            "customer_name": "Test Customer"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["customer_name"] == "Test Customer"

    assert data["status"] == "open"

    assert isinstance(data["id"], int)


def test_get_conversations(
    client,
    conversation_id
):

    response = client.get(
        "/conversations"
    )

    assert response.status_code == 200

    conversations = response.json()

    assert len(conversations) == 1

    assert conversations[0]["id"] == (
        conversation_id
    )


def test_empty_customer_name(client):

    response = client.post(
        "/conversations",
        json={
            "customer_name": ""
        }
    )

    assert response.status_code == 422


def test_whitespace_customer_name(client):

    response = client.post(
        "/conversations",
        json={
            "customer_name": "   "
        }
    )

    assert response.status_code == 422


def test_missing_customer_name(client):

    response = client.post(
        "/conversations",
        json={}
    )

    assert response.status_code == 422
