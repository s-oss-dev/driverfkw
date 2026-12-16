"""Base class for hardware detectors."""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List
from driverfkw.models.device import Device


class BaseDetector(ABC):
    """Abstract base class for hardware detection backends."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the detector."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the required detection tools or sysfs paths are accessible."""
        pass

    @abstractmethod
    def detect(self) -> List[Device]:
        """Detect and return a list of devices."""
        pass
