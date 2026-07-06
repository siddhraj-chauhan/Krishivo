"""CQRS (Command Query Responsibility Segregation) Core Module."""

from app.shared.cqrs.abstractions import Command, CommandResult, Query, QueryResult
from app.shared.cqrs.bus import CommandBus, QueryBus
from app.shared.cqrs.handlers import CommandHandler, QueryHandler
from app.shared.cqrs.registry import HandlerRegistry

__all__ = [
    "Command",
    "CommandBus",
    "CommandHandler",
    "CommandResult",
    "HandlerRegistry",
    "Query",
    "QueryBus",
    "QueryHandler",
    "QueryResult",
]
