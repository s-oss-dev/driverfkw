"""Component technical detail view with driver recommendations for GTK3."""

from __future__ import annotations
from typing import Callable, Optional
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from driverfkw.models.device import Device, DriverStatus
from driverfkw.models.recommendation import DriverRecommendation
from driverfkw.ui.i18n import _


class DetailView(Gtk.ScrolledWindow):
    """Right pane displaying technical details and action buttons for a selected device in GTK3."""

    def __init__(self, on_install_callback: Optional[Callable[[DriverRecommendation], None]] = None):
        super().__init__()
        self.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.on_install_callback = on_install_callback
        self.current_recommendation: Optional[DriverRecommendation] = None

        self.content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.content_box.set_margin_start(24)
        self.content_box.set_margin_end(24)
        self.content_box.set_margin_top(20)
        self.content_box.set_margin_bottom(20)
        self.add(self.content_box)

        self._show_placeholder()

    def _show_placeholder(self) -> None:
        self._clear_container()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)

        icon = Gtk.Image.new_from_icon_name("preferences-system-symbolic", Gtk.IconSize.DIALOG)
        icon.set_pixel_size(64)
        icon.set_opacity(0.4)
        box.pack_start(icon, False, False, 0)

        title = Gtk.Label(label=_("Seleccione un componente"))
        title.get_style_context().add_class("title-large")
        box.pack_start(title, False, False, 0)

        desc = Gtk.Label(label=_("Haga clic en cualquier dispositivo de la lista para ver su información técnica y controladores disponibles."))
        desc.set_line_wrap(True)
        desc.set_justify(Gtk.Justification.CENTER)
        desc.set_opacity(0.6)
        box.pack_start(desc, False, False, 0)

        self.content_box.pack_start(box, True, True, 0)
        self.show_all()

    def _clear_container(self) -> None:
        for child in self.content_box.get_children():
            self.content_box.remove(child)

    def display_device(self, device: Device, recommendation: Optional[DriverRecommendation] = None) -> None:
        self.current_recommendation = recommendation
        self._clear_container()

        # 1. Header Box
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        icon = Gtk.Image.new_from_icon_name(device.category.icon_name, Gtk.IconSize.DIALOG)
        icon.set_pixel_size(48)
        header_box.pack_start(icon, False, False, 0)

        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        title_box.set_hexpand(True)

        title_label = Gtk.Label(label=f"{device.vendor} - {device.model}")
        title_label.set_xalign(0)
        title_label.set_line_wrap(True)
        title_label.get_style_context().add_class("title-large")
        title_box.pack_start(title_label, False, False, 0)

        sub_label = Gtk.Label(label=f"{device.category.display_name} • Bus: {device.bus_type.upper()}")
        sub_label.set_xalign(0)
        sub_label.get_style_context().add_class("subtitle")
        title_box.pack_start(sub_label, False, False, 0)

        header_box.pack_start(title_box, True, True, 0)
        self.content_box.pack_start(header_box, False, False, 0)

        # 2. Recommendation Card (if available)
        if recommendation:
            rec_frame = Gtk.Frame()
            rec_frame.get_style_context().add_class("recommendation-card")
            rec_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            rec_box.set_margin_start(12)
            rec_box.set_margin_end(12)
            rec_box.set_margin_top(10)
            rec_box.set_margin_bottom(10)
            rec_frame.add(rec_box)

            rec_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            rec_icon = Gtk.Image.new_from_icon_name("software-update-available-symbolic", Gtk.IconSize.BUTTON)
            rec_title = Gtk.Label(label=recommendation.recommended_driver_name)
            rec_title.set_xalign(0)
            rec_title.get_style_context().add_class("title-large")
            rec_header.pack_start(rec_icon, False, False, 0)
            rec_header.pack_start(rec_title, True, True, 0)

            install_btn = Gtk.Button(label=_("Instalar Driver"))
            install_btn.get_style_context().add_class("suggested-action")
            install_btn.connect("clicked", lambda b: self._on_install_clicked())
            rec_header.pack_end(install_btn, False, False, 0)
            rec_box.pack_start(rec_header, False, False, 0)

            rec_desc = Gtk.Label(label=recommendation.description)
            rec_desc.set_xalign(0)
            rec_desc.set_line_wrap(True)
            rec_box.pack_start(rec_desc, False, False, 0)

            extra_info = recommendation.source_notes or _("Repositorios oficiales de la distribución")
            if recommendation.is_proprietary:
                extra_info += _(" • Controlador Propietario Oficial")
            notes_lbl = Gtk.Label(label=extra_info)
            notes_lbl.set_xalign(0)
            notes_lbl.get_style_context().add_class("subtitle")
            rec_box.pack_start(notes_lbl, False, False, 0)

            self.content_box.pack_start(rec_frame, False, False, 0)
        elif device.status == DriverStatus.OK:
            ok_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            ok_box.get_style_context().add_class("card")
            ok_icon = Gtk.Image.new_from_icon_name("emblem-ok-symbolic", Gtk.IconSize.BUTTON)
            ok_lbl = Gtk.Label(label=_("Este dispositivo está funcionando con el controlador óptimo del kernel."))
            ok_lbl.set_xalign(0)
            ok_box.pack_start(ok_icon, False, False, 0)
            ok_box.pack_start(ok_lbl, True, True, 0)
            self.content_box.pack_start(ok_box, False, False, 0)

        # 3. Kernel & Diagnostic Card
        diag_frame = Gtk.Frame(label=_(" Diagnóstico del Kernel "))
        diag_frame.get_style_context().add_class("card")
        diag_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        diag_box.set_margin_start(10)
        diag_box.set_margin_end(10)
        diag_box.set_margin_top(8)
        diag_box.set_margin_bottom(8)
        diag_frame.add(diag_box)

        def add_field(parent, label_text, value_text):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            lbl = Gtk.Label(label=label_text)
            lbl.set_xalign(0)
            lbl.set_size_request(200, -1)
            lbl.get_style_context().add_class("subtitle")
            val = Gtk.Label(label=value_text)
            val.set_xalign(0)
            val.set_line_wrap(True)
            val.set_hexpand(True)
            row.pack_start(lbl, False, False, 0)
            row.pack_start(val, True, True, 0)
            parent.pack_start(row, False, False, 0)

        add_field(diag_box, _("Driver del Kernel en Uso:"), device.driver_in_use or _("Ninguno (No gestionado)"))
        if device.kernel_modules:
            add_field(diag_box, _("Módulos Compatibles:"), ", ".join(device.kernel_modules))
        add_field(diag_box, _("Estado Operativo:"), device.status_message)
        self.content_box.pack_start(diag_frame, False, False, 0)

        # 4. Hardware Identifiers Card
        hw_frame = Gtk.Frame(label=_(" Identificadores de Hardware "))
        hw_frame.get_style_context().add_class("card")
        hw_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        hw_box.set_margin_start(10)
        hw_box.set_margin_end(10)
        hw_box.set_margin_top(8)
        hw_box.set_margin_bottom(8)
        hw_frame.add(hw_box)

        add_field(hw_box, _("ID de Hardware (vendor:device):"), device.hw_id)
        if device.subsystem_hw_id:
            add_field(hw_box, _("ID de Subsistema:"), device.subsystem_hw_id)
        add_field(hw_box, _("Ruta / Slot en el Bus:"), device.id)
        add_field(hw_box, _("Tipo de Bus:"), device.bus_type.upper())
        self.content_box.pack_start(hw_frame, False, False, 0)

        self.show_all()

    def _on_install_clicked(self) -> None:
        if self.current_recommendation and self.on_install_callback:
            self.on_install_callback(self.current_recommendation)
