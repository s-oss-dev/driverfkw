"""Main application window for DriverFKW in GTK3."""

from __future__ import annotations
import logging
import platform
import threading
from typing import Dict, List, Optional, Union
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

from driverfkw.core.audit import AuditManager
from driverfkw.detection.engine import HardwareScanner
from driverfkw.distro.detector import DistroDetector, DistroInfo
from driverfkw.models.device import Device, DeviceCategory, DriverStatus
from driverfkw.models.recommendation import DriverRecommendation
from driverfkw.recommendation.engine import RecommendationEngine
from driverfkw.ui.css import apply_css
from driverfkw.ui.detail_view import DetailView
from driverfkw.ui.device_row import DeviceRow
from driverfkw.ui.export_dialog import ReportExporter
from driverfkw.ui.i18n import _
from driverfkw.ui.install_dialog import InstallDialog

logger = logging.getLogger(__name__)


class MainWindow(Gtk.Window):
    """Primary application window containing device catalog, filters, and detail pane in GTK3."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.set_default_size(1050, 680)
        self.set_title("DriverFKW")

        apply_css()

        self.distro_info: DistroInfo = DistroDetector.detect()
        self.scanner = HardwareScanner()
        self.rec_engine = RecommendationEngine(distro_info=self.distro_info)
        self.audit_manager = AuditManager()
        self.dry_run: bool = False

        self._all_devices: List[Device] = []
        self._recommendations_cache: Dict[str, Optional[DriverRecommendation]] = {}
        self._current_category_filter: Optional[Union[DeviceCategory, List[DeviceCategory]]] = None
        self._search_query: str = ""

        self._build_ui()
        self.start_hardware_scan()

    def _build_ui(self) -> None:
        # 1. Header Bar
        self.header_bar = Gtk.HeaderBar()
        self.header_bar.set_show_close_button(True)
        self.header_bar.set_title("DriverFKW")
        self.header_bar.set_subtitle(f"{self.distro_info.pretty_name} • Kernel {platform.release()}")
        self.set_titlebar(self.header_bar)

        # Refresh / Rescan button
        self.refresh_btn = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        self.refresh_btn.set_tooltip_text(_("Volver a escanear hardware"))
        self.refresh_btn.connect("clicked", lambda b: self.start_hardware_scan())
        self.header_bar.pack_start(self.refresh_btn)

        # Category Filter ComboBoxText
        self.category_combo = Gtk.ComboBoxText()
        categories = [
            _("Todas las categorías"),
            _("Tarjetas Gráficas (GPU)"),
            _("Red e Inalámbrico (WiFi/Ethernet)"),
            _("Procesador (CPU)"),
            _("Placa Base y BIOS"),
            _("Audio"),
            _("Almacenamiento (NVMe/SSD)"),
            _("Firmware (fwupd)"),
            _("Cámara / Periféricos"),
        ]
        for cat in categories:
            self.category_combo.append_text(cat)
        self.category_combo.set_active(0)
        self.category_combo.connect("changed", self._on_category_changed)
        self.header_bar.pack_start(self.category_combo)

        # Right side: Dry-Run Switch & Export Button
        dry_run_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dry_run_box.set_valign(Gtk.Align.CENTER)
        dry_run_label = Gtk.Label(label=_("Simulación"))
        self.dry_run_switch = Gtk.Switch()
        self.dry_run_switch.set_active(False)
        self.dry_run_switch.set_tooltip_text(_("Modo Dry-Run: simula las instalaciones sin alterar el sistema"))
        self.dry_run_switch.connect("state-set", self._on_dry_run_toggled)
        dry_run_box.pack_start(dry_run_label, False, False, 0)
        dry_run_box.pack_start(self.dry_run_switch, False, False, 0)
        self.header_bar.pack_end(dry_run_box)

        export_btn = Gtk.Button.new_from_icon_name("document-save-symbolic", Gtk.IconSize.BUTTON)
        export_btn.set_tooltip_text(_("Exportar informe de hardware (JSON)"))
        export_btn.connect("clicked", lambda b: ReportExporter.export(self, self.scanner, as_json=True))
        self.header_bar.pack_end(export_btn)

        # 2. Main Vertical Layout
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(main_box)

        # InfoBar for summary status
        self.info_bar = Gtk.InfoBar()
        self.info_bar.set_message_type(Gtk.MessageType.WARNING)
        self.info_bar_label = Gtk.Label()
        self.info_bar.get_content_area().add(self.info_bar_label)
        self.info_bar.set_no_show_all(True)
        main_box.pack_start(self.info_bar, False, False, 0)

        # Search Bar
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        search_box.set_margin_start(16)
        search_box.set_margin_end(16)
        search_box.set_margin_top(10)
        search_box.set_margin_bottom(10)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_hexpand(True)
        self.search_entry.set_placeholder_text(_("Buscar por nombre, fabricante o ID (ej. 10de, Realtek, WiFi)..."))
        self.search_entry.connect("search-changed", self._on_search_changed)
        search_box.pack_start(self.search_entry, True, True, 0)
        main_box.pack_start(search_box, False, False, 0)

        # Paned (Left: List, Right: Detail View)
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.paned.set_position(440)
        self.paned.set_vexpand(True)
        main_box.pack_start(self.paned, True, True, 0)

        # Left: Device List inside ScrolledWindow
        list_scrolled = Gtk.ScrolledWindow()
        list_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        list_scrolled.set_vexpand(True)
        list_scrolled.set_hexpand(True)

        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.list_box.connect("row-selected", self._on_row_selected)
        list_scrolled.add(self.list_box)
        self.paned.pack1(list_scrolled, False, False)

        # Right: Detail View
        self.detail_view = DetailView(on_install_callback=self._open_install_dialog)
        self.paned.pack2(self.detail_view, True, False)

        self.show_all()

    def start_hardware_scan(self) -> None:
        """Trigger scan and populate UI."""
        self.refresh_btn.set_sensitive(False)

        def worker():
            devices = self.scanner.scan()
            recs: Dict[str, Optional[DriverRecommendation]] = {}
            for d in devices:
                recs[d.id] = self.rec_engine.evaluate(d)

            def update_ui():
                self._all_devices = devices
                self._recommendations_cache = recs
                self._populate_list()
                self._update_summary_banner()
                self.refresh_btn.set_sensitive(True)
                return False

            GLib.idle_add(update_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _update_summary_banner(self) -> None:
        total = len(self._all_devices)
        attention = len(self.scanner.get_needing_attention())
        missing = len(self.scanner.get_by_status(DriverStatus.MISSING))
        updatable = len(self.scanner.get_by_status(DriverStatus.UPDATABLE))

        if attention > 0:
            msg = f"{attention} de {total} dispositivos requieren atención ({missing} sin driver, {updatable} firmware actualizable)"
            self.info_bar_label.set_text(msg)
            self.info_bar.show()
        else:
            self.info_bar.hide()

    def _populate_list(self) -> None:
        """Clear and refill the Gtk.ListBox with filtered items."""
        for child in self.list_box.get_children():
            self.list_box.remove(child)

        filtered_devices = self._apply_filters(self._all_devices)

        for dev in filtered_devices:
            row = DeviceRow(dev)
            self.list_box.add(row)

        self.list_box.show_all()

        if filtered_devices:
            first_row = self.list_box.get_row_at_index(0)
            if first_row:
                self.list_box.select_row(first_row)

    def _apply_filters(self, devices: List[Device]) -> List[Device]:
        result = devices

        if self._current_category_filter is not None:
            if isinstance(self._current_category_filter, list):
                result = [d for d in result if d.category in self._current_category_filter]
            else:
                result = [d for d in result if d.category == self._current_category_filter]

        if self._search_query:
            q = self._search_query.lower()
            result = [
                d for d in result
                if q in d.vendor.lower()
                or q in d.model.lower()
                or q in d.hw_id.lower()
                or (d.driver_in_use and q in d.driver_in_use.lower())
                or q in d.category.display_name.lower()
            ]

        return result

    def _on_category_changed(self, combo: Gtk.ComboBoxText) -> None:
        idx = combo.get_active()
        mapping = {
            0: None,
            1: DeviceCategory.GPU,
            2: [DeviceCategory.WIFI, DeviceCategory.ETHERNET],
            3: DeviceCategory.CPU,
            4: DeviceCategory.MOTHERBOARD,
            5: DeviceCategory.AUDIO,
            6: DeviceCategory.STORAGE,
            7: DeviceCategory.FIRMWARE,
            8: [DeviceCategory.WEBCAM, DeviceCategory.FINGERPRINT, DeviceCategory.TOUCHPAD, DeviceCategory.OTHER],
        }
        self._current_category_filter = mapping.get(idx)
        self._populate_list()

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search_query = entry.get_text().strip()
        self._populate_list()

    def _on_row_selected(self, listbox: Gtk.ListBox, row: Optional[DeviceRow]) -> None:
        if row and hasattr(row, "device"):
            dev = row.device
            rec = self._recommendations_cache.get(dev.id)
            self.detail_view.display_device(dev, rec)

    def _on_dry_run_toggled(self, switch: Gtk.Switch, state: bool) -> bool:
        self.dry_run = state
        return False

    def _open_install_dialog(self, recommendation: DriverRecommendation) -> None:
        """Open modal dialog to confirm and stream installation."""
        dialog = InstallDialog(
            parent_window=self,
            action=recommendation.install_action,
            dry_run=self.dry_run,
            on_success_callback=self.start_hardware_scan,
        )
        dialog.run()
        dialog.destroy()
