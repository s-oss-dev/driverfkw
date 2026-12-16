"""USB Hardware Detector using /sys/bus/usb and lsusb/udevadm."""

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


class USBDetector(BaseDetector):
    """Detects USB devices via sysfs with enrichment from lsusb / udevadm."""

    SYSFS_USB_PATH = Path("/sys/bus/usb/devices")

    @property
    def name(self) -> str:
        return "usb"

    def is_available(self) -> bool:
        return self.SYSFS_USB_PATH.is_dir() or shutil.which("lsusb") is not None

    def detect(self) -> List[Device]:
        devices: List[Device] = []
        if self.SYSFS_USB_PATH.is_dir():
            devices = self._detect_via_sysfs()
        elif shutil.which("lsusb"):
            devices = self._detect_via_lsusb()
        return devices

    def _detect_via_sysfs(self) -> List[Device]:
        devices: List[Device] = []
        if not self.SYSFS_USB_PATH.is_dir():
            return devices

        for dev_path in sorted(self.SYSFS_USB_PATH.iterdir()):
            name = dev_path.name
            if ":" in name:
                continue

            id_vendor_file = dev_path / "idVendor"
            id_product_file = dev_path / "idProduct"

            if not (id_vendor_file.is_file() and id_product_file.is_file()):
                continue

            try:
                vendor_id = id_vendor_file.read_text().strip().lower()
                device_id = id_product_file.read_text().strip().lower()

                if vendor_id == "1d6b":
                    continue

                manufacturer = ""
                mfg_file = dev_path / "manufacturer"
                if mfg_file.is_file():
                    manufacturer = mfg_file.read_text().strip()

                product = ""
                prod_file = dev_path / "product"
                if prod_file.is_file():
                    product = prod_file.read_text().strip()

                driver_in_use, interface_classes = self._inspect_interfaces(dev_path)

                category = self._categorize_usb(vendor_id, device_id, manufacturer, product, interface_classes)
                status, status_msg = self._evaluate_status(category, driver_in_use)

                vendor_display = manufacturer or f"USB Vendor [{vendor_id}]"
                model_display = product or f"USB Device [{device_id}]"

                devices.append(
                    Device(
                        id=f"usb:{name}",
                        bus_type="usb",
                        category=category,
                        vendor=vendor_display,
                        model=model_display,
                        vendor_id=vendor_id,
                        device_id=device_id,
                        driver_in_use=driver_in_use,
                        kernel_modules=[driver_in_use] if driver_in_use else [],
                        status=status,
                        status_message=status_msg,
                        raw_info={
                            "sysfs_name": name,
                            "manufacturer": manufacturer,
                            "product": product,
                            "interface_classes": interface_classes,
                        }
                    )
                )
            except Exception as e:
                logger.debug("Failed inspecting USB device %s: %s", dev_path, e)

        return devices

    def _inspect_interfaces(self, dev_path: Path) -> Tuple[Optional[str], List[str]]:
        """Find bound drivers and class codes across USB interfaces."""
        active_driver: Optional[str] = None
        classes: List[str] = []

        prefix = f"{dev_path.name}:"
        for sub_dir in dev_path.parent.glob(f"{prefix}*"):
            if not sub_dir.is_dir():
                continue

            b_class_file = sub_dir / "bInterfaceClass"
            if b_class_file.is_file():
                classes.append(b_class_file.read_text().strip().lower())

            drv_link = sub_dir / "driver"
            if drv_link.is_symlink() and not active_driver:
                try:
                    active_driver = drv_link.resolve().name
                except Exception:
                    pass

        if not active_driver:
            dev_drv = dev_path / "driver"
            if dev_drv.is_symlink():
                try:
                    name = dev_drv.resolve().name
                    if name != "usb":
                        active_driver = name
                except Exception:
                    pass

        return active_driver, classes

    def _categorize_usb(
        self,
        vendor_id: str,
        device_id: str,
        manufacturer: str,
        product: str,
        interface_classes: List[str]
    ) -> DeviceCategory:
        text = f"{manufacturer} {product}".lower()

        if "e0" in interface_classes or "bluetooth" in text or "bt" in text:
            return DeviceCategory.BLUETOOTH

        if "0e" in interface_classes or "camera" in text or "webcam" in text or "video" in text:
            return DeviceCategory.WEBCAM

        if "07" in interface_classes or "printer" in text or "scanner" in text:
            return DeviceCategory.PRINTER_SCANNER

        if "01" in interface_classes or "audio" in text or "headset" in text or "microphone" in text or "sound" in text:
            return DeviceCategory.AUDIO

        if any(w in text for w in ("fingerprint", "validity", "goodix", "elan", "synaptics")):
            return DeviceCategory.FINGERPRINT

        wifi_keywords = (
            "802.11", "wifi", "wi-fi", "wlan", "wireless_device", "wireless lan",
            "rtl88", "rtl8192", "rtl8188", "mt76", "rt2800", "rt3070", "ar9271", "ath9k"
        )
        if any(w in text for w in wifi_keywords):
            return DeviceCategory.WIFI

        if "touchpad" in text or "trackpoint" in text:
            return DeviceCategory.TOUCHPAD

        return DeviceCategory.OTHER

    def _evaluate_status(self, category: DeviceCategory, driver_in_use: Optional[str]) -> Tuple[DriverStatus, str]:
        if driver_in_use:
            return (DriverStatus.OK, f"Controlador del kernel '{driver_in_use}' activo.")

        if category in (DeviceCategory.WIFI, DeviceCategory.WEBCAM, DeviceCategory.BLUETOOTH, DeviceCategory.FINGERPRINT):
            return (DriverStatus.MISSING, "Sin controlador activo para este periférico.")

        return (DriverStatus.OK, "Dispositivo USB reconocido.")

    def _detect_via_lsusb(self, custom_output: Optional[str] = None) -> List[Device]:
        """Fallback parser for lsusb."""
        if custom_output is None:
            cmd = ["lsusb"]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            output = proc.stdout
        else:
            output = custom_output

        devices: List[Device] = []
        regex = re.compile(r"Bus\s+(\d+)\s+Device\s+(\d+):\s+ID\s+([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\s*(.*)")

        for line in output.splitlines():
            m = regex.match(line.strip())
            if not m:
                continue
            bus, dev_num, vid, pid, desc = m.groups()
            vid = vid.lower()
            pid = pid.lower()
            if vid == "1d6b":
                continue

            category = self._categorize_usb(vid, pid, "", desc, [])
            status, msg = self._evaluate_status(category, None)

            devices.append(
                Device(
                    id=f"usb:{bus}-{dev_num}",
                    bus_type="usb",
                    category=category,
                    vendor=f"Vendor [{vid}]",
                    model=desc or f"Device [{pid}]",
                    vendor_id=vid,
                    device_id=pid,
                    driver_in_use=None,
                    status=status,
                    status_message=msg,
                    raw_info={"bus": bus, "device_num": dev_num, "desc": desc}
                )
            )

        return devices
