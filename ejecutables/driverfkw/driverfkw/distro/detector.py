"""Distribution detection from /etc/os-release."""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


@dataclass
class DistroInfo:
    """Represents detected Linux distribution details."""
    id: str                 # e.g. "ubuntu", "debian", "fedora", "arch", "manjaro", "opensuse-tumbleweed"
    family: str             # "debian", "fedora", "arch", "suse", "generic"
    name: str               # "Ubuntu", "Fedora Linux", "Arch Linux", "Debian GNU/Linux"
    version_id: str         # "24.04", "40", "13", etc.
    codename: str           # "noble", "trixie", "bookworm"
    pretty_name: str        # Formatted string for UI display

    @property
    def is_debian_based(self) -> bool:
        return self.family == "debian"

    @property
    def is_fedora_based(self) -> bool:
        return self.family == "fedora"

    @property
    def is_arch_based(self) -> bool:
        return self.family == "arch"

    @property
    def is_suse_based(self) -> bool:
        return self.family == "suse"


class DistroDetector:
    """Parses /etc/os-release to detect the running Linux distribution."""

    DEFAULT_OS_RELEASE = Path("/etc/os-release")
    FALLBACK_OS_RELEASE = Path("/usr/lib/os-release")

    @classmethod
    def detect(cls, custom_path: Optional[Path] = None) -> DistroInfo:
        target_path = custom_path
        if target_path is None:
            if cls.DEFAULT_OS_RELEASE.is_file():
                target_path = cls.DEFAULT_OS_RELEASE
            elif cls.FALLBACK_OS_RELEASE.is_file():
                target_path = cls.FALLBACK_OS_RELEASE

        props: Dict[str, str] = {}
        if target_path and target_path.is_file():
            try:
                for line in target_path.read_text().splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    parts = line.split("=", 1)
                    k = parts[0].strip()
                    v = parts[1].strip().strip('"').strip("'")
                    props[k] = v
            except Exception:
                pass

        distro_id = props.get("ID", "generic").lower()
        id_like = props.get("ID_LIKE", "").lower().split()
        name = props.get("NAME", "Linux")
        version_id = props.get("VERSION_ID", "")
        codename = props.get("VERSION_CODENAME", "")
        pretty_name = props.get("PRETTY_NAME", name)

        family = "generic"
        if distro_id in ("ubuntu", "debian", "linuxmint", "pop", "elementary", "zorin") or any(
            x in id_like for x in ("debian", "ubuntu")
        ):
            family = "debian"
        elif distro_id in ("fedora", "rhel", "centos", "almalinux", "rocky", "nobara") or any(
            x in id_like for x in ("fedora", "rhel")
        ):
            family = "fedora"
        elif distro_id in ("arch", "manjaro", "endeavouros", "garuda", "cachyos") or "arch" in id_like:
            family = "arch"
        elif distro_id in ("opensuse", "opensuse-leap", "opensuse-tumbleweed", "sles") or any(
            x in id_like for x in ("suse", "opensuse")
        ):
            family = "suse"

        return DistroInfo(
            id=distro_id,
            family=family,
            name=name,
            version_id=version_id,
            codename=codename,
            pretty_name=pretty_name,
        )
