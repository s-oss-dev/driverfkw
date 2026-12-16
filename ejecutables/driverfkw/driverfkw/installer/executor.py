"""Asynchronous execution wrapper for GTK integration."""

from __future__ import annotations
import threading
from typing import Callable, Optional

from driverfkw.core.runner import CommandRunner
from driverfkw.models.recommendation import InstallAction


class InstallExecutor:
    """Runs installation actions asynchronously in a worker thread and reports to UI."""

    def __init__(self, dry_run: bool = False):
        self.runner = CommandRunner(dry_run=dry_run)
        self._thread: Optional[threading.Thread] = None

    @property
    def dry_run(self) -> bool:
        return self.runner.dry_run

    @dry_run.setter
    def dry_run(self, value: bool) -> None:
        self.runner.dry_run = value

    def execute_async(
        self,
        action: InstallAction,
        on_output: Callable[[str], None],
        on_finished: Callable[[bool], None],
    ) -> None:
        """Execute action in a background worker thread."""
        def worker():
            success = self.runner.execute_action(action, output_callback=on_output)
            on_finished(success)

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()
