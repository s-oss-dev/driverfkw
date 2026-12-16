"""Unit tests for DMI, CPU, and fwupd detection modules."""

from __future__ import annotations
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

from driverfkw.models.device import DeviceCategory, DriverStatus
from driverfkw.detection.dmi import DMIDetector
from driverfkw.detection.cpu import CPUDetector
from driverfkw.detection.fwupd import FwupdDetector


class TestAdditionalDetectors(unittest.TestCase):

    @patch("driverfkw.detection.dmi.DMIDetector.is_available", return_value=True)
    def test_dmi_detector(self, mock_is_available):
        data = {
            "bios_vendor": "American Megatrends Inc.",
            "bios_version": "F.22",
            "bios_date": "08/15/2023",
            "board_vendor": "HP",
            "board_name": "8A4F",
            "board_version": "12.34",
            "sys_vendor": "HP",
            "product_name": "Victus by HP Gaming Laptop",
        }

        def fake_read(self_path, *args, **kwargs):
            name = self_path.name
            return data.get(name, "")

        with patch.object(Path, "read_text", autospec=True, side_effect=fake_read):
            detector = DMIDetector()
            devices = detector.detect()

            self.assertEqual(len(devices), 2)
            motherboard = next(d for d in devices if d.id == "dmi:motherboard")
            bios = next(d for d in devices if d.id == "dmi:bios")

            self.assertEqual(motherboard.vendor, "HP")
            self.assertEqual(motherboard.model, "8A4F")
            self.assertEqual(motherboard.category, DeviceCategory.MOTHERBOARD)

            self.assertEqual(bios.vendor, "American Megatrends Inc.")
            self.assertIn("F.22", bios.model)

    @patch("pathlib.Path.is_file")
    @patch("pathlib.Path.read_text")
    def test_cpu_detector(self, mock_read, mock_is_file):
        mock_is_file.return_value = True
        mock_read.return_value = """processor	: 0
vendor_id	: GenuineIntel
cpu family	: 6
model		: 154
model name	: 12th Gen Intel(R) Core(TM) i5-12450H
stepping	: 3
microcode	: 0x43a
cpu cores	: 8
siblings	: 12
"""
        detector = CPUDetector()
        devices = detector.detect()

        self.assertEqual(len(devices), 1)
        cpu = devices[0]
        self.assertEqual(cpu.category, DeviceCategory.CPU)
        self.assertEqual(cpu.vendor, "Intel")
        self.assertIn("i5-12450H", cpu.model)
        self.assertIn("0x43a", cpu.status_message)

    @patch("shutil.which")
    def test_fwupd_detector(self, mock_which):
        mock_which.return_value = "/usr/bin/fwupdmgr"
        detector = FwupdDetector()

        fake_devices = [
            {
                "DeviceId": "dev1234567890abcdef",
                "Name": "System Firmware",
                "Vendor": "HP",
                "Version": "0.1.2",
                "Guid": ["1234-5678-90ab-cdef"],
            }
        ]
        fake_updates = {
            "dev1234567890abcdef": {
                "Version": "0.1.4",
                "Releases": [{"Version": "0.1.4"}],
            }
        }

        with patch.object(detector, "_query_devices", return_value=fake_devices):
            with patch.object(detector, "_query_updates", return_value=fake_updates):
                devices = detector.detect()
                self.assertEqual(len(devices), 1)
                firmware_dev = devices[0]
                self.assertEqual(firmware_dev.category, DeviceCategory.FIRMWARE)
                self.assertEqual(firmware_dev.status, DriverStatus.UPDATABLE)
                self.assertIn("0.1.4", firmware_dev.status_message)


if __name__ == "__main__":
    unittest.main()
