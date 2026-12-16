"""Unit tests for GTK3 user interface components."""

from __future__ import annotations
import unittest
from unittest.mock import MagicMock

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from driverfkw.models.device import Device, DeviceCategory, DriverStatus
from driverfkw.models.recommendation import DriverRecommendation, InstallAction, ActionType, PackageSpec
from driverfkw.ui.device_row import DeviceRow
from driverfkw.ui.detail_view import DetailView
from driverfkw.ui.window import MainWindow


class TestGTK3UI(unittest.TestCase):

    def setUp(self):
        # Initialize GTK in headless/test mode if needed
        Gtk.init_check()

    def test_device_row_creation(self):
        dev = Device(
            id="pci:00:02.0",
            bus_type="pci",
            category=DeviceCategory.GPU,
            vendor="Intel",
            model="Alder Lake UHD Graphics",
            vendor_id="8086",
            device_id="46a3",
            driver_in_use="i915",
            status=DriverStatus.OK,
        )
        row = DeviceRow(dev)
        self.assertIsNotNone(row)
        self.assertEqual(row.device.hw_id, "8086:46a3")

    def test_detail_view_display(self):
        dev = Device(
            id="pci:01:00.0",
            bus_type="pci",
            category=DeviceCategory.GPU,
            vendor="NVIDIA",
            model="GeForce RTX 3060",
            vendor_id="10de",
            device_id="2504",
            driver_in_use="nouveau",
            status=DriverStatus.GENERIC,
        )
        rec = DriverRecommendation(
            device_id=dev.id,
            recommended_driver_name="NVIDIA Driver 550",
            description="Controlador oficial",
            current_driver="nouveau",
            is_upgrade=True,
            is_proprietary=True,
            package_spec=PackageSpec(packages_to_install=["nvidia-driver-550"]),
            install_action=InstallAction(
                action_type=ActionType.INSTALL_PACKAGES,
                title="Instalar",
                description="Desc",
                packages=["nvidia-driver-550"],
            ),
        )
        detail = DetailView()
        detail.display_device(dev, rec)
        self.assertEqual(detail.current_recommendation.recommended_driver_name, "NVIDIA Driver 550")


if __name__ == "__main__":
    unittest.main()
