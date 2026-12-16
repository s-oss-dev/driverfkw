"""Security auditing: Secure Boot, MOK, conflicts, and command sanitization."""

from __future__ import annotations
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)


class SecurityAuditor:
    """Performs pre-installation security checks, kernel module audits, and command validation."""

    ALLOWED_BINARIES = {
        "apt-get",
        "dpkg",
        "dnf",
        "rpm",
        "pacman",
        "zypper",
        "fwupdmgr",
        "modprobe",
        "dracut",
        "update-initramfs",
    }

    @staticmethod
    def is_secure_boot_enabled() -> bool:
        """Check if UEFI Secure Boot is active on the system."""
        efivars_dir = Path("/sys/firmware/efi/efivars")
        if efivars_dir.is_dir():
            for p in efivars_dir.glob("SecureBoot-*"):
                try:
                    data = p.read_bytes()
                    if len(data) >= 5 and data[4] == 1:
                        return True
                except Exception:
                    pass

        if shutil.which("mokutil"):
            try:
                res = subprocess.run(
                    ["mokutil", "--sb-state"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    check=False,
                )
                if "SecureBoot enabled" in res.stdout:
                    return True
            except Exception:
                pass

        return False

    @staticmethod
    def is_module_loaded(module_name: str) -> bool:
        """Check if a specific kernel module is currently loaded."""
        modules_file = Path("/proc/modules")
        if modules_file.is_file():
            try:
                for line in modules_file.read_text().splitlines():
                    if line.startswith(f"{module_name} ") or line.startswith(f"{module_name}\t"):
                        return True
            except Exception:
                pass
        return False

    @classmethod
    def audit_installation(
        cls,
        packages: List[str],
        requires_dkms: bool,
        target_driver: str,
        current_driver: Optional[str] = None,
    ) -> List[str]:
        """Audit planned installation and return a list of warnings / prerequisite notices."""
        warnings: List[str] = []

        if requires_dkms and cls.is_secure_boot_enabled():
            warnings.append(
                "ADVERTENCIA DE SECURE BOOT: El sistema tiene UEFI Secure Boot activado y este controlador requiere compilar módulos DKMS. "
                "Durante la instalación se creará una clave MOK (Machine Owner Key). Deberá registrarla ("
                "Enroll MOK) introduciendo una contraseña temporal la próxima vez que reinicie el equipo."
            )

        if "nvidia" in target_driver.lower() and (current_driver == "nouveau" or cls.is_module_loaded("nouveau")):
            warnings.append(
                "CONFLICTO DETECTADO: El controlador genérico de código abierto 'nouveau' está actualmente activo en el kernel. "
                "Para evitar pantallas negras o bloqueos gráficos, el instalador deshabilitará nouveau en modprobe y regenerará el initramfs. "
                "Será IMPRESCINDIBLE reiniciar el equipo una vez finalizada la instalación."
            )

        return warnings

    @classmethod
    def validate_command(cls, cmd: List[str]) -> bool:
        """Strictly validate command list against allowed executables and dangerous shell meta-characters."""
        if not cmd:
            return False

        executable = Path(cmd[0]).name
        if executable == "pkexec":
            if len(cmd) < 2:
                return False
            executable = Path(cmd[1]).name

        if executable not in cls.ALLOWED_BINARIES:
            logger.error("Command blocked by security policy: '%s' is not an allowed binary", executable)
            return False

        forbidden_chars = {";", "&", "|", "`", "$", "\n", "\r", "<", ">"}
        for arg in cmd:
            if any(char in arg for char in forbidden_chars):
                logger.error("Security violation: argument '%s' contains forbidden characters", arg)
                return False

        return True
