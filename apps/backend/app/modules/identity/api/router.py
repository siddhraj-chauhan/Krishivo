"""API Router for the Identity module."""
# ruff: noqa: I001

from fastapi import APIRouter, Depends, HTTPException, status

from app.modules.identity.api.dtos import (
    CurrentUserResponse,
    RegisterUserRequest,
    RegisterUserResponse,
)
from app.modules.identity.application.commands.register_user import (
    RegisterUserCommand,
    RegisterUserResult,
)
from app.modules.identity.application.queries.get_current_user import (
    GetCurrentUserQuery,
    GetCurrentUserResult,
)
from app.shared.cqrs.abstractions import CommandResult, QueryResult
from app.shared.cqrs.bus import CommandBus, QueryBus
from app.shared.routing.envelope import APIEnvelopeRoute


router = APIRouter(prefix="/auth", tags=["Auth"], route_class=APIEnvelopeRoute)


def get_command_bus() -> CommandBus:
    """Dependency injection for CommandBus."""
    from app.bootstrap.container import global_container

    return global_container.resolve(CommandBus)


def get_query_bus() -> QueryBus:
    """Dependency injection for QueryBus."""
    from app.bootstrap.container import global_container

    return global_container.resolve(QueryBus)


@router.post(
    "/register",
    response_model=RegisterUserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "User registered successfully."},
        status.HTTP_400_BAD_REQUEST: {
            "description": "Validation error or business logic failure."
        },
    },
)
async def register_user(
    request: RegisterUserRequest,
    command_bus: CommandBus = Depends(get_command_bus),  # noqa: B008
) -> RegisterUserResponse:
    """Registers a new user in the system."""
    command = RegisterUserCommand(
        email=request.email,
        raw_password=request.password,
        phone_number=request.phone_number,
    )

    result: CommandResult[RegisterUserResult] = await command_bus.execute(command)

    if not result.is_success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.error,
        )

    return RegisterUserResponse(
        user_id=result.data.user_id,  # type: ignore
        email=result.data.email,  # type: ignore
    )


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Current user profile retrieved successfully."
        },
        status.HTTP_401_UNAUTHORIZED: {"description": "Not authenticated."},
    },
)
async def get_current_user(
    query_bus: QueryBus = Depends(get_query_bus),  # noqa: B008
) -> CurrentUserResponse:
    """Retrieves the profile of the currently authenticated user."""
    query = GetCurrentUserQuery()

    try:
        result: QueryResult[GetCurrentUserResult] = await query_bus.execute(query)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e

    assert result.value is not None

    return CurrentUserResponse(
        user_id=result.value.user_id,
        email=result.value.email,
        is_active=result.value.is_active,
        roles=result.value.roles,
        created_at=result.value.created_at,
    )
