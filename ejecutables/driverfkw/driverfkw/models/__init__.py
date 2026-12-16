"""Data models for devices, categories, drivers, and recommendations."""

from __future__ import annotations
from .device import DeviceCategory, DriverStatus, Device
from .recommendation import PackageSpec, InstallAction, DriverRecommendation

__all__ = [
    "DeviceCategory",
    "DriverStatus",
    "Device",
    "PackageSpec",
    "InstallAction",
    "DriverRecommendation",
]
