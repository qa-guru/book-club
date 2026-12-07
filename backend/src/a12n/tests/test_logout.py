import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import User


@pytest.mark.django_db
def test_logout_responds_with_empty_body_and_blacklists_refresh_token() -> None:
    user = User.objects.create_user(username="carol", password="pass12345")  # noqa: S106
    refresh = RefreshToken.for_user(user)
    client = APIClient()

    response = client.post("/api/v1/auth/logout/", {"refresh": str(refresh)}, format="json")

    assert response.status_code == 200
    assert response.json() == {}

    retry = client.post("/api/v1/auth/token/refresh/", {"refresh": str(refresh)}, format="json")
    assert retry.status_code == 401
