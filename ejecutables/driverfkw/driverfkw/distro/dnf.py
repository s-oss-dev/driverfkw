"""DNF Package Manager Implementation (Fedora, RHEL, Rocky, AlmaLinux)."""

from __future__ import annotations
import logging
import shutil
import subprocess
from typing import List, Optional

from driverfkw.distro.base import PackageManagerBase

logger = logging.getLogger(__name__)


class DnfPackageManager(PackageManagerBase):
    """Package manager for Fedora and RPM-based distributions."""

    @property
    def name(self) -> str:
        return "dnf"

    def is_available(self) -> bool:
        return shutil.which("dnf") is not None or shutil.which("rpm") is not None

    def is_package_installed(self, package_name: str) -> bool:
        if not shutil.which("rpm"):
            return False
        try:
            res = subprocess.run(
                ["rpm", "-q", package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return res.returncode == 0
        except Exception:
            return False

    def get_package_version(self, package_name: str) -> Optional[str]:
        if not shutil.which("rpm"):
            return None
        try:
            res = subprocess.run(
                ["rpm", "-q", "--queryformat", "%{VERSION}-%{RELEASE}", package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
        return None

    def build_install_command(self, packages: List[str]) -> List[str]:
        return ["dnf", "install", "-y"] + packages

    def build_remove_command(self, packages: List[str]) -> List[str]:
        return ["dnf", "remove", "-y"] + packages

    def get_refresh_command(self) -> List[str]:
        return ["dnf", "makecache"]

    def has_rpmfusion_nonfree(self) -> bool:
        """Check if RPM Fusion non-free is enabled (needed for NVIDIA & Broadcom)."""
        if not shutil.which("dnf"):
            return False
        try:
            proc = subprocess.run(
                ["dnf", "repolist", "enabled"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return "rpmfusion-nonfree" in proc.stdout
        except Exception:
            return False
