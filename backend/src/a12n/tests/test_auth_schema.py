import pytest
from drf_spectacular.generators import SchemaGenerator


@pytest.fixture(scope="module")
def schema() -> dict:
    generator = SchemaGenerator(api_version="v1")  # type: ignore[no-untyped-call]
    generated = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    assert generated is not None
    return generated


def test_token_obtain_request_and_response_schemas_are_distinct(schema: dict) -> None:
    operation = schema["paths"]["/api/v1/auth/token/"]["post"]
    request_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]

    assert request_ref != response_ref

    request_name = request_ref.rsplit("/", 1)[-1]
    response_name = response_ref.rsplit("/", 1)[-1]
    request_schema = schema["components"]["schemas"][request_name]
    response_schema = schema["components"]["schemas"][response_name]

    assert request_name == "TokenObtainPairWithProperMessage"
    assert response_name == "TokenObtainPairResponse"
    assert set(request_schema["properties"]) == {"username", "password"}
    assert set(response_schema["properties"]) == {"access", "refresh"}
    assert set(response_schema["required"]) == {"access", "refresh"}


def test_token_blacklist_response_is_an_empty_object(schema: dict) -> None:
    operation = schema["paths"]["/api/v1/auth/logout/"]["post"]

    response_schema = operation["responses"]["200"]["content"]["application/json"]["schema"]

    assert response_schema["type"] == "object"
    assert not response_schema.get("properties")
    assert response_schema.get("required", []) == []
