"""Describe the response envelope in the OpenAPI document."""

from typing import Any

ERROR_SCHEMA = {
    "type": "object",
    "required": ["success", "message", "data"],
    "properties": {
        "success": {"type": "boolean", "enum": [False]},
        "message": {"type": "string"},
        "data": {"type": "object"},
        "errors": {
            "description": "Validation messages, usually grouped by field.",
            "oneOf": [
                {"type": "object", "additionalProperties": True},
                {"type": "array", "items": {}},
            ],
        },
    },
}
METHODS = {"get", "post", "put", "patch", "delete"}


def add_envelope(result: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    """
    Wrap every documented response the way ``EnvelopeRenderer`` wraps the real one.

    Paginated components already describe the whole response and stay as they are.
    """
    schemas = result.setdefault("components", {}).setdefault("schemas", {})
    schemas["Error"] = ERROR_SCHEMA

    for path in result["paths"].values():
        for method, operation in path.items():
            if method not in METHODS:
                continue
            for response in operation["responses"].values():
                for media in response.get("content", {}).values():
                    media["schema"] = wrap(media.get("schema", {}), schemas)
            operation["responses"]["default"] = {
                "description": "Error",
                "content": {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/Error"}
                    }
                },
            }
    return result


def wrap(schema: dict[str, Any], schemas: dict[str, Any]) -> dict[str, Any]:
    name = schema.get("$ref", "").rpartition("/")[2]
    if "success" in schemas.get(name, {}).get("properties", {}):
        return schema
    return {
        "type": "object",
        "required": ["success", "message", "data"],
        "properties": {
            "success": {"type": "boolean", "enum": [True]},
            "message": {"type": "string"},
            "data": schema,
        },
    }
