"""Validate Agent Skills (SKILL.md folders)."""

from __future__ import annotations

from pathlib import Path

from . import profiles
from .findings import Finding
from .rules import check_folder

__version__ = "0.1.0"
__all__ = ["Finding", "__version__", "validate"]


def validate(path: str | Path, profile: str = "spec") -> list[Finding]:
    """Check one skill folder (or its SKILL.md) and return the findings."""
    return check_folder(Path(path), profiles.get(profile))
