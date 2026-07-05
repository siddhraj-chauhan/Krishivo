from typing import Any, Protocol


class AuditLogger(Protocol):
    """Interface for tracking business-critical audit trails.

    Audit logs record user/system actions for security and auditing.
    Unlike standard logs, they must remain isolated and highly structured.
    """
    def log_action(
        self,
        action: str,
        actor_id: str,
        resource_id: str,
        details: dict[str, Any],
    ) -> None:
        """Record an audit trail entry.

        Args:
            action: The specific action performed (e.g., 'farmer_registration').
            actor_id: The ID of the user or system component initiating the action.
            resource_id: The ID of the primary resource affected.
            details: Contextual payload dictionary containing details/metadata.
        """
        ...
