"""Unit tests for distro detection, database lookups, and recommendation engine."""

from __future__ import annotations
import unittest
from pathlib import Path

from driverfkw.distro.detector import DistroDetector, DistroInfo
from driverfkw.distro.apt import AptPackageManager
from driverfkw.distro.dnf import DnfPackageManager
from driverfkw.distro.pacman import PacmanPackageManager
from driverfkw.distro.zypper import ZypperPackageManager
from driverfkw.database.repository import DriverDatabase
from driverfkw.models.device import Device, DeviceCategory, DriverStatus
from driverfkw.models.recommendation import ActionType
from driverfkw.recommendation.engine import RecommendationEngine


class TestDistroAndRecommendations(unittest.TestCase):

    def test_distro_detection_families(self):
        # 1. Ubuntu sample
        ubuntu_os_release = Path("/tmp/test_os_release_ubuntu")
        ubuntu_os_release.write_text('ID=ubuntu\nID_LIKE=debian\nNAME="Ubuntu"\nVERSION_ID="24.04"\n')
        info = DistroDetector.detect(ubuntu_os_release)
        self.assertEqual(info.family, "debian")
        self.assertEqual(info.id, "ubuntu")
        self.assertTrue(info.is_debian_based)

        # 2. Fedora sample
        fedora_os_release = Path("/tmp/test_os_release_fedora")
        fedora_os_release.write_text('ID=fedora\nNAME="Fedora Linux"\nVERSION_ID="40"\n')
        info_fedora = DistroDetector.detect(fedora_os_release)
        self.assertEqual(info_fedora.family, "fedora")
        self.assertEqual(info_fedora.id, "fedora")
        self.assertTrue(info_fedora.is_fedora_based)

        # 3. Arch sample
        arch_os_release = Path("/tmp/test_os_release_arch")
        arch_os_release.write_text('ID=arch\nNAME="Arch Linux"\n')
        info_arch = DistroDetector.detect(arch_os_release)
        self.assertEqual(info_arch.family, "arch")
        self.assertEqual(info_arch.id, "arch")
        self.assertTrue(info_arch.is_arch_based)

    def test_package_manager_commands(self):
        # APT
        apt = AptPackageManager()
        cmd = apt.build_install_command(["nvidia-driver-550"])
        self.assertEqual(cmd, ["apt-get", "install", "-y", "--no-install-recommends", "nvidia-driver-550"])

        # DNF
        dnf = DnfPackageManager()
        cmd = dnf.build_install_command(["akmod-nvidia"])
        self.assertEqual(cmd, ["dnf", "install", "-y", "akmod-nvidia"])

        # Pacman
        pacman = PacmanPackageManager()
        cmd = pacman.build_install_command(["nvidia-dkms"])
        self.assertEqual(cmd, ["pacman", "-S", "--noconfirm", "--needed", "nvidia-dkms"])

        # Zypper
        zypper = ZypperPackageManager()
        cmd = zypper.build_install_command(["x11-video-nvidiaG06"])
        self.assertEqual(cmd, ["zypper", "--non-interactive", "install", "--auto-agree-with-licenses", "x11-video-nvidiaG06"])

    def test_database_lookups(self):
        db = DriverDatabase()
        # PCI NVIDIA
        nv_entry = db.find_entry("pci", "10de:2504")
        self.assertIsNotNone(nv_entry)
        self.assertEqual(nv_entry["category"], "gpu")
        self.assertIn("ubuntu", nv_entry["packages"])

        # PCI Broadcom BCM4360
        bcm_entry = db.find_entry("pci", "14e4:43a0")
        self.assertIsNotNone(bcm_entry)
        self.assertEqual(bcm_entry["category"], "wifi")

        # USB Realtek
        usb_entry = db.find_entry("usb", "0bda:b812")
        self.assertIsNotNone(usb_entry)
        self.assertEqual(usb_entry["category"], "wifi")

    def test_recommendation_engine_nvidia_on_fedora(self):
        fedora_info = DistroInfo(
            id="fedora", family="fedora", name="Fedora", version_id="40", codename="", pretty_name="Fedora 40"
        )
        engine = RecommendationEngine(distro_info=fedora_info, package_manager=DnfPackageManager())

        device_nv = Device(
            id="pci:0000:01:00.0",
            bus_type="pci",
            category=DeviceCategory.GPU,
            vendor="NVIDIA",
            model="GeForce RTX 3060",
            vendor_id="10de",
            device_id="2504",
            driver_in_use="nouveau",
            status=DriverStatus.GENERIC,
        )

        rec = engine.evaluate(device_nv)
        self.assertIsNotNone(rec)
        self.assertIn("akmod-nvidia", rec.install_action.packages)
        self.assertTrue(rec.install_action.reboot_required)
        self.assertTrue(rec.install_action.requires_dkms)
        self.assertIsNotNone(rec.install_action.conflicts_warning)
        self.assertEqual(rec.install_action.commands[0], ["dnf", "install", "-y", "akmod-nvidia", "xorg-x11-drv-nvidia-cuda"])

    def test_recommendation_engine_broadcom_on_ubuntu(self):
        ubuntu_info = DistroInfo(
            id="ubuntu", family="debian", name="Ubuntu", version_id="24.04", codename="noble", pretty_name="Ubuntu 24.04"
        )
        engine = RecommendationEngine(distro_info=ubuntu_info, package_manager=AptPackageManager())

        device_bcm = Device(
            id="pci:0000:02:00.0",
            bus_type="pci",
            category=DeviceCategory.WIFI,
            vendor="Broadcom",
            model="BCM4360",
            vendor_id="14e4",
            device_id="43a0",
            driver_in_use=None,
            status=DriverStatus.MISSING,
        )

        rec = engine.evaluate(device_bcm)
        self.assertIsNotNone(rec)
        self.assertIn("bcmwl-kernel-source", rec.install_action.packages)
        self.assertEqual(rec.install_action.commands[0][:4], ["apt-get", "install", "-y", "--no-install-recommends"])

    def test_recommendation_engine_fwupd_update(self):
        engine = RecommendationEngine()
        dev_fw = Device(
            id="fwupd:sys_firmware",
            bus_type="fwupd",
            category=DeviceCategory.FIRMWARE,
            vendor="Lenovo",
            model="System Firmware",
            vendor_id="fwupd",
            device_id="sys1234",
            driver_in_use="fwupd",
            status=DriverStatus.UPDATABLE,
            raw_info={"device_id": "sys1234", "current_version": "1.0", "update_version": "1.2"},
        )

        rec = engine.evaluate(dev_fw)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.install_action.action_type, ActionType.FWUPD_UPDATE)
        self.assertEqual(rec.install_action.commands[0], ["fwupdmgr", "update", "-y", "sys1234"])


if __name__ == "__main__":
    unittest.main()
