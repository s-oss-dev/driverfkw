"""DriverFKW main entry point."""

from __future__ import annotations
import argparse
import sys
from pathlib import Path

from driverfkw import __app_name__, __version__
from driverfkw.detection.engine import HardwareScanner


def parse_args():
    parser = argparse.ArgumentParser(description=f"{__app_name__} - Gestor de Hardware y Controladores para Linux")
    parser.add_argument("--version", action="version", version=f"{__app_name__} {__version__}")
    parser.add_argument("--cli", action="store_true", help="Ejecutar escaneo en modo texto por terminal y salir")
    parser.add_argument("--export-json", type=str, metavar="PATH", help="Exportar informe de hardware en JSON al archivo especificado")
    parser.add_argument("--export-txt", type=str, metavar="PATH", help="Exportar informe de hardware en texto al archivo especificado")
    parser.add_argument("--dry-run", action="store_true", help="Iniciar en modo simulación (Dry-Run)")
    return parser.parse_args()


def main():
    args = parse_args()

    if args.cli:
        scanner = HardwareScanner()
        scanner.scan()
        print(scanner.generate_report_text())
        return 0

    if args.export_json:
        scanner = HardwareScanner()
        scanner.scan()
        out_path = Path(args.export_json)
        out_path.write_text(scanner.generate_report_json(), encoding="utf-8")
        print(f"Informe JSON guardado en: {out_path.resolve()}")
        return 0

    if args.export_txt:
        scanner = HardwareScanner()
        scanner.scan()
        out_path = Path(args.export_txt)
        out_path.write_text(scanner.generate_report_text(), encoding="utf-8")
        print(f"Informe de texto guardado en: {out_path.resolve()}")
        return 0

    # Default: Run GTK3 GUI
    try:
        from driverfkw.ui.app import run_gui
        return run_gui()
    except Exception as e:
        print(f"Error al iniciar la interfaz gráfica GTK3: {e}", file=sys.stderr)
        print("Ejecutando en modo consola alternativo (--cli):", file=sys.stderr)
        scanner = HardwareScanner()
        scanner.scan()
        print(scanner.generate_report_text())
        return 1


if __name__ == "__main__":
    sys.exit(main())
