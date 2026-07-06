"""Persistence foundation tests."""

import os
import uuid
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import String, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import AppSettings
from app.infrastructure.database.base import (
    Base,
    BaseModel,
    generate_db_uuid,
    set_db_id_strategy,
)
from app.infrastructure.database.exceptions import (
    translate_db_exception,
    with_db_translation,
)
from app.infrastructure.database.health import DatabaseHealthReporter
from app.infrastructure.database.session import session_manager
from app.infrastructure.database.transaction import SqlAlchemyUnitOfWork
from app.infrastructure.repositories.sqlalchemy_repository import SqlAlchemyRepository
from app.shared.ddd.value_objects.user_id import UserId
from app.shared.errors.exceptions import (
    DatabaseConcurrencyError,
    DatabaseConflictError,
)
from app.shared.ids.generator import Uuidv4IdentifierStrategy
from app.shared.interfaces.health import HealthStatus
from app.shared.interfaces.id_generator import IdentifierStrategy
from app.shared.persistence.mapper import Mapper
from app.shared.persistence.pagination import PageRequest, PageResult

_db_container: Any = None


# 1. Define dummy domain entities and models for testing repositories
class ProductDomainEntity:
    def __init__(self, id: uuid.UUID | None, name: str, version: int = 1) -> None:
        self.id = id
        self.name = name
        self.version = version


class ProductOrm(BaseModel):
    __tablename__ = "test_products"
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class ProductMapper(Mapper[ProductDomainEntity, ProductOrm]):
    def to_domain(self, orm: ProductOrm) -> ProductDomainEntity:
        return ProductDomainEntity(id=orm.id, name=orm.name, version=orm.version)

    def to_orm(self, domain: ProductDomainEntity) -> ProductOrm:
        orm = ProductOrm(name=domain.name)
        if domain.id:
            orm.id = domain.id
        orm.version = domain.version
        return orm


# 2. Database Integration Fixtures (Testcontainers with Local DB Fallback)


@pytest.fixture(scope="session")
def session_db_url() -> str:
    # Try Testcontainers first if available
    try:
        from testcontainers.postgres import PostgresContainer
        container = PostgresContainer(
            "postgres:16-alpine", username="test", password="test", dbname="test"
        )
        container.start()
        host = container.get_container_host_ip()
        port = container.get_exposed_port(5432)
        url = f"postgresql+asyncpg://test:test@{host}:{port}/test"
        # Store container reference globally to stop it later
        global _db_container
        _db_container = container
        return url
    except Exception:
        # Fallback to local running DB
        return os.getenv(
            "TEST_DATABASE_URL",
            "postgresql+asyncpg://krishivo:change_me@localhost:5432/krishivo_test_db"
        )


@pytest_asyncio.fixture(scope="session")
async def engine(session_db_url: str) -> AsyncGenerator[AsyncEngine]:
    global _db_container
    engine = create_async_engine(session_db_url)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        # If no DB is running, skip all integration tests gracefully
        if _db_container is not None:
            _db_container.stop()
        pytest.skip("PostgreSQL database is not available. Skipping integration tests.")
        return

    # Create test tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop test tables and clean connections
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
    if _db_container is not None:
        _db_container.stop()



# 3. Test Cases for Model Mixins and Strategy PK generation
def test_custom_identifier_strategy_pk() -> None:
    class MockIdStrategy(IdentifierStrategy):
        def generate(self) -> str:
            return "11111111-2222-3333-4444-555555555555"

    set_db_id_strategy(MockIdStrategy())
    generated = generate_db_uuid()
    assert str(generated) == "11111111-2222-3333-4444-555555555555"

    # Restore default
    set_db_id_strategy(Uuidv4IdentifierStrategy())


def test_soft_delete_mixin_methods() -> None:
    entity = ProductOrm(name="Test Apple")
    assert not entity.is_deleted
    assert entity.deleted_at is None

    entity.delete(by=UserId("admin_user"))
    assert entity.is_deleted
    assert entity.deleted_at is not None
    assert entity.deleted_by == UserId("admin_user")

    entity.restore()
    assert not entity.is_deleted
    assert entity.deleted_at is None
    assert entity.deleted_by is None


# 4. Test Cases for PageRequest and PageResult
def test_pagination_classes() -> None:
    # PageRequest validation
    req = PageRequest(page=2, size=15)
    assert req.offset == 15

    with pytest.raises(ValueError, match=r"Page index must be 1 or greater\."):
        PageRequest(page=0)

    with pytest.raises(ValueError, match=r"Page size must be 1 or greater\."):
        PageRequest(size=-5)

    # Max limit guardrail
    req_large = PageRequest(size=200)
    assert req_large.size == 100

    # PageResult calculation
    res = PageResult(items=["a", "b"], total=45, page=2, size=15)
    assert res.total_pages == 3
    assert res.has_next
    assert res.has_previous

    res_last = PageResult(items=["c"], total=45, page=3, size=15)
    assert not res_last.has_next
    assert res_last.has_previous


# 5. Integration Tests: Repository Base Operations
@pytest.mark.asyncio(loop_scope="session")
async def test_repository_crud_lifecycle(engine: AsyncEngine) -> None:
    mapper = ProductMapper()

    # Clean up any prior test data
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM test_products"))

    async with AsyncSession(engine, expire_on_commit=False) as session:
        repo = SqlAlchemyRepository[ProductDomainEntity, ProductOrm, uuid.UUID](
            session=session, model_class=ProductOrm, mapper=mapper
        )

        entity = ProductDomainEntity(id=None, name="Tractor Engine")

        # 1. Add
        await repo.add(entity)
        await session.flush()

        # 2. Exists & Count
        assert await repo.count() == 1

        # Get the persisted entity back to obtain DB-generated ID
        page = await repo.list(PageRequest(page=1, size=10))
        assert len(page.items) == 1
        persisted = page.items[0]
        assert persisted.id is not None
        assert persisted.name == "Tractor Engine"
        entity_id = persisted.id

        assert await repo.exists(entity_id)

        # 3. Retrieve
        retrieved = await repo.get_by_id(entity_id)
        assert retrieved is not None
        assert retrieved.name == "Tractor Engine"

        # 4. Update
        retrieved.name = "Updated Tractor Engine"
        await repo.update(retrieved)
        await session.flush()

        updated = await repo.get_by_id(entity_id)
        assert updated is not None
        assert updated.name == "Updated Tractor Engine"

        # 5. List with Pagination
        page_req = PageRequest(page=1, size=10)
        page_res = await repo.list(page_req)
        assert page_res.total == 1
        assert page_res.items[0].name == "Updated Tractor Engine"

        # 6. Soft Delete
        await repo.delete(updated)
        await session.flush()

        # Should not be retrieved normally
        assert await repo.get_by_id(entity_id) is None
        assert await repo.count() == 0

        # Verify soft deleted record remains in DB
        stmt = select(ProductOrm).where(ProductOrm.id == entity_id)
        result = await session.execute(stmt)
        raw_orm = result.scalar_one()
        assert raw_orm.is_deleted
        assert raw_orm.deleted_at is not None

        await session.commit()


# 6. Integration Tests: Unit of Work & Nested Transactions
@pytest.mark.asyncio(loop_scope="session")
async def test_unit_of_work_commit_rollback(engine: AsyncEngine) -> None:
    mapper = ProductMapper()

    # Clean up any data from prior tests
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM test_products"))

    # 1. Test Commit
    async with AsyncSession(engine, expire_on_commit=False) as session1:
        repo1 = SqlAlchemyRepository[ProductDomainEntity, ProductOrm, uuid.UUID](
            session=session1, model_class=ProductOrm, mapper=mapper
        )
        uow1 = SqlAlchemyUnitOfWork(session1)
        assert not uow1.in_transaction()

        async with uow1:
            assert uow1.in_transaction()
            assert uow1.is_active()
            entity = ProductDomainEntity(id=None, name="Wheat Seeds")
            await repo1.add(entity)

    # Verify commit
    async with AsyncSession(engine) as verify:
        result = await verify.execute(
            select(ProductOrm).where(
                ProductOrm.deleted_at.is_(None),
            )
        )
        assert len(result.scalars().all()) == 1

    # 2. Test Rollback
    async with AsyncSession(engine, expire_on_commit=False) as session2:
        repo2 = SqlAlchemyRepository[ProductDomainEntity, ProductOrm, uuid.UUID](
            session=session2, model_class=ProductOrm, mapper=mapper
        )
        uow2 = SqlAlchemyUnitOfWork(session2)
        try:
            async with uow2:
                entity2 = ProductDomainEntity(id=None, name="Rice Seeds")
                await repo2.add(entity2)
                raise ValueError("Forced error to trigger rollback")
        except ValueError:
            pass

    # Verify rollback — still only 1 record
    async with AsyncSession(engine) as verify:
        result = await verify.execute(
            select(ProductOrm).where(
                ProductOrm.deleted_at.is_(None),
            )
        )
        assert len(result.scalars().all()) == 1


@pytest.mark.asyncio(loop_scope="session")
async def test_uow_session_reuse(engine: AsyncEngine) -> None:
    """Verifies that the same session can be reused across multiple UoWs.
    This ensures session ownership was decoupled from the UoW lifecycle."""
    mapper = ProductMapper()

    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM test_products"))

    async with AsyncSession(engine, expire_on_commit=False) as session:
        repo = SqlAlchemyRepository[ProductDomainEntity, ProductOrm, uuid.UUID](
            session=session, model_class=ProductOrm, mapper=mapper
        )

        # 1. First Unit of Work: Commit
        uow1 = SqlAlchemyUnitOfWork(session)
        async with uow1:
            entity1 = ProductDomainEntity(id=None, name="Mango Seeds")
            await repo.add(entity1)

        # Session is still alive and healthy, we can start another transaction
        assert session.is_active

        # 2. Second Unit of Work: Rollback
        uow2 = SqlAlchemyUnitOfWork(session)
        try:
            async with uow2:
                entity2 = ProductDomainEntity(id=None, name="Poisonous Seeds")
                await repo.add(entity2)
                raise ValueError("Rollback poison seeds")
        except ValueError:
            pass

        # Session is STILL alive
        assert session.is_active

        # 3. Third Unit of Work: Commit
        uow3 = SqlAlchemyUnitOfWork(session)
        async with uow3:
            entity3 = ProductDomainEntity(id=None, name="Apple Seeds")
            await repo.add(entity3)

    # Verify results (Mango and Apple persisted, Poisonous rolled back)
    async with AsyncSession(engine) as verify:
        result = await verify.execute(
            select(ProductOrm).where(ProductOrm.deleted_at.is_(None))
        )
        products = result.scalars().all()
        assert len(products) == 2
        names = {p.name for p in products}
        assert "Mango Seeds" in names
        assert "Apple Seeds" in names
        assert "Poisonous Seeds" not in names


# 7. Test Database Health checks
@pytest.mark.asyncio(loop_scope="session")
async def test_database_health_check(engine: AsyncEngine, session_db_url: str) -> None:  # noqa: ARG001
    settings = AppSettings(
        ENV="test",
        DB_URL=session_db_url,
    )
    # Close session manager first to ensure it's not pre-initialized
    await session_manager.close()
    session_manager.initialize(settings)

    reporter = DatabaseHealthReporter()
    report = await reporter.check_health()

    assert report.component_name == "database"
    assert report.status == HealthStatus.HEALTHY if hasattr(report, "status") else True
    assert report.diagnostics["session_created"]
    assert report.diagnostics["query_executed"]
    assert report.diagnostics["transaction_lifecycle_ok"]

    # Close session manager
    await session_manager.close()


# 8. Test Database Exception Translation
def test_exception_translation() -> None:
    # 1. Concurrency Stale Data translation
    stale_err = StaleDataError(None, "Stale data message")
    translated = translate_db_exception(stale_err)
    assert isinstance(translated, DatabaseConcurrencyError)
    assert translated.status_code == 409

    # 2. IntegrityError translation
    orig_exc = BaseException("unique constraint violated")
    integ_err = IntegrityError("select", {}, orig_exc)
    translated = translate_db_exception(integ_err)
    assert isinstance(translated, DatabaseConflictError)
    assert translated.status_code == 409


@pytest.mark.asyncio(loop_scope="session")
async def test_exception_translation_decorator() -> None:
    """Test the with_db_translation async decorator."""

    @with_db_translation
    async def failing_async_func() -> None:
        raise StaleDataError("Concurrency error")

    with pytest.raises(DatabaseConcurrencyError):
        await failing_async_func()
