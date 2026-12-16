"""Distribution detection and package manager abstraction."""

from __future__ import annotations
from typing import Optional

from .base import PackageManagerBase
from .detector import DistroDetector, DistroInfo
from .apt import AptPackageManager
from .dnf import DnfPackageManager
from .pacman import PacmanPackageManager
from .zypper import ZypperPackageManager


def get_package_manager(distro_info: Optional[DistroInfo] = None) -> PackageManagerBase:
    """Instantiate the appropriate package manager for the current or specified distro."""
    info = distro_info or DistroDetector.detect()

    if info.family == "debian":
        return AptPackageManager()
    if info.family == "fedora":
        return DnfPackageManager()
    if info.family == "arch":
        return PacmanPackageManager()
    if info.family == "suse":
        return ZypperPackageManager()

    # Fallback to whatever binary is found on PATH
    if AptPackageManager().is_available():
        return AptPackageManager()
    if DnfPackageManager().is_available():
        return DnfPackageManager()
    if PacmanPackageManager().is_available():
        return PacmanPackageManager()
    if ZypperPackageManager().is_available():
        return ZypperPackageManager()

    # Default fallback to Apt
    return AptPackageManager()


__all__ = [
    "DistroInfo",
    "DistroDetector",
    "PackageManagerBase",
    "AptPackageManager",
    "DnfPackageManager",
    "PacmanPackageManager",
    "ZypperPackageManager",
    "get_package_manager",
]
