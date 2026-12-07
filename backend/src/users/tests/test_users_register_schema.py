import pytest
from drf_spectacular.generators import SchemaGenerator


@pytest.fixture(scope="module")
def schema() -> dict:
    generator = SchemaGenerator(api_version="v1")  # type: ignore[no-untyped-call]
    generated = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    assert generated is not None
    return generated


def test_register_response_is_created_user(schema: dict) -> None:
    operation = schema["paths"]["/api/v1/users/register/"]["post"]

    assert "200" not in operation["responses"]
    response_ref = operation["responses"]["201"]["content"]["application/json"]["schema"]["$ref"]
    request_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]

    assert response_ref.endswith("/User")
    assert request_ref.endswith("/UserRegister")


def test_register_password_is_write_only(schema: dict) -> None:
    component = schema["components"]["schemas"]["UserRegister"]

    assert component["properties"]["password"]["writeOnly"] is True
