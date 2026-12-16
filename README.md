# DriverFKW

**DriverFKW** es una aplicación de escritorio y línea de comandos para Linux diseñada para escanear el hardware del equipo, diagnosticar el estado de los controladores del kernel y firmware, y recomendar o instalar los drivers oficiales adecuados según la distribución.

Los archivos del proyecto se encuentran en la carpeta [`ejecutables/driverfkw/`](./ejecutables/driverfkw/).

---

## ¿Cómo funciona?

1. **Escaneo sin privilegios (`Zero-Root`)**: inspecciona `/sys/class/dmi/id/`, dispositivos PCI (`lspci -nn -k`), periféricos USB (`/sys/bus/usb/devices/`), CPU (`/proc/cpuinfo`) y actualizaciones de firmware con `fwupd` / LVFS sin pedir contraseña de administrador para leer el hardware.
2. **Diagnóstico por colores**:
   - 🟢 **OK**: controlador óptimo en uso.
   - 🟡 **Genérico**: funciona con un driver básico y existe uno optimizado o propietario disponible (por ejemplo, `nouveau` frente a `nvidia`).
   - 🔴 **Falta Driver**: dispositivo sin controlador asignado.
   - 🔵 **Actualizable**: actualización de firmware disponible en LVFS (`fwupd`).
3. **Compatibilidad multi-distribución**: detecta automáticamente `apt` (Debian, Ubuntu, Linux Mint, Pop!_OS), `dnf` (Fedora, RHEL, AlmaLinux, Rocky), `pacman` (Arch Linux, Manjaro, EndeavourOS) y `zypper` (openSUSE).
4. **Instalación segura**:
   - Eleva privilegios únicamente en el momento de instalar mediante `pkexec` / Polkit.
   - Incluye **modo simulación (`--dry-run`)** para ver los comandos exactos sin modificar el sistema.
   - Guarda historial de cambios y permite revertir (`rollback`) desde `~/.local/share/driverfkw/audit_history.jsonl`.

---

## Descargas (Releases)

En la sección **[Releases](https://github.com/s-oss-dev/driverfkw/releases)** tienes disponibles las dos opciones:

### Opción 1: Paquete `.deb` (Ubuntu / Debian / Linux Mint / Pop!_OS)
Descarga `driverfkw_1.0.0_all.deb` e instálalo (incluye e instala automáticamente dependencias como `lshw` y `usbutils`):
```bash
sudo apt update
sudo apt install ./driverfkw_1.0.0_all.deb
```
*(Si usas `dpkg`, ejecuta `sudo dpkg -i driverfkw_1.0.0_all.deb && sudo apt install -f` para instalar las dependencias como `lshw` y `usbutils`).*

Después podrás abrirlo desde el menú de aplicaciones o ejecutando `driverfkw` en la terminal.

### Opción 2: Archivo `.zip` portátil (`driverfkw_1.0.0.zip`)
Descarga y descomprime `driverfkw_1.0.0.zip`:
```bash
unzip driverfkw_1.0.0.zip
cd driverfkw
```

Instala primero las dependencias del sistema (incluyendo `lshw` y `usbutils`):
- **Ubuntu / Debian**:
  ```bash
  sudo apt update
  sudo apt install python3 python3-gi gir1.2-gtk-3.0 policykit-1 pciutils usbutils lshw
  ```
- **Fedora**:
  ```bash
  sudo dnf install python3 python3-gobject gtk3 pciutils usbutils lshw polkit fwupd
  ```
- **Arch Linux / Manjaro**:
  ```bash
  sudo pacman -S python python-gobject gtk3 pciutils usbutils lshw polkit fwupd
  ```

Y ejecútalo directamente:
```bash
# Interfaz gráfica
python3 -m driverfkw.main

# Modo simulación (sin cambios en el sistema)
python3 -m driverfkw.main --dry-run

# Informe por terminal (sin interfaz gráfica)
python3 -m driverfkw.main --cli

# Exportar informe en JSON o texto
python3 -m driverfkw.main --export-json hardware.json
python3 -m driverfkw.main --export-txt hardware.txt
```

Dentro del `.zip` también se incluye `dist/driverfkw_1.0.0_all.deb`.
