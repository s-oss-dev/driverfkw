"""CSS style provider for GTK3 UI."""

from __future__ import annotations
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CSS_DATA = b"""
.card {
    background-color: alpha(@theme_bg_color, 0.6);
    border: 1px solid alpha(@theme_fg_color, 0.15);
    border-radius: 8px;
    padding: 12px;
}

.recommendation-card {
    background-color: alpha(#3584e4, 0.12);
    border: 1px solid alpha(#3584e4, 0.4);
    border-radius: 8px;
    padding: 14px;
}

.badge {
    border-radius: 12px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: bold;
}

.badge-success {
    background-color: #26a269;
    color: #ffffff;
}

.badge-warning {
    background-color: #e5a50a;
    color: #000000;
}

.badge-error {
    background-color: #c01c28;
    color: #ffffff;
}

.badge-info {
    background-color: #1c71d8;
    color: #ffffff;
}

.badge-neutral {
    background-color: alpha(@theme_fg_color, 0.2);
    color: @theme_fg_color;
}

.title-large {
    font-size: 16px;
    font-weight: bold;
}

.subtitle {
    font-size: 12px;
    opacity: 0.75;
}

.terminal-view {
    font-family: Monospace, monospace;
    font-size: 11px;
    background-color: #1e1e1e;
    color: #f6f6f6;
    padding: 8px;
}
"""


def apply_css() -> None:
    """Load and apply custom GTK3 CSS to the default screen."""
    provider = Gtk.CssProvider()
    try:
        provider.load_from_data(CSS_DATA)
        screen = Gdk.Screen.get_default()
        if screen:
            Gtk.StyleContext.add_provider_for_screen(
                screen,
                provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
    except Exception:
        pass
