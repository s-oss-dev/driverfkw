"""Zypper Package Manager Implementation (openSUSE Leap and Tumbleweed)."""

from __future__ import annotations
import logging
import shutil
import subprocess
from typing import List, Optional

from driverfkw.distro.base import PackageManagerBase

logger = logging.getLogger(__name__)


class ZypperPackageManager(PackageManagerBase):
    """Package manager for openSUSE distributions."""

    @property
    def name(self) -> str:
        return "zypper"

    def is_available(self) -> bool:
        return shutil.which("zypper") is not None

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
        return ["zypper", "--non-interactive", "install", "--auto-agree-with-licenses"] + packages

    def build_remove_command(self, packages: List[str]) -> List[str]:
        return ["zypper", "--non-interactive", "remove"] + packages

    def get_refresh_command(self) -> List[str]:
        return ["zypper", "refresh"]
