"""Password Policy Domain Service."""

from app.core.config import get_settings


class PasswordPolicy:
    """Domain service that encapsulates password strength requirements."""

    @classmethod
    def validate(cls, raw_password: str) -> None:
        """Validates a raw password against the domain policy.

        Raises:
            ValueError: If the password fails any policy requirement.
        """
        settings = get_settings().security.password_policy

        if not raw_password:
            raise ValueError("Password cannot be empty.")

        if len(raw_password) < settings.min_length:
            raise ValueError(
                f"Password must be at least {settings.min_length} characters long."
            )

        if len(raw_password) > settings.max_length:
            msg = f"Password cannot exceed {settings.max_length} characters."
            raise ValueError(msg)

        if settings.require_uppercase and not any(c.isupper() for c in raw_password):
            raise ValueError("Password must contain at least one uppercase letter.")

        if settings.require_lowercase and not any(c.islower() for c in raw_password):
            raise ValueError("Password must contain at least one lowercase letter.")

        if settings.require_number and not any(c.isdigit() for c in raw_password):
            raise ValueError("Password must contain at least one number.")

        if settings.require_special and not any(not c.isalnum() for c in raw_password):
            raise ValueError("Password must contain at least one special character.")
