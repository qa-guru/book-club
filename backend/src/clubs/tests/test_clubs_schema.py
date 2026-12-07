import pytest
from drf_spectacular.generators import SchemaGenerator


@pytest.fixture(scope="module")
def schema() -> dict:
    generator = SchemaGenerator(api_version="v1")  # type: ignore[no-untyped-call]
    generated = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    assert generated is not None
    return generated


@pytest.mark.parametrize("component_name", ["Club", "BookReview"])
def test_modified_is_nullable_but_not_required(schema: dict, component_name: str) -> None:
    component = schema["components"]["schemas"][component_name]

    assert component["properties"]["modified"]["nullable"] is True
    assert "modified" not in component.get("required", [])
