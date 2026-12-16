"""Driver recommendation and installation models."""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


class ActionType(str, Enum):
    INSTALL_PACKAGES = "install_packages"
    REMOVE_PACKAGES = "remove_packages"
    FWUPD_UPDATE = "fwupd_update"
    CUSTOM_SCRIPT = "custom_script"


@dataclass
class PackageSpec:
    """Specification of packages to install/remove."""
    packages_to_install: List[str] = field(default_factory=list)
    packages_to_remove: List[str] = field(default_factory=list)
    repositories_needed: List[str] = field(default_factory=list)
    requires_dkms: bool = False
    reboot_required: bool = False
    service_to_restart: Optional[str] = None
    kernel_module_to_load: Optional[str] = None


@dataclass
class InstallAction:
    """Executable action representing the driver installation steps."""
    action_type: ActionType
    title: str
    description: str
    commands: List[List[str]] = field(default_factory=list)
    packages: List[str] = field(default_factory=list)
    reboot_required: bool = False
    requires_dkms: bool = False
    requires_root: bool = True
    secure_boot_warning: bool = False
    conflicts_warning: Optional[str] = None
    extra_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DriverRecommendation:
    """Complete recommendation for a specific device."""
    device_id: str
    recommended_driver_name: str
    description: str
    current_driver: Optional[str]
    is_upgrade: bool
    is_proprietary: bool
    package_spec: PackageSpec
    install_action: InstallAction
    source_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["install_action"]["action_type"] = self.install_action.action_type.value
        return d
