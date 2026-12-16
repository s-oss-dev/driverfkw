"""Driver Recommendation Engine."""

from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional

from driverfkw.database.repository import DriverDatabase
from driverfkw.distro.base import PackageManagerBase
from driverfkw.distro.detector import DistroDetector, DistroInfo
from driverfkw.distro.apt import AptPackageManager
from driverfkw.distro.pacman import PacmanPackageManager
from driverfkw.models.device import Device, DeviceCategory, DriverStatus
from driverfkw.models.recommendation import (
    ActionType,
    DriverRecommendation,
    InstallAction,
    PackageSpec,
)

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Evaluates devices against hardware database and distro packages to produce actionable recommendations."""

    def __init__(
        self,
        database: Optional[DriverDatabase] = None,
        distro_info: Optional[DistroInfo] = None,
        package_manager: Optional[PackageManagerBase] = None,
    ):
        self.db = database or DriverDatabase()
        self.distro = distro_info or DistroDetector.detect()
        from driverfkw.distro import get_package_manager
        self.pkg_manager = package_manager or get_package_manager(self.distro)

    def evaluate(self, device: Device) -> Optional[DriverRecommendation]:
        """Evaluate a device and generate a recommendation if applicable."""
        # 1. Firmware update via fwupd
        if device.category == DeviceCategory.FIRMWARE and device.status == DriverStatus.UPDATABLE:
            return self._recommend_fwupd_update(device)

        # 2. Check if device has an entry in drivers_db
        db_entry = self.db.find_entry(device.bus_type, device.hw_id)
        if not db_entry:
            return None

        # Resolve packages for current distro
        packages = self._resolve_packages_for_distro(db_entry)
        if not packages:
            return None

        # Check if already installed
        already_installed = all(self.pkg_manager.is_package_installed(p) for p in packages)

        # If it's already installed and status is OK, no pending recommendation needed
        if already_installed and device.status == DriverStatus.OK:
            return None

        # Build recommendation
        pkg_spec = PackageSpec(
            packages_to_install=packages,
            requires_dkms=db_entry.get("requires_dkms", False),
            reboot_required=db_entry.get("reboot_required", False),
        )

        install_cmds = [self.pkg_manager.build_install_command(packages)]

        title = f"Instalar {db_entry.get('name', 'Controlador recomendado')}"
        desc = db_entry.get("description_es", db_entry.get("description_en", ""))

        # Check for conflicts
        conflicts_warning = db_entry.get("conflicts_warning") if device.driver_in_use == "nouveau" else None

        action = InstallAction(
            action_type=ActionType.INSTALL_PACKAGES,
            title=title,
            description=desc,
            commands=install_cmds,
            packages=packages,
            reboot_required=pkg_spec.reboot_required,
            requires_dkms=pkg_spec.requires_dkms,
            requires_root=True,
            secure_boot_warning=db_entry.get("secure_boot_warning", False),
            conflicts_warning=conflicts_warning,
            extra_data={"device_id": device.id, "distro": self.distro.id},
        )

        return DriverRecommendation(
            device_id=device.id,
            recommended_driver_name=db_entry.get("name", "Controlador recomendado"),
            description=desc,
            current_driver=device.driver_in_use,
            is_upgrade=(device.status == DriverStatus.GENERIC),
            is_proprietary=db_entry.get("is_proprietary", False),
            package_spec=pkg_spec,
            install_action=action,
            source_notes=f"Base de datos de controladores DriverFKW ({self.distro.name})",
        )

    def _resolve_packages_for_distro(self, db_entry: Dict[str, Any]) -> List[str]:
        """Map distro ID / family to package list, respecting Arch kernel flavors and Ubuntu driver tools."""
        pkg_map = db_entry.get("packages", {})

        if self.distro.id in pkg_map:
            pkgs = list(pkg_map[self.distro.id])
        elif self.distro.family in pkg_map:
            pkgs = list(pkg_map[self.distro.family])
        elif self.distro.is_debian_based and "debian" in pkg_map:
            pkgs = list(pkg_map["debian"])
        elif self.distro.is_fedora_based and "fedora" in pkg_map:
            pkgs = list(pkg_map["fedora"])
        elif self.distro.is_arch_based and "arch" in pkg_map:
            pkgs = list(pkg_map["arch"])
        else:
            return []

        if self.distro.is_arch_based and isinstance(self.pkg_manager, PacmanPackageManager):
            target_nv = self.pkg_manager.detect_nvidia_package()
            if "nvidia-dkms" in pkgs and target_nv == "nvidia":
                pkgs = [target_nv if p == "nvidia-dkms" else p for p in pkgs]

        return pkgs

    def _recommend_fwupd_update(self, device: Device) -> DriverRecommendation:
        """Create recommendation for fwupd device update."""
        raw_info = device.raw_info
        dev_fw_id = raw_info.get("device_id", device.device_id)
        new_version = raw_info.get("update_version", "nueva")
        cur_version = raw_info.get("current_version", "")

        cmd = ["fwupdmgr", "update", "-y", dev_fw_id]
        title = f"Actualizar firmware de {device.model}"
        desc = f"Actualización oficial disponible a través de LVFS/fwupd: versión {cur_version} -> {new_version}."

        action = InstallAction(
            action_type=ActionType.FWUPD_UPDATE,
            title=title,
            description=desc,
            commands=[cmd],
            packages=[],
            reboot_required=True,
            requires_dkms=False,
            requires_root=False,
            secure_boot_warning=False,
            extra_data={"device_id": device.id, "fwupd_device_id": dev_fw_id},
        )

        return DriverRecommendation(
            device_id=device.id,
            recommended_driver_name=f"Firmware {new_version}",
            description=desc,
            current_driver="fwupd",
            is_upgrade=True,
            is_proprietary=True,
            package_spec=PackageSpec(reboot_required=True),
            install_action=action,
            source_notes="Linux Vendor Firmware Service (LVFS) / fwupd",
        )
