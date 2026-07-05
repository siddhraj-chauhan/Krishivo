"""Reusable system-wide error codes and error definitions.

Enables consistent domain and infrastructure error classification.
"""
from enum import StrEnum


class ErrorCode(StrEnum):
    """Standardized error codes for application-wide consistency."""
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    VALIDATION_ERROR = "validation_error"
    INTERNAL_SERVER_ERROR = "internal_server_error"
    INFRASTRUCTURE_ERROR = "infrastructure_error"


__all__ = [
    "ErrorCode",
]
