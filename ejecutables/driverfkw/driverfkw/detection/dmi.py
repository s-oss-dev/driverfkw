"""Motherboard and BIOS detection via /sys/class/dmi/id without root privileges."""

from __future__ import annotations
import logging
from pathlib import Path
from typing import List
from driverfkw.detection.base import BaseDetector
from driverfkw.models.device import Device, DeviceCategory, DriverStatus

logger = logging.getLogger(__name__)


class DMIDetector(BaseDetector):
    """Detects Motherboard and BIOS information from sysfs DMI tables."""

    DMI_PATH = Path("/sys/class/dmi/id")

    @property
    def name(self) -> str:
        return "dmi"

    def is_available(self) -> bool:
        return self.DMI_PATH.is_dir()

    def detect(self) -> List[Device]:
        devices: List[Device] = []
        if not self.is_available():
            return devices

        def read_prop(name: str) -> str:
            p = self.DMI_PATH / name
            try:
                return p.read_text().strip()
            except Exception:
                return ""

        bios_vendor = read_prop("bios_vendor")
        bios_version = read_prop("bios_version")
        bios_date = read_prop("bios_date")
        bios_release = read_prop("bios_release")

        board_vendor = read_prop("board_vendor")
        board_name = read_prop("board_name")
        board_version = read_prop("board_version")

        sys_vendor = read_prop("sys_vendor")
        product_name = read_prop("product_name")

        mb_vendor = board_vendor or sys_vendor or "Placa base genérica"
        mb_model = board_name or product_name or "Desconocida"
        if mb_vendor or mb_model:
            devices.append(
                Device(
                    id="dmi:motherboard",
                    bus_type="dmi",
                    category=DeviceCategory.MOTHERBOARD,
                    vendor=mb_vendor,
                    model=mb_model,
                    vendor_id="dmi",
                    device_id="board",
                    driver_in_use="kernel-dmi",
                    status=DriverStatus.OK,
                    status_message=f"Placa base {mb_vendor} {mb_model} (Versión: {board_version or 'N/A'})",
                    raw_info={
                        "board_vendor": board_vendor,
                        "board_name": board_name,
                        "board_version": board_version,
                        "sys_vendor": sys_vendor,
                        "product_name": product_name,
                    }
                )
            )

        if bios_vendor or bios_version:
            devices.append(
                Device(
                    id="dmi:bios",
                    bus_type="dmi",
                    category=DeviceCategory.MOTHERBOARD,
                    vendor=bios_vendor or "BIOS/UEFI",
                    model=f"BIOS Versión {bios_version}",
                    vendor_id="dmi",
                    device_id="bios",
                    driver_in_use="uefi",
                    status=DriverStatus.OK,
                    status_message=f"BIOS {bios_vendor} v{bios_version} ({bios_date})",
                    raw_info={
                        "bios_vendor": bios_vendor,
                        "bios_version": bios_version,
                        "bios_date": bios_date,
                        "bios_release": bios_release,
                    }
                )
            )

        return devices
