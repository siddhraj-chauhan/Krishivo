from typing import TypeVar

T = TypeVar("T")
E = TypeVar("E")

class Result[T, E]:
    """Result pattern representation for operations.

    Purpose:
        Replaces standard exceptions for expected business errors (e.g.,
        validation failures, not found, business rule violations) by
        returning an explicit success or failure state. This leads to
        self-documenting code and forces handling of both outcomes.

    Responsibilities:
        - Maintain absolute consistency: a Result is either success or failure.
        - Enforce that a successful result does not contain an error.
        - Enforce that a failed result contains an error and no value.
        - Raise ValueError if code attempts to read value from a failure
          or error from a success.

    Usage Rules:
        - Construct success results using `Result.success(value)`.
        - Construct failure results using `Result.failure(error)`.
        - Check `result.is_success` or `result.is_failure` before retrieving
          `result.value` or `result.error`.
    """
    def __init__(
        self,
        is_success: bool,
        value: T | None = None,
        error: E | None = None,
    ):
        if is_success and error is not None:
            raise ValueError("A successful Result cannot have an error.")
        if not is_success and value is not None:
            raise ValueError("A failed Result cannot have a value.")
        if not is_success and error is None:
            raise ValueError("A failed Result must have an error.")

        self.is_success = is_success
        self.is_failure = not is_success
        self._value = value
        self._error = error

    @property
    def value(self) -> T:
        if self.is_failure:
            raise ValueError("Cannot access value of a failed Result.")
        return self._value  # type: ignore

    @property
    def error(self) -> E:
        if self.is_success:
            raise ValueError("Cannot access error of a successful Result.")
        return self._error  # type: ignore

    @classmethod
    def success(cls, value: T) -> "Result[T, E]":
        return cls(is_success=True, value=value)

    @classmethod
    def failure(cls, error: E) -> "Result[T, E]":
        return cls(is_success=False, error=error)
