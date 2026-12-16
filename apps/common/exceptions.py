from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The record was modified by another user. Refresh and try again."
    default_code = "CONFLICT"


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    if isinstance(data, dict) and "error" in data:
        return response

    code = getattr(exc, "default_code", "ERROR")
    if isinstance(code, str):
        code = code.upper()
    else:
        code = "ERROR"

    if response.status_code == status.HTTP_400_BAD_REQUEST and isinstance(data, dict):
        response.data = {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Validation failed.",
                "fields": data,
            }
        }
    elif isinstance(data, dict) and "detail" in data:
        response.data = {
            "error": {
                "code": code,
                "message": str(data["detail"]),
            }
        }
    return response
