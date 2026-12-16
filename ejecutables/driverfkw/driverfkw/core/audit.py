"""Audit log and rollback manager for driver installation transactions."""

from __future__ import annotations
import json
import logging
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from driverfkw.distro.base import PackageManagerBase
from driverfkw.models.recommendation import ActionType, InstallAction

logger = logging.getLogger(__name__)


@dataclass
class TransactionRecord:
    id: str
    timestamp: float
    device_id: str
    title: str
    action_type: str
    packages_installed: List[str] = field(default_factory=list)
    packages_removed: List[str] = field(default_factory=list)
    commands_executed: List[List[str]] = field(default_factory=list)
    status: str = "completed"
    details: str = ""

    @property
    def formatted_time(self) -> str:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.timestamp))

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> TransactionRecord:
        return cls(**data)


class AuditManager:
    """Manages the persistence of driver operations and creates rollback actions."""

    DEFAULT_LOG_PATH = Path.home() / ".local" / "share" / "driverfkw" / "audit_history.jsonl"

    def __init__(self, log_path: Optional[Path] = None):
        self.log_path = log_path or self.DEFAULT_LOG_PATH
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        device_id: str,
        title: str,
        action_type: str,
        packages_installed: List[str],
        commands_executed: List[List[str]],
        status: str = "completed",
        details: str = "",
    ) -> TransactionRecord:
        """Create and append a new transaction record."""
        record = TransactionRecord(
            id=str(uuid.uuid4())[:8],
            timestamp=time.time(),
            device_id=device_id,
            title=title,
            action_type=action_type,
            packages_installed=packages_installed,
            commands_executed=commands_executed,
            status=status,
            details=details,
        )

        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record.to_dict()) + "\n")
        except Exception as e:
            logger.error("Failed recording transaction to %s: %s", self.log_path, e)

        return record

    def get_history(self) -> List[TransactionRecord]:
        """Read all transaction records from newest to oldest."""
        if not self.log_path.is_file():
            return []

        records: List[TransactionRecord] = []
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        records.append(TransactionRecord.from_dict(json.loads(line)))
                    except Exception:
                        pass
        except Exception as e:
            logger.error("Error reading audit log %s: %s", self.log_path, e)

        records.reverse()
        return records

    def build_rollback_action(
        self,
        transaction_id: str,
        pkg_manager: PackageManagerBase,
    ) -> Optional[InstallAction]:
        """Generate an inverse action that uninstalls packages installed in this transaction."""
        history = self.get_history()
        target = next((tx for tx in history if tx.id == transaction_id), None)
        if not target or not target.packages_installed or target.status == "rolled_back":
            return None

        uninstall_cmd = pkg_manager.build_remove_command(target.packages_installed)

        return InstallAction(
            action_type=ActionType.REMOVE_PACKAGES,
            title=f"Revertir: {target.title}",
            description=f"Desinstala los paquetes añadidos previamente: {', '.join(target.packages_installed)}.",
            commands=[uninstall_cmd],
            packages=target.packages_installed,
            reboot_required=True,
            requires_dkms=False,
            requires_root=True,
            extra_data={"rollback_for_tx": transaction_id},
        )
