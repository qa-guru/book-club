from typing import Any


def postprocess_nullable_modified_fields(*, result: dict[str, Any], generator: Any, request: Any, public: bool) -> dict[str, Any]:
    del generator, request, public

    for component in result.get("components", {}).get("schemas", {}).values():
        properties = component.get("properties", {})
        modified = properties.get("modified", {})
        if not modified.get("nullable"):
            continue

        required = component.get("required", [])
        if "modified" in required:
            required.remove("modified")
        if not required:
            component.pop("required", None)

    return result
