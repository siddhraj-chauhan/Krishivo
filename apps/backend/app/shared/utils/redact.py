"""Utility function and class to redact sensitive fields from data structures."""

from typing import Any

DEFAULT_SENSITIVE_KEYS = {
    "password", "token", "secret", "api_key", "apikey", "authorization",
    "cookie", "access_key", "secret_key", "cert", "private_key",
    "db_password", "db_url", "redis_url", "pwd", "auth"
}


REDACTED_VALUE = "[REDACTED]"


class Redactor:
    """Utility to scrub sensitive keys from log payloads and data structures.

    Acts recursively on dictionaries and lists. Replaces matching key values
    with REDACTED_VALUE.
    """
    def __init__(self, sensitive_keys: list[str] | set[str] | None = None):
        fallback = (
            sensitive_keys
            if sensitive_keys is not None
            else DEFAULT_SENSITIVE_KEYS
        )
        self._sensitive_keys = {
            k.lower() for k in fallback
        }

    def redact(self, data: Any) -> Any:
        """Scrub matching key values from dictionaries or lists recursively.

        Args:
            data: The object payload to redact.

        Returns:
            The copy of the data structure with sensitive fields replaced.
        """
        if isinstance(data, dict):
            return {
                k: (
                    REDACTED_VALUE
                    if str(k).lower() in self._sensitive_keys
                    else self.redact(v)
                )
                for k, v in data.items()
            }
        if isinstance(data, list):
            return [self.redact(item) for item in data]
        return data


_default_redactor = Redactor()


def configure_redactor(sensitive_keys: list[str] | set[str]) -> None:
    """Updates the default redactor with custom sensitive keys."""
    global _default_redactor
    _default_redactor = Redactor(sensitive_keys)


def redact_sensitive_data(data: Any) -> Any:
    """Redact sensitive fields from the given payload."""
    return _default_redactor.redact(data)
