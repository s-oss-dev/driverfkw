"""Installation dialog with confirmation, dry-run notice, and live terminal streaming for GTK3."""

from __future__ import annotations
import shutil
import subprocess
from typing import Callable, Optional
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from driverfkw.installer.executor import InstallExecutor
from driverfkw.models.recommendation import InstallAction
from driverfkw.ui.i18n import _


class InstallDialog(Gtk.Dialog):
    """Modal dialog for reviewing, confirming, and monitoring driver installations in GTK3."""

    def __init__(
        self,
        parent_window: Gtk.Window,
        action: InstallAction,
        dry_run: bool = False,
        on_success_callback: Optional[Callable[[], None]] = None,
    ):
        super().__init__(title=action.title, transient_for=parent_window, flags=Gtk.DialogFlags.MODAL)
        self.set_default_size(680, 520)

        self.action = action
        self.dry_run = dry_run
        self.on_success_callback = on_success_callback
        self.executor = InstallExecutor(dry_run=dry_run)

        # Content area
        content_area = self.get_content_area()
        content_area.set_spacing(12)
        content_area.set_margin_start(16)
        content_area.set_margin_end(16)
        content_area.set_margin_top(16)
        content_area.set_margin_bottom(16)

        # Stack to switch between confirmation view and execution log view
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        content_area.pack_start(self.stack, True, True, 0)

        self._build_confirmation_view()
        self._build_progress_view()
        self.stack.set_visible_child_name("confirm")
        self.show_all()

    def _build_confirmation_view(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)

        if self.dry_run:
            banner_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            banner_box.get_style_context().add_class("badge-warning")
            banner_box.set_margin_bottom(6)
            warn_icon = Gtk.Image.new_from_icon_name("dialog-warning-symbolic", Gtk.IconSize.BUTTON)
            warn_lbl = Gtk.Label(label=_("MODO SIMULACIÓN ACTIVO: Los comandos no modificarán el sistema."))
            banner_box.pack_start(warn_icon, False, False, 4)
            banner_box.pack_start(warn_lbl, True, True, 4)
            box.pack_start(banner_box, False, False, 0)

        title_label = Gtk.Label(label=self.action.title)
        title_label.set_xalign(0)
        title_label.get_style_context().add_class("title-large")
        box.pack_start(title_label, False, False, 0)

        desc_label = Gtk.Label(label=self.action.description)
        desc_label.set_line_wrap(True)
        desc_label.set_xalign(0)
        box.pack_start(desc_label, False, False, 0)

        # Details Box
        details_frame = Gtk.Frame(label=_(" Detalles de la Operación "))
        details_frame.get_style_context().add_class("card")
        details_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        details_box.set_margin_start(10)
        details_box.set_margin_end(10)
        details_box.set_margin_top(8)
        details_box.set_margin_bottom(8)
        details_frame.add(details_box)

        if self.action.packages:
            p_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            p_lbl = Gtk.Label(label=_("Paquetes:"))
            p_lbl.get_style_context().add_class("subtitle")
            p_val = Gtk.Label(label=", ".join(self.action.packages))
            p_val.set_line_wrap(True)
            p_row.pack_start(p_lbl, False, False, 0)
            p_row.pack_start(p_val, True, True, 0)
            details_box.pack_start(p_row, False, False, 0)

        priv_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        priv_lbl = Gtk.Label(label=_("Privilegios:"))
        priv_lbl.get_style_context().add_class("subtitle")
        priv_val = Gtk.Label(label=_("Se requerirá autenticación con policykit/pkexec") if self.action.requires_root else _("No requiere permisos de superusuario"))
        priv_row.pack_start(priv_lbl, False, False, 0)
        priv_row.pack_start(priv_val, True, True, 0)
        details_box.pack_start(priv_row, False, False, 0)

        if self.action.reboot_required:
            reb_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            reb_lbl = Gtk.Label(label=_("Reinicio:"))
            reb_lbl.get_style_context().add_class("subtitle")
            reb_val = Gtk.Label(label=_("Es necesario reiniciar el equipo tras completar la instalación."))
            reb_row.pack_start(reb_lbl, False, False, 0)
            reb_row.pack_start(reb_val, True, True, 0)
            details_box.pack_start(reb_row, False, False, 0)

        box.pack_start(details_frame, False, False, 0)

        if self.action.conflicts_warning:
            c_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            c_box.get_style_context().add_class("badge-warning")
            c_lbl = Gtk.Label(label=self.action.conflicts_warning)
            c_lbl.set_line_wrap(True)
            c_box.pack_start(c_lbl, True, True, 4)
            box.pack_start(c_box, False, False, 0)

        if self.action.secure_boot_warning:
            sb_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            sb_box.get_style_context().add_class("badge-info")
            sb_lbl = Gtk.Label(label=_("Aviso: Si UEFI Secure Boot está activo, deberá registrar la clave MOK al reiniciar."))
            sb_lbl.set_line_wrap(True)
            sb_box.pack_start(sb_lbl, True, True, 4)
            box.pack_start(sb_box, False, False, 0)

        # Buttons Box
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        btn_box.set_halign(Gtk.Align.END)
        btn_box.set_margin_top(12)

        cancel_btn = Gtk.Button(label=_("Cancelar"))
        cancel_btn.connect("clicked", lambda b: self.destroy())
        btn_box.pack_start(cancel_btn, False, False, 0)

        confirm_btn = Gtk.Button(label=_("Confirmar e Instalar") if not self.dry_run else _("Iniciar Simulación"))
        confirm_btn.get_style_context().add_class("suggested-action")
        confirm_btn.connect("clicked", self._on_start_installation)
        btn_box.pack_start(confirm_btn, False, False, 0)

        box.pack_start(btn_box, False, False, 0)
        self.stack.add_named(box, "confirm")

    def _build_progress_view(self) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)

        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_pulse_step(0.05)
        box.pack_start(self.progress_bar, False, False, 0)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_min_content_height(280)

        self.text_view = Gtk.TextView()
        self.text_view.set_editable(False)
        self.text_view.set_cursor_visible(False)
        self.text_view.set_wrap_mode(Gtk.WrapMode.CHAR)
        self.text_view.get_style_context().add_class("terminal-view")
        self.text_buffer = self.text_view.get_buffer()

        scrolled.add(self.text_view)
        box.pack_start(scrolled, True, True, 0)

        self.finished_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.finished_box.set_halign(Gtk.Align.END)
        self.finished_box.set_no_show_all(True)

        self.close_btn = Gtk.Button(label=_("Cerrar"))
        self.close_btn.connect("clicked", lambda b: self.destroy())
        self.finished_box.pack_start(self.close_btn, False, False, 0)

        self.reboot_btn = Gtk.Button(label=_("Reiniciar Ahora"))
        self.reboot_btn.get_style_context().add_class("destructive-action")
        self.reboot_btn.set_no_show_all(True)
        self.reboot_btn.connect("clicked", self._on_reboot_clicked)
        self.finished_box.pack_start(self.reboot_btn, False, False, 0)

        box.pack_start(self.finished_box, False, False, 0)
        self.stack.add_named(box, "progress")

    def _on_start_installation(self, btn: Gtk.Button) -> None:
        self.stack.set_visible_child_name("progress")
        self.pulse_timer = GLib.timeout_add(100, self._pulse_progress)

        self.executor.execute_async(
            self.action,
            on_output=self._append_output_threadsafe,
            on_finished=self._on_finished_threadsafe,
        )

    def _pulse_progress(self) -> bool:
        self.progress_bar.pulse()
        return True

    def _append_output_threadsafe(self, text: str) -> None:
        GLib.idle_add(self._append_output, text)

    def _append_output(self, text: str) -> None:
        end_iter = self.text_buffer.get_end_iter()
        self.text_buffer.insert(end_iter, text + "\n")
        adj = self.text_view.get_vadjustment()
        if adj:
            adj.set_value(adj.get_upper() - adj.get_page_size())

    def _on_finished_threadsafe(self, success: bool) -> None:
        GLib.idle_add(self._on_finished, success)

    def _on_finished(self, success: bool) -> None:
        if hasattr(self, "pulse_timer"):
            GLib.source_remove(self.pulse_timer)

        self.progress_bar.set_fraction(1.0 if success else 0.0)
        self.finished_box.show()
        self.close_btn.show()

        if success:
            if self.action.reboot_required and not self.dry_run:
                self.reboot_btn.show()
            if self.on_success_callback:
                self.on_success_callback()

    def _on_reboot_clicked(self, btn: Gtk.Button) -> None:
        if shutil.which("systemctl"):
            subprocess.run(["systemctl", "reboot"], check=False)
        else:
            subprocess.run(["reboot"], check=False)
        self.destroy()
