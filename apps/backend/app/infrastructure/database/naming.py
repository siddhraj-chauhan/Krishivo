"""Global SQLAlchemy metadata naming conventions."""

from sqlalchemy import MetaData

# Standard naming conventions to ensure consistent index and
# constraint naming in migrations
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Shared database Metadata instance bound to the naming conventions
db_metadata = MetaData(naming_convention=NAMING_CONVENTION)
