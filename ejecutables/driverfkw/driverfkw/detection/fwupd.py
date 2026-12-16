"""Firmware upgrade detector using fwupd (fwupdmgr)."""

from __future__ import annotations
import json
import logging
import shutil
import subprocess
from typing import Any, Dict, List, Optional

from driverfkw.detection.base import BaseDetector
from driverfkw.models.device import Device, DeviceCategory, DriverStatus

logger = logging.getLogger(__name__)


class FwupdDetector(BaseDetector):
    """Detects devices with updatable firmware via fwupd."""

    @property
    def name(self) -> str:
        return "fwupd"

    def is_available(self) -> bool:
        return shutil.which("fwupdmgr") is not None

    def detect(self) -> List[Device]:
        if not self.is_available():
            return []

        devices: List[Device] = []
        try:
            raw_devices = self._query_devices()
            updates_map = self._query_updates()

            for item in raw_devices:
                device_id = item.get("DeviceId", "")
                name = item.get("Name", "Dispositivo Firmware")
                vendor = item.get("Vendor", "Fabricante")
                version = str(item.get("Version", ""))
                guid = item.get("Guid", [""])[0] if item.get("Guid") else ""
                flags = item.get("Flags", [])

                has_update = device_id in updates_map
                update_info = updates_map.get(device_id, {})
                new_version = update_info.get("Version", "")

                if has_update:
                    status = DriverStatus.UPDATABLE
                    status_msg = f"Actualización de firmware disponible: {version} -> {new_version}"
                else:
                    status = DriverStatus.OK
                    status_msg = f"Firmware al día (Versión actual: {version or 'detectada'})"

                dev = Device(
                    id=f"fwupd:{device_id[:16]}",
                    bus_type="fwupd",
                    category=DeviceCategory.FIRMWARE,
                    vendor=vendor,
                    model=name,
                    vendor_id="fwupd",
                    device_id=device_id[:8],
                    driver_in_use="fwupd",
                    status=status,
                    status_message=status_msg,
                    raw_info={
                        "device_id": device_id,
                        "guid": guid,
                        "current_version": version,
                        "update_version": new_version,
                        "flags": flags,
                        "has_update": has_update,
                    }
                )
                devices.append(dev)
        except Exception as e:
            logger.warning("Error scanning fwupd devices: %s", e)

        return devices

    def _query_devices(self) -> List[Dict[str, Any]]:
        cmd = ["fwupdmgr", "get-devices", "--json"]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
        if proc.returncode != 0:
            return []
        data = json.loads(proc.stdout)
        return data.get("Devices", [])

    def _query_updates(self) -> Dict[str, Dict[str, Any]]:
        """Returns mapping from DeviceId to update dictionary."""
        cmd = ["fwupdmgr", "get-updates", "--json"]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
        if not proc.stdout.strip():
            return {}
        try:
            data = json.loads(proc.stdout)
            updates_list = data.get("Devices", [])
            mapping: Dict[str, Dict[str, Any]] = {}
            for dev in updates_list:
                dev_id = dev.get("DeviceId")
                if dev_id:
                    releases = dev.get("Releases", [])
                    new_ver = releases[0].get("Version") if releases else dev.get("Version")
                    mapping[dev_id] = {"Version": new_ver, "Releases": releases}
            return mapping
        except Exception as e:
            logger.debug("Failed parsing fwupdmgr updates JSON: %s", e)
            return {}
