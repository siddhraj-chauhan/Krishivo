"""Get Current User Query."""

from dataclasses import dataclass
from datetime import datetime

from app.modules.identity.contracts.persistence import UserRepository
from app.shared.cqrs.abstractions import Query, QueryResult
from app.shared.cqrs.handlers import QueryHandler
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.security.context import AuthenticationContextProvider


@dataclass(frozen=True)
class GetCurrentUserQuery(Query["GetCurrentUserResult"]):
    """Query to retrieve the currently authenticated user's profile."""
    # We don't need any arguments because the handler will extract the UserId
    # directly from the injected AuthenticationContext!
    pass


@dataclass(frozen=True)
class GetCurrentUserResult:
    """Result of the get current user query."""
    user_id: str
    email: str
    is_active: bool
    roles: list[str]
    created_at: datetime


class GetCurrentUserQueryHandler(
    QueryHandler[GetCurrentUserQuery, QueryResult[GetCurrentUserResult]]
):
    """Handler for the GetCurrentUserQuery."""

    def __init__(
        self,
        user_repository: UserRepository,
        auth_context_provider: AuthenticationContextProvider,
    ) -> None:
        self.user_repo = user_repository
        self.auth_context_provider = auth_context_provider

    async def handle(
        self, _query: GetCurrentUserQuery
    ) -> QueryResult[GetCurrentUserResult]:
        """Handles the get current user query."""
        auth_context = self.auth_context_provider.get_context()
        user = await self.user_repo.get_by_id(UserId(str(auth_context.user_id)))
        if not user:
            # This should rarely happen since the auth middleware already validated
            # the token, but it could happen if the user was deleted *after* the
            # token was issued.
            raise ValueError("Authenticated user not found in the system.")
        return QueryResult(
            data=GetCurrentUserResult(
                user_id=str(user.id),
                email=str(user.email),
                is_active=user.is_active,
                roles=[str(r) for r in user.roles],
                created_at=user.created_at,
            )
        )
