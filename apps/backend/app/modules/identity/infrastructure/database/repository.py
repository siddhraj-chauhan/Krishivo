"""SQLAlchemy implementation of the UserRepository contract."""

import uuid
from typing import Any

from sqlalchemy import select

from app.infrastructure.repositories.sqlalchemy_repository import SqlAlchemyRepository
from app.modules.identity.contracts.persistence import UserRepository
from app.modules.identity.domain.aggregate import User
from app.modules.identity.domain.value_objects import (
    EmailAddress,
    PasswordHash,
    PhoneNumber,
    RoleId,
)
from app.modules.identity.infrastructure.database.orm import UserOrm
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.persistence.mapper import Mapper


class UserMapper(Mapper[User, UserOrm]):
    """Maps between the User aggregate and UserOrm."""

    def to_domain(self, orm: UserOrm) -> User:
        """Converts an ORM model to a Domain Aggregate."""
        return User(
            id=UserId(str(orm.id)),
            email=EmailAddress(orm.email),
            password_hash=PasswordHash(orm.password_hash),
            is_active=orm.is_active,
            phone_number=PhoneNumber(orm.phone_number) if orm.phone_number else None,
            roles=frozenset(RoleId(uuid.UUID(r)) for r in orm.roles),
            created_at=orm.created_at,
            updated_at=orm.updated_at,
        )

    def to_orm(self, entity: User) -> UserOrm:
        """Converts a Domain Aggregate to an ORM model."""
        return UserOrm(
            id=uuid.UUID(str(entity.id)),
            email=str(entity.email),
            password_hash=str(entity.password_hash),
            phone_number=str(entity.phone_number) if entity.phone_number else None,
            is_active=entity.is_active,
            roles=[str(r.value) for r in entity.roles],
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


class SqlAlchemyUserRepository(
    SqlAlchemyRepository[User, UserOrm, UserId], UserRepository
):
    """SQLAlchemy implementation of the UserRepository."""

    def __init__(self, session: Any) -> None:
        super().__init__(session=session, model_class=UserOrm, mapper=UserMapper())

    async def get_by_email(self, email: str) -> User | None:
        """Retrieves a user by their exact email address."""
        stmt = select(UserOrm).where(UserOrm.email == email)
        result = await self.session.execute(stmt)
        orm_obj = result.scalars().first()
        if orm_obj:
            user = self.mapper.to_domain(orm_obj)
            self._track_aggregate(user)
            return user
        return None
