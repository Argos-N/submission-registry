"""Append-only submission registry with duplicate detection."""

from .registry import DuplicateError, Entry, Registry, normalize

__all__ = ["DuplicateError", "Entry", "Registry", "normalize"]
__version__ = "0.1.0"
