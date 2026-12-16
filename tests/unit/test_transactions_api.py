import pytest


def test_create_transaction_returns_201(client, payload):
    response = client.post("/api/v1/transactions", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "CREATED"
    assert body["amount"] == "1499.90"
    assert body["customer"]["email"] == "jane.doe@example.com"
    assert body["card"]["last_four"] == "1111"
    assert len(body["transaction_id"]) == 36
    assert body["created_at"] == body["updated_at"]


def test_amount_is_normalized_to_two_decimals(client, payload):
    payload["amount"] = 250.5

    assert client.post("/api/v1/transactions", json=payload).json()["amount"] == "250.50"


def test_get_transaction_returns_created_one(client, payload):
    created = client.post("/api/v1/transactions", json=payload).json()

    response = client.get(f"/api/v1/transactions/{created['transaction_id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_transaction_returns_404(client):
    response = client.get("/api/v1/transactions/00000000-0000-4000-8000-000000000000")

    assert response.status_code == 404
    assert "was not found" in response.json()["detail"]


def test_get_with_invalid_id_returns_422(client):
    assert client.get("/api/v1/transactions/not-a-uuid").status_code == 422


def test_duplicate_order_returns_409(client, payload):
    assert client.post("/api/v1/transactions", json=payload).status_code == 201

    response = client.post("/api/v1/transactions", json=payload)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("amount",), "0"),
        (("amount",), "-10"),
        (("amount",), "10.999"),
        (("currency",), "mxn"),
        (("customer", "email"), "not-an-email"),
        (("customer", "ip_address"), "999.1.1.1"),
        (("customer", "country"), "MEX"),
        (("card", "bin"), "41"),
        (("card", "last_four"), "11a1"),
        (("card", "brand"), "DINERS"),
        (("card", "expiration_month"), 13),
    ],
)
def test_invalid_fields_return_422(client, payload, path, value):
    target = payload
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value

    response = client.post("/api/v1/transactions", json=payload)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][1:] == list(path)


def test_unknown_fields_are_rejected(client, payload):
    payload["card"]["card_number"] = "4111111111111111"

    assert client.post("/api/v1/transactions", json=payload).status_code == 422


def test_swagger_docs_are_available(client):
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/transactions" in paths
    assert "/api/v1/transactions/{transaction_id}" in paths
