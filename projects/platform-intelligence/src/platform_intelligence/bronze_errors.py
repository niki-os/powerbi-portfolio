"""Bronze integrity and publication errors."""

from __future__ import annotations


class BronzeIntegrityError(Exception):
    """Stored evidence failed an integrity check. Historical bytes are not repaired."""


class BronzePublicationError(Exception):
    """Evidence is not eligible for repository publication."""
