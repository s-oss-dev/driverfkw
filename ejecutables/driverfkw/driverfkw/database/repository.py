"""Driver database repository and lookup engine."""

from __future__ import annotations
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class DriverDatabase:
    """Loads and queries driver package definitions across distributions."""

    @classmethod
    def get_default_db_path(cls) -> Path:
        candidates = [
            Path(__file__).resolve().parent.parent.parent / "data" / "drivers_db.json",
            Path("/usr/share/driverfkw/drivers_db.json"),
            Path("/usr/local/share/driverfkw/drivers_db.json"),
            Path(__file__).resolve().parent.parent / "data" / "drivers_db.json",
        ]
        for p in candidates:
            if p.is_file():
                return p
        return candidates[0]

    USER_DB_DIR = Path.home() / ".config" / "driverfkw" / "drivers.d"
    SYSTEM_DB_DIR = Path("/etc/driverfkw/drivers.d")

    def __init__(self, custom_path: Optional[Path] = None):
        self.db_path = custom_path or self.get_default_db_path()
        self._data: Dict[str, Dict[str, Any]] = {"pci": {}, "usb": {}, "cpu": {}}
        self.load()

    def load(self) -> None:
        """Load primary database and overlay any extra JSON definitions."""
        if self.db_path.is_file():
            try:
                content = json.loads(self.db_path.read_text(encoding="utf-8"))
                for section in ("pci", "usb", "cpu"):
                    if section in content:
                        self._data[section].update(content[section])
                logger.info("Loaded driver database from %s", self.db_path)
            except Exception as e:
                logger.error("Failed loading driver database %s: %s", self.db_path, e)

        for extra_dir in (self.SYSTEM_DB_DIR, self.USER_DB_DIR):
            if extra_dir.is_dir():
                for json_file in sorted(extra_dir.glob("*.json")):
                    try:
                        content = json.loads(json_file.read_text(encoding="utf-8"))
                        for section in ("pci", "usb", "cpu"):
                            if section in content:
                                self._data[section].update(content[section])
                        logger.info("Loaded overlay driver DB from %s", json_file)
                    except Exception as e:
                        logger.warning("Error loading overlay DB %s: %s", json_file, e)

    def find_entry(self, bus_type: str, hw_id: str) -> Optional[Dict[str, Any]]:
        """Find matching driver entry for a given bus type and hardware ID."""
        bus_section = self._data.get(bus_type, {})
        if not bus_section:
            return None

        clean_hw_id = hw_id.lower().strip()

        if clean_hw_id in bus_section:
            return bus_section[clean_hw_id]

        vendor_prefix = clean_hw_id.split(":", 1)[0] + ":*"
        if vendor_prefix in bus_section:
            return bus_section[vendor_prefix]

        return None
