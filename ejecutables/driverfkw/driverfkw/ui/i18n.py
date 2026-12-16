"""Internationalization (i18n) setup for DriverFKW."""

from __future__ import annotations
import gettext
import os
from pathlib import Path

LOCALE_DIR = Path(__file__).resolve().parent.parent / "locale"
DOMAIN = "driverfkw"

try:
    translation = gettext.translation(DOMAIN, localedir=str(LOCALE_DIR), fallback=True)
    _ = translation.gettext
except Exception:
    _ = lambda s: s

__all__ = ["_", "LOCALE_DIR", "DOMAIN"]
