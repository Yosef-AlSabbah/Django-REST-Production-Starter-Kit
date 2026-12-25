from typing import Any

from drf_standardized_responses.renderers import StandardResponseRenderer


class EnvelopeRenderer(StandardResponseRenderer):
    """Standard envelope that leaves responses without content empty."""

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: dict[str, Any] | None = None,
    ) -> bytes:
        response = (renderer_context or {}).get("response")
        # RFC 9110 forbids a body on 204 responses.
        if response is not None and response.status_code == 204:
            return b""
        return super().render(data, accepted_media_type, renderer_context)
