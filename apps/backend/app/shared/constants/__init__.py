"""Reusable system-wide constants definitions.

This package houses constant values (e.g. pagination defaults, formatting, HTTP headers)
to avoid magic values across system modules.
"""
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

__all__ = [
    "DEFAULT_PAGE_SIZE",
    "MAX_PAGE_SIZE",
]
