"""APT Package Manager Implementation (Debian, Ubuntu, Linux Mint, Pop!_OS)."""

from __future__ import annotations
import logging
import os
import shutil
import subprocess
from typing import Dict, List, Optional

from driverfkw.distro.base import PackageManagerBase

logger = logging.getLogger(__name__)


class AptPackageManager(PackageManagerBase):
    """Package manager for Debian/Ubuntu based distributions."""

    @property
    def name(self) -> str:
        return "apt"

    def is_available(self) -> bool:
        return shutil.which("apt-get") is not None and shutil.which("dpkg-query") is not None

    def is_package_installed(self, package_name: str) -> bool:
        """Check if package is installed via dpkg-query."""
        if not shutil.which("dpkg-query"):
            return False
        try:
            res = subprocess.run(
                ["dpkg-query", "-W", "-f=${Status}", package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return "install ok installed" in res.stdout
        except Exception as e:
            logger.debug("Failed querying dpkg for %s: %s", package_name, e)
            return False

    def get_package_version(self, package_name: str) -> Optional[str]:
        if not shutil.which("dpkg-query"):
            return None
        try:
            res = subprocess.run(
                ["dpkg-query", "-W", "-f=${Version}", package_name],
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
        return ["apt-get", "install", "-y", "--no-install-recommends"] + packages

    def build_remove_command(self, packages: List[str]) -> List[str]:
        return ["apt-get", "remove", "-y"] + packages

    def get_refresh_command(self) -> List[str]:
        return ["apt-get", "update"]

    def query_ubuntu_drivers(self) -> Dict[str, str]:
        """Parse `ubuntu-drivers devices` or `ubuntu-drivers list` if available."""
        if not shutil.which("ubuntu-drivers"):
            return {}
        recs: Dict[str, str] = {}
        try:
            proc = subprocess.run(
                ["ubuntu-drivers", "devices"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
            )
            current_model = ""
            for line in proc.stdout.splitlines():
                line = line.strip()
                if line.startswith("model"):
                    current_model = line.split(":", 1)[1].strip()
                elif "recommended" in line and "driver" in line:
                    drv = line.split(":", 1)[1].split("-")[0].strip()
                    if drv and current_model:
                        recs[current_model] = drv
        except Exception as e:
            logger.debug("ubuntu-drivers query failed: %s", e)
        return recs
