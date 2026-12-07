import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_register_responds_with_created_user_and_no_password() -> None:
    client = APIClient()

    response = client.post("/api/v1/users/register/", {"username": "bob", "password": "pass12345"}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "bob"
    assert body["id"]
    assert {"firstName", "lastName", "email", "remoteAddr"} <= set(body)
    assert "password" not in body
