"""Custom Gtk.ListBoxRow for displaying hardware devices in GTK3."""

from __future__ import annotations
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from driverfkw.models.device import Device
from driverfkw.ui.i18n import _


class DeviceRow(Gtk.ListBoxRow):
    """ListBoxRow representing a hardware component with status badge in GTK3."""

    def __init__(self, device: Device):
        super().__init__()
        self.device = device

        main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        main_box.set_margin_start(12)
        main_box.set_margin_end(12)
        main_box.set_margin_top(8)
        main_box.set_margin_bottom(8)
        self.add(main_box)

        # Leading Category Icon
        self.icon = Gtk.Image.new_from_icon_name(device.category.icon_name, Gtk.IconSize.DND)
        main_box.pack_start(self.icon, False, False, 0)

        # Center Text Box
        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        text_box.set_hexpand(True)

        title_label = Gtk.Label(label=f"{device.vendor} - {device.model}")
        title_label.set_xalign(0)
        title_label.set_ellipsize(Pango.EllipsizeMode.END)
        title_label.get_style_context().add_class("title-large")
        text_box.pack_start(title_label, False, False, 0)

        driver_str = device.driver_in_use or _("Ninguno")
        sub_label = Gtk.Label(label=f"ID: {device.hw_id} • Bus: {device.bus_type.upper()} • Driver: {driver_str}")
        sub_label.set_xalign(0)
        sub_label.set_ellipsize(Pango.EllipsizeMode.END)
        sub_label.get_style_context().add_class("subtitle")
        text_box.pack_start(sub_label, False, False, 0)

        main_box.pack_start(text_box, True, True, 0)

        # Trailing Status Badge Box
        badge_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        badge_box.set_valign(Gtk.Align.CENTER)

        status_icon = Gtk.Image.new_from_icon_name(device.status.icon_name, Gtk.IconSize.MENU)
        badge_box.pack_start(status_icon, False, False, 0)

        status_label = Gtk.Label(label=device.status.display_name)
        status_label.get_style_context().add_class("badge")
        status_label.get_style_context().add_class(device.status.badge_css_class)
        badge_box.pack_start(status_label, False, False, 0)

        chevron = Gtk.Image.new_from_icon_name("go-next-symbolic", Gtk.IconSize.MENU)
        chevron.set_opacity(0.4)
        badge_box.pack_start(chevron, False, False, 0)

        main_box.pack_end(badge_box, False, False, 0)
        self.show_all()
