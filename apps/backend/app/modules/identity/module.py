"""Identity Module Bootstrap Registration."""

from typing import Any

from app.bootstrap.modules import ModuleDefinition, ModuleMetadata
from app.modules.identity.api.router import router
from app.modules.identity.application.commands.register_user import (
    RegisterUserCommand,
    RegisterUserCommandHandler,
)
from app.modules.identity.application.queries.get_current_user import (
    GetCurrentUserQuery,
    GetCurrentUserQueryHandler,
)
from app.modules.identity.contracts.persistence import UserRepository
from app.modules.identity.contracts.security import (
    PasswordHasher,
    RefreshTokenProvider,
    TokenProvider,
)
from app.modules.identity.infrastructure.database.repository import (
    SqlAlchemyUserRepository,
)
from app.modules.identity.infrastructure.security.jwt_providers import (
    JwtRefreshTokenProvider,
    JwtTokenProvider,
)
from app.modules.identity.infrastructure.security.password_hasher import (
    BcryptPasswordHasher,
)


class IdentityModule(ModuleDefinition):
    """Identity Module Bootstrap Definition."""

    @property
    def metadata(self) -> ModuleMetadata:
        return ModuleMetadata(
            name="identity",
            version="1.0.0",
            description="Core identity, authentication, and user management.",
        )

    def register_routes(self, app: Any) -> None:
        app.include_router(router)

    def register_dependencies(self, container: Any) -> None:
        """Registers all Identity module dependencies and CQRS handlers."""
        # 1. Register Infrastructure Services (Factories)
        from app.shared.utils.clock import SystemClock
        clock = SystemClock()
        container.register_factory(PasswordHasher, lambda: BcryptPasswordHasher())
        container.register_factory(TokenProvider, lambda: JwtTokenProvider(clock))
        container.register_factory(
            RefreshTokenProvider, lambda: JwtRefreshTokenProvider(clock)
        )

        # Note: UserRepository requires a database session, so it should be wired inside
        # a UnitOfWork factory or request-scoped DI. For the global container, we might
        # map the concrete type so it can auto-wire if the session is provided via
        # ContextVar, but typically Repositories are injected via FastAPI Depends.
        # Here we just register the abstract type to its concrete implementation type.
        container.register_type(UserRepository, SqlAlchemyUserRepository)

        # 2. Register Handlers to Buses via Registry
        # We assume the container here is the global DI container,
        # and we can access the registry.
        from app.bootstrap.container import global_handler_registry

        global_handler_registry.register(
            RegisterUserCommand, RegisterUserCommandHandler
        )
        global_handler_registry.register(
            GetCurrentUserQuery, GetCurrentUserQueryHandler
        )

    def register_health_checks(self) -> dict[str, Any]:
        return {}

    def register_migrations(self) -> None:
        pass

    def register_seeders(self) -> None:
        pass

    def register_jobs(self) -> None:
        pass

    async def on_startup(self) -> None:
        """Startup hook for Identity Module."""
        pass

    async def on_shutdown(self) -> None:
        """Shutdown hook for Identity Module."""
        pass
