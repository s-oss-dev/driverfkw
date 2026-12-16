"""Report export utility for DriverFKW in GTK3."""

from __future__ import annotations
import logging
from pathlib import Path
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from driverfkw.detection.engine import HardwareScanner
from driverfkw.ui.i18n import _

logger = logging.getLogger(__name__)


class ReportExporter:
    """Handles saving hardware inventory reports in JSON or TXT format using GTK3 FileChooserDialog."""

    @classmethod
    def export(cls, parent_window: Gtk.Window, scanner: HardwareScanner, as_json: bool = True) -> None:
        ext = "json" if as_json else "txt"
        default_name = f"driverfkw-hardware-report.{ext}"

        try:
            content = scanner.generate_report_json() if as_json else scanner.generate_report_text()

            dialog = Gtk.FileChooserDialog(
                title=_("Guardar informe de hardware"),
                parent=parent_window,
                action=Gtk.FileChooserAction.SAVE,
            )
            dialog.add_button(_("Cancelar"), Gtk.ResponseType.CANCEL)
            dialog.add_button(_("Guardar"), Gtk.ResponseType.OK)
            dialog.set_current_name(default_name)
            dialog.set_do_overwrite_confirmation(True)

            response = dialog.run()
            if response == Gtk.ResponseType.OK:
                selected_filename = dialog.get_filename()
                if selected_filename:
                    target = Path(selected_filename)
                    target.write_text(content, encoding="utf-8")
                    logger.info("Exported report to %s", target)

            dialog.destroy()
        except Exception as e:
            logger.error("Failed exporting report: %s", e)
