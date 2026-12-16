"""Device and driver status models."""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class DeviceCategory(str, Enum):
    """Categories of detected hardware devices."""
    CPU = "cpu"
    GPU = "gpu"
    MOTHERBOARD = "motherboard"
    WIFI = "wifi"
    ETHERNET = "ethernet"
    BLUETOOTH = "bluetooth"
    AUDIO = "audio"
    WEBCAM = "webcam"
    FINGERPRINT = "fingerprint"
    TOUCHPAD = "touchpad"
    STORAGE = "storage"
    PRINTER_SCANNER = "printer_scanner"
    FIRMWARE = "firmware"
    OTHER = "other"

    @property
    def display_name(self) -> str:
        names = {
            DeviceCategory.CPU: "Procesador (CPU)",
            DeviceCategory.GPU: "Tarjeta Gráfica (GPU)",
            DeviceCategory.MOTHERBOARD: "Placa Base y BIOS",
            DeviceCategory.WIFI: "Red Inalámbrica (Wi-Fi)",
            DeviceCategory.ETHERNET: "Red Ethernet",
            DeviceCategory.BLUETOOTH: "Bluetooth",
            DeviceCategory.AUDIO: "Dispositivos de Audio",
            DeviceCategory.WEBCAM: "Cámara / Webcam",
            DeviceCategory.FINGERPRINT: "Lector de Huellas",
            DeviceCategory.TOUCHPAD: "Panel Táctil / Input",
            DeviceCategory.STORAGE: "Almacenamiento (NVMe/SSD)",
            DeviceCategory.PRINTER_SCANNER: "Impresoras y Escáneres",
            DeviceCategory.FIRMWARE: "Firmware Actualizable (fwupd)",
            DeviceCategory.OTHER: "Otros Dispositivos",
        }
        return names.get(self, self.value.capitalize())

    @property
    def icon_name(self) -> str:
        icons = {
            DeviceCategory.CPU: "cpu-symbolic",
            DeviceCategory.GPU: "video-display-symbolic",
            DeviceCategory.MOTHERBOARD: "computer-symbolic",
            DeviceCategory.WIFI: "network-wireless-symbolic",
            DeviceCategory.ETHERNET: "network-wired-symbolic",
            DeviceCategory.BLUETOOTH: "bluetooth-active-symbolic",
            DeviceCategory.AUDIO: "audio-card-symbolic",
            DeviceCategory.WEBCAM: "camera-web-symbolic",
            DeviceCategory.FINGERPRINT: "dialog-password-symbolic",
            DeviceCategory.TOUCHPAD: "input-touchpad-symbolic",
            DeviceCategory.STORAGE: "drive-harddisk-symbolic",
            DeviceCategory.PRINTER_SCANNER: "printer-symbolic",
            DeviceCategory.FIRMWARE: "system-software-update-symbolic",
            DeviceCategory.OTHER: "preferences-system-symbolic",
        }
        return icons.get(self, "preferences-system-symbolic")


class DriverStatus(str, Enum):
    """Driver status states."""
    OK = "ok"                 # Optimum recommended driver in use
    GENERIC = "generic"       # Generic / open fallback when proprietary/optimized exists
    MISSING = "missing"       # Device has no kernel driver bound
    UPDATABLE = "updatable"   # Newer driver or fwupd firmware update available

    @property
    def display_name(self) -> str:
        names = {
            DriverStatus.OK: "Funcionando correctamente",
            DriverStatus.GENERIC: "Controlador genérico / Mejorable",
            DriverStatus.MISSING: "Sin controlador asignado",
            DriverStatus.UPDATABLE: "Actualización disponible",
        }
        return names.get(self, self.value)

    @property
    def badge_css_class(self) -> str:
        classes = {
            DriverStatus.OK: "badge-success",
            DriverStatus.GENERIC: "badge-warning",
            DriverStatus.MISSING: "badge-error",
            DriverStatus.UPDATABLE: "badge-info",
        }
        return classes.get(self, "badge-neutral")

    @property
    def icon_name(self) -> str:
        icons = {
            DriverStatus.OK: "emblem-ok-symbolic",
            DriverStatus.GENERIC: "dialog-warning-symbolic",
            DriverStatus.MISSING: "dialog-error-symbolic",
            DriverStatus.UPDATABLE: "software-update-available-symbolic",
        }
        return icons.get(self, "dialog-question-symbolic")


@dataclass
class Device:
    """Represents a physical or logical hardware device."""
    id: str                          # Unique identifier (e.g. "pci:0000:01:00.0")
    bus_type: str                    # "pci", "usb", "dmi", "cpu", "fwupd"
    category: DeviceCategory
    vendor: str
    model: str
    vendor_id: str                   # 4-digit hex, e.g. "10de", "8086"
    device_id: str                   # 4-digit hex, e.g. "2204", "46a3"
    subsystem_vendor_id: Optional[str] = None
    subsystem_device_id: Optional[str] = None
    driver_in_use: Optional[str] = None      # e.g. "nvidia", "nouveau", "i915"
    kernel_modules: List[str] = field(default_factory=list)
    status: DriverStatus = DriverStatus.OK
    status_message: str = "Dispositivo detectado"
    raw_info: Dict[str, Any] = field(default_factory=dict)

    @property
    def hw_id(self) -> str:
        """Formatted identifier vendor:device, lowercase."""
        v = self.vendor_id.lower().strip()
        d = self.device_id.lower().strip()
        return f"{v}:{d}"

    @property
    def subsystem_hw_id(self) -> Optional[str]:
        """Formatted subsystem vendor:device identifier if available."""
        if self.subsystem_vendor_id and self.subsystem_device_id:
            sv = self.subsystem_vendor_id.lower().strip()
            sd = self.subsystem_device_id.lower().strip()
            return f"{sv}:{sd}"
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Export as clean dictionary for JSON serialization."""
        d = asdict(self)
        d["category"] = self.category.value
        d["status"] = self.status.value
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Device:
        """Instantiate from dictionary."""
        d = dict(data)
        d["category"] = DeviceCategory(d["category"])
        d["status"] = DriverStatus(d["status"])
        return cls(**d)
