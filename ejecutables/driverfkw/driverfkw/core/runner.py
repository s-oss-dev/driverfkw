"""Safe Command Runner with pkexec elevation, dry-run simulation, and live stdout streaming."""

from __future__ import annotations
import logging
import os
import shutil
import subprocess
import time
from typing import Callable, List, Optional

from driverfkw.core.audit import AuditManager
from driverfkw.core.security import SecurityAuditor
from driverfkw.models.recommendation import InstallAction

logger = logging.getLogger(__name__)


class CommandRunner:
    """Executes installation actions with optional pkexec elevation, dry-run mode, and live log streaming."""

    def __init__(self, dry_run: bool = False, audit_manager: Optional[AuditManager] = None):
        self.dry_run = dry_run
        self.audit = audit_manager or AuditManager()

    def execute_action(
        self,
        action: InstallAction,
        output_callback: Optional[Callable[[str], None]] = None,
    ) -> bool:
        """Execute an InstallAction step by step, streaming each line of output to output_callback."""
        def emit(msg: str) -> None:
            if output_callback:
                output_callback(msg)
            logger.info(msg)

        emit(f"=== Iniciando: {action.title} ===")
        if action.conflicts_warning:
            emit(f"[AVISO] {action.conflicts_warning}")
        if action.secure_boot_warning:
            emit("[AVISO] Recuerde la advertencia de UEFI Secure Boot para módulos DKMS.")

        if self.dry_run:
            emit("\n[MODO SIMULACIÓN / DRY-RUN ACTIVO]")
            emit("Ningún paquete ni configuración del sistema será modificado.")
            for i, cmd in enumerate(action.commands, 1):
                elevated = ["pkexec"] + cmd if action.requires_root and os.geteuid() != 0 else cmd
                emit(f"\n[Paso {i}/{len(action.commands)}] Comando simulado:")
                emit(f"  $ {' '.join(elevated)}")
                time.sleep(0.3)
                emit("  -> Simulación exitosa (código de salida: 0)")

            self.audit.record(
                device_id=action.extra_data.get("device_id", "unknown"),
                title=f"[Simulación] {action.title}",
                action_type=action.action_type.value,
                packages_installed=action.packages,
                commands_executed=action.commands,
                status="simulated",
                details="Ejecución en modo simulación (Dry-Run)",
            )
            emit("\n=== Simulación finalizada con éxito ===")
            return True

        executed_cmds: List[List[str]] = []
        overall_success = True

        for i, raw_cmd in enumerate(action.commands, 1):
            cmd = list(raw_cmd)
            if not SecurityAuditor.validate_command(cmd):
                emit(f"[ERROR DE SEGURIDAD] Comando bloqueado por política de seguridad: {cmd}")
                overall_success = False
                break

            if action.requires_root and os.geteuid() != 0:
                if not shutil.which("pkexec"):
                    emit("[ERROR] 'pkexec' no se encuentra instalado para solicitar permisos de administrador.")
                    overall_success = False
                    break
                cmd = ["pkexec"] + cmd

            emit(f"\n[Paso {i}/{len(action.commands)}] Ejecutando: {' '.join(cmd)}")

            env = os.environ.copy()
            env["DEBIAN_FRONTEND"] = "noninteractive"
            env["LC_ALL"] = "C"

            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    env=env,
                )

                if proc.stdout:
                    for line in iter(proc.stdout.readline, ""):
                        line_clean = line.rstrip()
                        if line_clean:
                            emit(line_clean)

                proc.wait()
                if proc.returncode != 0:
                    emit(f"\n[ERROR] El comando falló con código de salida {proc.returncode}")
                    overall_success = False
                    break

                executed_cmds.append(cmd)
            except Exception as e:
                emit(f"\n[ERROR EXCEPCIÓN] Fallo al invocar proceso: {e}")
                overall_success = False
                break

        self.audit.record(
            device_id=action.extra_data.get("device_id", "unknown"),
            title=action.title,
            action_type=action.action_type.value,
            packages_installed=action.packages if overall_success else [],
            commands_executed=executed_cmds,
            status="completed" if overall_success else "failed",
            details="Instalación completada exitosamente" if overall_success else "Fallo durante la ejecución",
        )

        if overall_success:
            emit("\n=== Operación completada con éxito ===")
            if action.reboot_required:
                emit("\n[IMPORTANTE] Se requiere reiniciar el equipo para cargar los nuevos controladores y módulos.")
        else:
            emit("\n=== La operación no pudo completarse ===")

        return overall_success
