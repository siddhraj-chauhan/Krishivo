from abc import ABC


class DomainService(ABC):  # noqa: B024
    """Base class for Domain Services.

    Purpose:
        Encapsulates business operations or rules that do not naturally belong
        to a single Entity or Value Object. A Domain Service is stateless and
        models processes or orchestrations directly related to the business
        domain.

    Responsibilities:
        - Provide a stateless container for multi-entity business logic.

    Usage Rules:
        - Use sparingly. If the operation belongs conceptually to an Entity
          or Value Object, place it there instead.
    """
    pass
