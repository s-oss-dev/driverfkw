"""Base class for package manager abstraction."""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional


class PackageManagerBase(ABC):
    """Abstract interface for Linux package managers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the package manager (e.g. 'apt', 'dnf', 'pacman', 'zypper')."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if package manager binary is present on the system."""
        pass

    @abstractmethod
    def is_package_installed(self, package_name: str) -> bool:
        """Query if a package is currently installed."""
        pass

    @abstractmethod
    def get_package_version(self, package_name: str) -> Optional[str]:
        """Query currently installed package version."""
        pass

    @abstractmethod
    def build_install_command(self, packages: List[str]) -> List[str]:
        """Construct non-interactive command to install packages."""
        pass

    @abstractmethod
    def build_remove_command(self, packages: List[str]) -> List[str]:
        """Construct non-interactive command to remove packages."""
        pass

    @abstractmethod
    def get_refresh_command(self) -> List[str]:
        """Construct command to refresh repository package cache."""
        pass
