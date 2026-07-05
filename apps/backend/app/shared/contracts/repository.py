from abc import ABC

class Repository(ABC):
    """Marker base interface for all Domain Repositories.
    
    Subclasses should define aggregate-specific methods for data access.
    """
    pass
