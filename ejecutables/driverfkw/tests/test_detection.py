"""Unit tests for hardware detection modules."""

from __future__ import annotations
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

from driverfkw.models.device import DeviceCategory, DriverStatus
from driverfkw.detection.pci import PCIDetector
from driverfkw.detection.usb import USBDetector
from driverfkw.detection.dmi import DMIDetector
from driverfkw.detection.cpu import CPUDetector
from driverfkw.detection.engine import HardwareScanner

SAMPLE_LSPCI_OUTPUT = """00:00.0 Host bridge [0600]: Intel Corporation 12th Gen Core Processor Host Bridge/DRAM Registers [8086:4629] (rev 02)
\tSubsystem: Hewlett-Packard Company Device [103c:8a4f]
00:02.0 VGA compatible controller [0300]: Intel Corporation Alder Lake-P GT1 [UHD Graphics] [8086:46a3] (rev 0c)
\tDeviceName:  Onboard IGD
\tSubsystem: Hewlett-Packard Company Device [103c:8a4f]
\tKernel driver in use: i915
\tKernel modules: i915, xe
01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GA106 [GeForce RTX 3060] [10de:2504] (rev a1)
\tSubsystem: Micro-Star International Co., Ltd. [MSI] Device [1462:3973]
\tKernel driver in use: nouveau
\tKernel modules: nouveau, nvidia_drm, nvidia
02:00.0 Network controller [0280]: Broadcom Inc. and subsidiaries BCM4360 802.11ac Wireless Network Adapter [14e4:43a0] (rev 03)
\tSubsystem: Apple Inc. AirPort Extreme [106b:0111]
\tKernel modules: bcma, wl
03:00.0 Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168/8411 PCI Express Gigabit Ethernet Controller [10ec:8168] (rev 15)
\tSubsystem: Hewlett-Packard Company Device [103c:8a4f]
\tKernel driver in use: r8169
\tKernel modules: r8169
04:00.0 Non-Volatile memory controller [0108]: Samsung Electronics Co Ltd NVMe SSD Controller PM9A1/980PRO [144d:a80a]
\tSubsystem: Samsung Electronics Co Ltd Device [144d:a801]
\tKernel driver in use: nvme
"""

SAMPLE_LSUSB_OUTPUT = """Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 003 Device 002: ID 30fa:0301 USB OPTICAL MOUSE
Bus 003 Device 003: ID 30c9:0069 HP Wide Vision HD Camera
Bus 003 Device 004: ID 0bda:b812 Realtek Semiconductor Corp. RTL88x2bu [AC1200 Techkey]
"""


class TestHardwareDetection(unittest.TestCase):

    def test_pci_parsing_categories_and_status(self):
        detector = PCIDetector()
        devices = detector._detect_via_lspci(custom_output=SAMPLE_LSPCI_OUTPUT)

        self.assertEqual(len(devices), 6)

        # 1. Host Bridge
        host_bridge = devices[0]
        self.assertEqual(host_bridge.category, DeviceCategory.MOTHERBOARD)
        self.assertEqual(host_bridge.hw_id, "8086:4629")

        # 2. Intel GPU
        intel_gpu = devices[1]
        self.assertEqual(intel_gpu.category, DeviceCategory.GPU)
        self.assertEqual(intel_gpu.hw_id, "8086:46a3")
        self.assertEqual(intel_gpu.driver_in_use, "i915")
        self.assertEqual(intel_gpu.status, DriverStatus.OK)

        # 3. NVIDIA GPU with nouveau
        nvidia_gpu = devices[2]
        self.assertEqual(nvidia_gpu.category, DeviceCategory.GPU)
        self.assertEqual(nvidia_gpu.hw_id, "10de:2504")
        self.assertEqual(nvidia_gpu.driver_in_use, "nouveau")
        self.assertEqual(nvidia_gpu.status, DriverStatus.GENERIC)
        self.assertIn("nouveau", nvidia_gpu.status_message)

        # 4. Broadcom WiFi without active driver
        broadcom_wifi = devices[3]
        self.assertEqual(broadcom_wifi.category, DeviceCategory.WIFI)
        self.assertEqual(broadcom_wifi.hw_id, "14e4:43a0")
        self.assertIsNone(broadcom_wifi.driver_in_use)
        self.assertEqual(broadcom_wifi.status, DriverStatus.MISSING)

        # 5. Realtek Ethernet
        ethernet = devices[4]
        self.assertEqual(ethernet.category, DeviceCategory.ETHERNET)
        self.assertEqual(ethernet.driver_in_use, "r8169")
        self.assertEqual(ethernet.status, DriverStatus.OK)

        # 6. NVMe Storage
        nvme = devices[5]
        self.assertEqual(nvme.category, DeviceCategory.STORAGE)
        self.assertEqual(nvme.driver_in_use, "nvme")
        self.assertEqual(nvme.status, DriverStatus.OK)

    def test_usb_lsusb_parsing(self):
        detector = USBDetector()
        devices = detector._detect_via_lsusb(custom_output=SAMPLE_LSUSB_OUTPUT)

        # Root hub 1d6b should be ignored
        self.assertEqual(len(devices), 3)

        # Camera
        cam = next((d for d in devices if d.hw_id == "30c9:0069"), None)
        self.assertIsNotNone(cam)
        self.assertEqual(cam.category, DeviceCategory.WEBCAM)

        # Realtek WiFi
        wifi = next((d for d in devices if d.hw_id == "0bda:b812"), None)
        self.assertIsNotNone(wifi)
        self.assertEqual(wifi.category, DeviceCategory.WIFI)

    def test_hardware_scanner_aggregation(self):
        mock_pci = MagicMock(spec=PCIDetector)
        mock_pci.name = "pci"
        mock_pci.is_available.return_value = True
        mock_pci.detect.return_value = PCIDetector()._detect_via_lspci(custom_output=SAMPLE_LSPCI_OUTPUT)

        scanner = HardwareScanner(detectors=[mock_pci])
        devices = scanner.scan()

        self.assertEqual(len(devices), 6)
        attention = scanner.get_needing_attention()
        # Should include NVIDIA (GENERIC) and Broadcom (MISSING)
        self.assertEqual(len(attention), 2)

        report_json = scanner.generate_report_json()
        self.assertIn("10de:2504", report_json)
        self.assertIn("needing_attention", report_json)

        report_txt = scanner.generate_report_text()
        self.assertIn("INFORME DE HARDWARE", report_txt)
        self.assertIn("Realtek", report_txt)


if __name__ == "__main__":
    unittest.main()
