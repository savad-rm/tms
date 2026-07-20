import uuid

from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    correlation_id = context["request"].headers.get("X-Correlation-ID", str(uuid.uuid4()))
    details = response.data
    response.data = {
        "code": getattr(exc, "default_code", "request_error"),
        "message": "The request could not be completed.",
        "details": details,
        "correlationId": correlation_id,
    }
    response["X-Correlation-ID"] = correlation_id
    return response
