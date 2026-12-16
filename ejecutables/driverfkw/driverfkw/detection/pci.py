"""PCI Hardware Detector using lspci and sysfs."""

from __future__ import annotations
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from driverfkw.detection.base import BaseDetector
from driverfkw.models.device import Device, DeviceCategory, DriverStatus

logger = logging.getLogger(__name__)


class PCIDetector(BaseDetector):
    """Detects PCI devices parsing `lspci -nn -k` and falling back to `/sys/bus/pci`."""

    SYSFS_PCI_PATH = Path("/sys/bus/pci/devices")

    @property
    def name(self) -> str:
        return "pci"

    def is_available(self) -> bool:
        return shutil.which("lspci") is not None or self.SYSFS_PCI_PATH.is_dir()

    def detect(self) -> List[Device]:
        devices: List[Device] = []
        if shutil.which("lspci"):
            try:
                devices = self._detect_via_lspci()
            except Exception as e:
                logger.warning("Error running lspci, falling back to sysfs: %s", e)
                devices = self._detect_via_sysfs()
        else:
            devices = self._detect_via_sysfs()

        return devices

    def _detect_via_lspci(self, custom_output: Optional[str] = None) -> List[Device]:
        """Parse lspci -nn -k output."""
        if custom_output is None:
            cmd = ["lspci", "-nn", "-k"]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            output = proc.stdout
        else:
            output = custom_output

        devices: List[Device] = []
        raw_blocks = self._split_lspci_blocks(output)

        for block in raw_blocks:
            dev = self._parse_lspci_block(block)
            if dev:
                devices.append(dev)

        return devices

    def _split_lspci_blocks(self, output: str) -> List[str]:
        lines = output.splitlines()
        blocks: List[str] = []
        current: List[str] = []

        slot_regex = re.compile(r"^([0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-9a-fA-F]")

        for line in lines:
            if slot_regex.match(line):
                if current:
                    blocks.append("\n".join(current))
                    current = []
            if line.strip():
                current.append(line)

        if current:
            blocks.append("\n".join(current))

        return blocks

    def _parse_lspci_block(self, block: str) -> Optional[Device]:
        """Parse a single device block from lspci -nn -k."""
        lines = block.splitlines()
        if not lines:
            return None

        first_line = lines[0].strip()
        header_match = re.match(
            r"^([0-9a-fA-F:.]+)\s+([^\[:]+)(?:\[([0-9a-fA-F]{4})\])?:\s+(.*?)\s+\[([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\](?:\s+\(rev\s+([0-9a-fA-F]+)\))?",
            first_line
        )

        if not header_match:
            header_match_alt = re.match(
                r"^([0-9a-fA-F:.]+)\s+(.*?):\s+(.*?)\s+\[([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\]",
                first_line
            )
            if not header_match_alt:
                return None
            slot = header_match_alt.group(1)
            desc_class = header_match_alt.group(2).strip()
            class_code = ""
            full_name = header_match_alt.group(3).strip()
            vendor_id = header_match_alt.group(4).lower()
            device_id = header_match_alt.group(5).lower()
        else:
            slot = header_match.group(1)
            desc_class = header_match.group(2).strip()
            class_code = header_match.group(3) or ""
            full_name = header_match.group(4).strip()
            vendor_id = header_match.group(5).lower()
            device_id = header_match.group(6).lower()

        vendor_name, model_name = self._extract_vendor_and_model(full_name, vendor_id)

        subsys_vendor_id: Optional[str] = None
        subsys_device_id: Optional[str] = None
        driver_in_use: Optional[str] = None
        kernel_modules: List[str] = []

        for line in lines[1:]:
            line_str = line.strip()
            if line_str.startswith("Subsystem:"):
                sub_match = re.search(r"\[([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\]", line_str)
                if sub_match:
                    subsys_vendor_id = sub_match.group(1).lower()
                    subsys_device_id = sub_match.group(2).lower()
            elif line_str.startswith("Kernel driver in use:"):
                driver_in_use = line_str.split(":", 1)[1].strip()
            elif line_str.startswith("Kernel modules:"):
                raw_mods = line_str.split(":", 1)[1].strip()
                kernel_modules = [m.strip() for m in raw_mods.split(",") if m.strip()]

        category = self._categorize_pci(class_code, desc_class, full_name)
        status, status_msg = self._evaluate_status(category, vendor_id, device_id, driver_in_use, kernel_modules)

        return Device(
            id=f"pci:{slot}",
            bus_type="pci",
            category=category,
            vendor=vendor_name,
            model=model_name,
            vendor_id=vendor_id,
            device_id=device_id,
            subsystem_vendor_id=subsys_vendor_id,
            subsystem_device_id=subsys_device_id,
            driver_in_use=driver_in_use,
            kernel_modules=kernel_modules,
            status=status,
            status_message=status_msg,
            raw_info={"slot": slot, "class_code": class_code, "desc_class": desc_class, "raw_block": block}
        )

    def _extract_vendor_and_model(self, full_name: str, vendor_id: str) -> Tuple[str, str]:
        """Separate vendor and model name smartly."""
        known_vendors = [
            ("Intel Corporation", "Intel"),
            ("NVIDIA Corporation", "NVIDIA"),
            ("Advanced Micro Devices, Inc.", "AMD"),
            ("Broadcom Inc. and subsidiaries", "Broadcom"),
            ("Broadcom Inc.", "Broadcom"),
            ("Realtek Semiconductor Co., Ltd.", "Realtek"),
            ("Qualcomm Atheros", "Qualcomm Atheros"),
            ("Samsung Electronics Co Ltd", "Samsung"),
            ("Micron Technology Inc", "Micron"),
            ("Western Digital Community", "Western Digital"),
            ("KIOXIA Corporation", "Kioxia"),
        ]

        for full_v, short_v in known_vendors:
            if full_name.startswith(full_v):
                model = full_name[len(full_v):].strip(" -:")
                return short_v, model or full_name

        parts = full_name.split(" ", 2)
        if len(parts) >= 2:
            return parts[0], " ".join(parts[1:])
        return full_name, full_name

    def _categorize_pci(self, class_code: str, desc_class: str, full_name: str) -> DeviceCategory:
        """Assign category based on PCI class code and descriptions."""
        desc_lower = (desc_class + " " + full_name).lower()

        if class_code in ("0300", "0302", "0380") or "vga compatible" in desc_lower or "3d controller" in desc_lower or "display controller" in desc_lower:
            return DeviceCategory.GPU

        if class_code == "0280" or "wireless" in desc_lower or "wi-fi" in desc_lower or "802.11" in desc_lower:
            return DeviceCategory.WIFI

        if class_code == "0200" or "ethernet" in desc_lower:
            return DeviceCategory.ETHERNET

        if "bluetooth" in desc_lower:
            return DeviceCategory.BLUETOOTH

        if class_code in ("0401", "0403") or "audio device" in desc_lower or "high definition audio" in desc_lower:
            return DeviceCategory.AUDIO

        if class_code in ("0108", "0106", "0107") or "non-volatile memory" in desc_lower or "nvme" in desc_lower or "sata controller" in desc_lower:
            return DeviceCategory.STORAGE

        if class_code in ("0600", "0604", "0601") or "host bridge" in desc_lower or "isa bridge" in desc_lower:
            return DeviceCategory.MOTHERBOARD

        if "fingerprint" in desc_lower:
            return DeviceCategory.FINGERPRINT

        if "touchpad" in desc_lower:
            return DeviceCategory.TOUCHPAD

        return DeviceCategory.OTHER

    def _evaluate_status(
        self,
        category: DeviceCategory,
        vendor_id: str,
        device_id: str,
        driver_in_use: Optional[str],
        kernel_modules: List[str]
    ) -> Tuple[DriverStatus, str]:
        """Assess operational status based on category, vendor and active driver."""
        # NVIDIA GPU Check
        if category == DeviceCategory.GPU and vendor_id == "10de":
            if driver_in_use == "nouveau":
                return (
                    DriverStatus.GENERIC,
                    "Controlador genérico de código abierto 'nouveau' en uso. Recomendado instalar controlador oficial de NVIDIA."
                )
            if driver_in_use and "nvidia" in driver_in_use:
                return (DriverStatus.OK, f"Controlador oficial propietario '{driver_in_use}' activo.")
            if not driver_in_use:
                return (DriverStatus.MISSING, "Sin controlador de GPU asignado. El rendimiento gráfico estará muy limitado.")

        # Non-driver bridges (PCI bridges, host bridge) don't need driver in use
        if category == DeviceCategory.MOTHERBOARD:
            return (DriverStatus.OK, "Controlador de placa base / puente PCI gestionado por el kernel.")

        # If a driver is present
        if driver_in_use:
            return (DriverStatus.OK, f"Controlador del kernel '{driver_in_use}' activo.")

        # Missing driver for hardware that requires one
        if category in (DeviceCategory.GPU, DeviceCategory.WIFI, DeviceCategory.ETHERNET, DeviceCategory.AUDIO):
            mods_hint = f" (Módulos potenciales: {', '.join(kernel_modules)})" if kernel_modules else ""
            return (DriverStatus.MISSING, f"Sin controlador asignado. El dispositivo no está operativo{mods_hint}.")

        return (DriverStatus.OK, "Dispositivo reconocido por el kernel.")

    def _detect_via_sysfs(self) -> List[Device]:
        """Pure sysfs detection fallback without requiring any external tools."""
        devices: List[Device] = []
        if not self.SYSFS_PCI_PATH.is_dir():
            return devices

        for dev_dir in sorted(self.SYSFS_PCI_PATH.iterdir()):
            try:
                slot = dev_dir.name
                vendor_file = dev_dir / "vendor"
                device_file = dev_dir / "device"
                class_file = dev_dir / "class"

                if not (vendor_file.is_file() and device_file.is_file()):
                    continue

                vendor_id = vendor_file.read_text().strip().lower().replace("0x", "")
                device_id = device_file.read_text().strip().lower().replace("0x", "")
                class_hex = ""
                if class_file.is_file():
                    class_hex = class_file.read_text().strip().lower().replace("0x", "")[:4]

                driver_in_use: Optional[str] = None
                driver_symlink = dev_dir / "driver"
                if driver_symlink.is_symlink():
                    driver_in_use = driver_symlink.resolve().name

                subsys_vendor_id: Optional[str] = None
                subsys_device_id: Optional[str] = None
                subsys_v_file = dev_dir / "subsystem_vendor"
                subsys_d_file = dev_dir / "subsystem_device"
                if subsys_v_file.is_file():
                    subsys_vendor_id = subsys_v_file.read_text().strip().lower().replace("0x", "")
                if subsys_d_file.is_file():
                    subsys_device_id = subsys_d_file.read_text().strip().lower().replace("0x", "")

                category = self._categorize_pci(class_hex, "", "")
                status, status_msg = self._evaluate_status(category, vendor_id, device_id, driver_in_use, [])

                dev = Device(
                    id=f"pci:{slot}",
                    bus_type="pci",
                    category=category,
                    vendor=f"PCI Vendor [{vendor_id}]",
                    model=f"PCI Device [{device_id}]",
                    vendor_id=vendor_id,
                    device_id=device_id,
                    subsystem_vendor_id=subsys_vendor_id,
                    subsystem_device_id=subsys_device_id,
                    driver_in_use=driver_in_use,
                    kernel_modules=[],
                    status=status,
                    status_message=status_msg,
                    raw_info={"slot": slot, "class_code": class_hex}
                )
                devices.append(dev)
            except Exception as e:
                logger.debug("Failed parsing sysfs entry %s: %s", dev_dir, e)

        return devices
