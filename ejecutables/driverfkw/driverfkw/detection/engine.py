"""Unified hardware detection engine."""

from __future__ import annotations
import json
import logging
from typing import List, Optional, Tuple

from driverfkw.detection.base import BaseDetector
from driverfkw.detection.cpu import CPUDetector
from driverfkw.detection.dmi import DMIDetector
from driverfkw.detection.fwupd import FwupdDetector
from driverfkw.detection.pci import PCIDetector
from driverfkw.detection.usb import USBDetector
from driverfkw.models.device import Device, DeviceCategory, DriverStatus

logger = logging.getLogger(__name__)


class HardwareScanner:
    """Coordinates all hardware detectors and aggregates detected devices."""

    def __init__(self, detectors: Optional[List[BaseDetector]] = None):
        if detectors is None:
            self.detectors: List[BaseDetector] = [
                PCIDetector(),
                USBDetector(),
                DMIDetector(),
                CPUDetector(),
                FwupdDetector(),
            ]
        else:
            self.detectors = detectors

        self._devices: List[Device] = []

    @property
    def devices(self) -> List[Device]:
        return self._devices

    def scan(self) -> List[Device]:
        """Execute all available detectors and collect devices."""
        all_devices: List[Device] = []

        for detector in self.detectors:
            if not detector.is_available():
                logger.debug("Detector %s is not available on this system, skipping", detector.name)
                continue
            try:
                found = detector.detect()
                logger.info("Detector %s found %d devices", detector.name, len(found))
                all_devices.extend(found)
            except Exception as e:
                logger.exception("Error executing detector %s: %s", detector.name, e)

        category_order = [
            DeviceCategory.GPU,
            DeviceCategory.CPU,
            DeviceCategory.WIFI,
            DeviceCategory.ETHERNET,
            DeviceCategory.BLUETOOTH,
            DeviceCategory.MOTHERBOARD,
            DeviceCategory.AUDIO,
            DeviceCategory.STORAGE,
            DeviceCategory.WEBCAM,
            DeviceCategory.FINGERPRINT,
            DeviceCategory.TOUCHPAD,
            DeviceCategory.FIRMWARE,
            DeviceCategory.PRINTER_SCANNER,
            DeviceCategory.OTHER,
        ]

        def sort_key(dev: Device) -> Tuple[int, int, str]:
            try:
                cat_idx = category_order.index(dev.category)
            except ValueError:
                cat_idx = len(category_order)

            status_priority = {
                DriverStatus.UPDATABLE: 0,
                DriverStatus.MISSING: 1,
                DriverStatus.GENERIC: 2,
                DriverStatus.OK: 3,
            }
            stat_idx = status_priority.get(dev.status, 4)
            return (cat_idx, stat_idx, dev.model)

        all_devices.sort(key=sort_key)
        self._devices = all_devices
        return self._devices

    def get_by_category(self, category: DeviceCategory) -> List[Device]:
        return [d for d in self._devices if d.category == category]

    def get_by_status(self, status: DriverStatus) -> List[Device]:
        return [d for d in self._devices if d.status == status]

    def get_needing_attention(self) -> List[Device]:
        return [d for d in self._devices if d.status in (DriverStatus.MISSING, DriverStatus.GENERIC, DriverStatus.UPDATABLE)]

    def generate_report_json(self) -> str:
        """Export full scan results as pretty-printed JSON."""
        data = {
            "summary": {
                "total_devices": len(self._devices),
                "needing_attention": len(self.get_needing_attention()),
                "ok": len(self.get_by_status(DriverStatus.OK)),
                "generic": len(self.get_by_status(DriverStatus.GENERIC)),
                "missing": len(self.get_by_status(DriverStatus.MISSING)),
                "updatable": len(self.get_by_status(DriverStatus.UPDATABLE)),
            },
            "devices": [d.to_dict() for d in self._devices],
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    def generate_report_text(self) -> str:
        """Export human-readable text report."""
        lines: List[str] = [
            "=" * 60,
            "              INFORME DE HARDWARE - DRIVERFKW",
            "=" * 60,
            f"Total de dispositivos analizados: {len(self._devices)}",
            f"Dispositivos que requieren atención: {len(self.get_needing_attention())}",
            f"  - Sin driver (Crítico): {len(self.get_by_status(DriverStatus.MISSING))}",
            f"  - Con driver genérico: {len(self.get_by_status(DriverStatus.GENERIC))}",
            f"  - Actualización firmware: {len(self.get_by_status(DriverStatus.UPDATABLE))}",
            f"  - Funcionando correctamente: {len(self.get_by_status(DriverStatus.OK))}",
            "-" * 60,
        ]

        current_category: Optional[DeviceCategory] = None
        for dev in self._devices:
            if dev.category != current_category:
                current_category = dev.category
                lines.append(f"\n[ {current_category.display_name.upper()} ]")

            status_icon = {
                DriverStatus.OK: "[OK]",
                DriverStatus.GENERIC: "[AVISO]",
                DriverStatus.MISSING: "[FALTA]",
                DriverStatus.UPDATABLE: "[ACTUALIZABLE]",
            }.get(dev.status, "[?]")

            lines.append(f"  * {status_icon} {dev.vendor} - {dev.model}")
            lines.append(f"      ID Hardware: {dev.hw_id} (Bus: {dev.bus_type})")
            if dev.driver_in_use:
                lines.append(f"      Driver en uso: {dev.driver_in_use}")
            if dev.kernel_modules:
                lines.append(f"      Módulos: {', '.join(dev.kernel_modules)}")
            lines.append(f"      Diagnóstico: {dev.status_message}")

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)
