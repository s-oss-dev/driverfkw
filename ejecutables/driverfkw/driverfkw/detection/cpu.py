"""CPU Hardware and Microcode Detector using /proc/cpuinfo and sysfs."""

from __future__ import annotations
import logging
import os
import platform
from pathlib import Path
from typing import List
from driverfkw.detection.base import BaseDetector
from driverfkw.models.device import Device, DeviceCategory, DriverStatus

logger = logging.getLogger(__name__)


class CPUDetector(BaseDetector):
    """Detects CPU architecture, model, cores, and microcode."""

    CPUINFO_PATH = Path("/proc/cpuinfo")

    @property
    def name(self) -> str:
        return "cpu"

    def is_available(self) -> bool:
        return self.CPUINFO_PATH.is_file()

    def detect(self) -> List[Device]:
        if not self.is_available():
            return []

        model_name = "Desconocido"
        vendor_id_raw = "Desconocido"
        microcode = ""
        cores = 0
        threads = 0

        try:
            content = self.CPUINFO_PATH.read_text()
            for line in content.splitlines():
                if ":" not in line:
                    continue
                parts = line.split(":", 1)
                key = parts[0].strip()
                val = parts[1].strip()
                if key == "model name" and model_name == "Desconocido":
                    model_name = val
                elif key == "vendor_id" and vendor_id_raw == "Desconocido":
                    vendor_id_raw = val
                elif key == "microcode" and not microcode:
                    microcode = val
                elif key == "cpu cores" and cores == 0:
                    try:
                        cores = int(val)
                    except ValueError:
                        pass
                elif key == "siblings" and threads == 0:
                    try:
                        threads = int(val)
                    except ValueError:
                        pass
        except Exception as e:
            logger.warning("Error reading /proc/cpuinfo: %s", e)

        vendor = "Intel" if "Intel" in vendor_id_raw else ("AMD" if "AMD" in vendor_id_raw else vendor_id_raw)
        arch = platform.machine()
        status_msg = f"Microcódigo activo: {microcode or 'N/A'}"

        dev = Device(
            id="cpu:0",
            bus_type="cpu",
            category=DeviceCategory.CPU,
            vendor=vendor,
            model=model_name,
            vendor_id=vendor_id_raw.lower()[:8],
            device_id="cpu",
            driver_in_use="kernel-cpu",
            status=DriverStatus.OK,
            status_message=status_msg,
            raw_info={
                "model_name": model_name,
                "vendor_id": vendor_id_raw,
                "microcode": microcode,
                "cores": cores,
                "threads": threads,
                "architecture": arch,
            }
        )

        return [dev]
