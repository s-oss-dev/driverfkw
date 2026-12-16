"""Pacman Package Manager Implementation (Arch Linux, Manjaro, EndeavourOS)."""

from __future__ import annotations
import logging
import platform
import shutil
import subprocess
from typing import List, Optional

from driverfkw.distro.base import PackageManagerBase

logger = logging.getLogger(__name__)


class PacmanPackageManager(PackageManagerBase):
    """Package manager for Arch Linux and derived distributions."""

    @property
    def name(self) -> str:
        return "pacman"

    def is_available(self) -> bool:
        return shutil.which("pacman") is not None

    def is_package_installed(self, package_name: str) -> bool:
        if not shutil.which("pacman"):
            return False
        try:
            res = subprocess.run(
                ["pacman", "-Q", package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return res.returncode == 0
        except Exception:
            return False

    def get_package_version(self, package_name: str) -> Optional[str]:
        if not shutil.which("pacman"):
            return None
        try:
            res = subprocess.run(
                ["pacman", "-Q", package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                parts = res.stdout.strip().split()
                if len(parts) >= 2:
                    return parts[1]
        except Exception:
            pass
        return None

    def build_install_command(self, packages: List[str]) -> List[str]:
        return ["pacman", "-S", "--noconfirm", "--needed"] + packages

    def build_remove_command(self, packages: List[str]) -> List[str]:
        return ["pacman", "-R", "--noconfirm"] + packages

    def get_refresh_command(self) -> List[str]:
        return ["pacman", "-Sy"]

    def detect_kernel_package(self) -> str:
        """Determines the kernel package matching the running kernel."""
        kernel_release = platform.release().lower()
        if "zen" in kernel_release:
            return "linux-zen"
        if "lts" in kernel_release:
            return "linux-lts"
        if "hardened" in kernel_release:
            return "linux-hardened"
        return "linux"

    def detect_nvidia_package(self) -> str:
        """In Arch, standard 'linux' can use 'nvidia', but custom/zen/lts/dkms kernels should use 'nvidia-dkms'."""
        kpkg = self.detect_kernel_package()
        if kpkg == "linux":
            return "nvidia"
        return "nvidia-dkms"
