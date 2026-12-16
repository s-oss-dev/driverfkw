"""DriverFKW GTK3 Application."""

from __future__ import annotations
import sys
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gio

from driverfkw import __app_id__, __app_name__, __version__
from driverfkw.ui.window import MainWindow


class DriverFKWApplication(Gtk.Application):
    """Main GTK3 application class."""

    def __init__(self):
        super().__init__(
            application_id=__app_id__,
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )

    def do_activate(self):
        win = MainWindow(application=self)
        win.connect("destroy", lambda w: self.quit())
        win.show_all()
        win.present()


def run_gui() -> int:
    app = DriverFKWApplication()
    return app.run(sys.argv)
