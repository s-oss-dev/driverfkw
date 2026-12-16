# DriverFKW

**DriverFKW** es una aplicación moderna de escritorio para Linux diseñada para escanear todo el hardware del equipo, diagnosticar el estado de los controladores del kernel y firmware, recomendar la mejor solución oficial según la distribución anfitriona y permitir su instalación con un solo clic de forma transparente y segura.

Construida con **Python 3** (compatible con Python 3.8+) y **GTK3** (`gi.require_version("Gtk", "3.0")`), con total soporte para **Ubuntu 20.04 LTS (Focal Fossa)**, Debian, Fedora y Arch Linux.

---

## Características Principales

- 🔍 **Detección de Hardware 100% Sin Privilegios (Zero-Root)**:
  - Inspección directa de `/sys/class/dmi/id/` para placa base y BIOS sin requerir permisos de superusuario.
  - Parseo avanzado de dispositivos PCI (`lspci -nn -k` y `/sys/bus/pci`).
  - Detección de periféricos USB (`/sys/bus/usb/devices/` y `udevadm`).
  - Detección de CPU, núcleos y revisión de microcódigo (`/proc/cpuinfo`).
  - Integración con el demonio de actualización de firmware **fwupd / LVFS**.
- 🚦 **Diagnóstico Operativo por Colores**:
  - 🟢 **OK**: Controlador óptimo en funcionamiento.
  - 🟡 **Genérico**: Controlador básico en uso cuando existe uno propietario u optimizado disponible (ej. `nouveau` vs `nvidia`).
  - 🔴 **Falta Driver**: Hardware no asignado a ningún controlador del kernel.
  - 🔵 **Actualizable**: Firmware pendiente de actualización en el repositorio LVFS.
- 🐧 **Abstracción Multi-Distribución**:
  - **Debian / Ubuntu / Linux Mint / Pop!_OS**: `apt`, `dpkg-query`, `ubuntu-drivers`.
  - **Fedora / RHEL / AlmaLinux / Rocky**: `dnf`, `rpm`, soporte para RPM Fusion.
  - **Arch Linux / Manjaro / EndeavourOS**: `pacman`, autodetección de variantes de kernel (`linux`, `linux-zen`, `linux-lts`, `linux-hardened`) para selección entre `nvidia` y `nvidia-dkms`.
  - **openSUSE Leap / Tumbleweed**: `zypper`, repositorios comunitarios de NVIDIA y Packman.
- 🛡️ **Seguridad Estricta y Fiabilidad**:
  - La interfaz gráfica corre como usuario estándar sin privilegios.
  - Elevación de permisos exclusivamente con `pkexec` / Polkit en el momento de la instalación.
  - **Prevención de inyección de comandos**: comandos estructurados en listas `list[str]`, validación contra lista blanca de binarios permitidos y prohibición de metacaracteres shell.
  - **Auditoría de Secure Boot**: Alerta previa al usuario sobre el registro de claves **MOK (Machine Owner Key)** en el reinicio cuando se van a compilar módulos DKMS.
  - **Detección de Conflictos**: Alerta y gestión de incompatibilidades (ej. `nouveau` vs `nvidia`).
  - **Modo Simulación (Dry-Run)**: Permite probar la instalación viendo cada comando sin alterar el sistema de archivos.
  - **Registro de Auditoría y Rollback**: Historial de transacciones en `~/.local/share/driverfkw/audit_history.jsonl` con capacidad para revertir instalaciones previas.
- 🌐 **Internacionalización y Reportes**:
  - Interfaz en **Español** e **Inglés** mediante GNU gettext.
  - Exportación de informes completos de hardware en formato **JSON** y **Texto plano**.

---

## Estructura del Proyecto

```text
driverfkw/
├── data/
│   ├── drivers_db.json              # Base de datos de controladores y paquetes
│   ├── org.driverfkw.policy         # Política Polkit para elevación pkexec
│   ├── org.driverfkw.DriverFKW.desktop # Acceso directo de escritorio
│   └── org.driverfkw.DriverFKW.svg  # Icono de la aplicación
├── driverfkw/
│   ├── core/                        # Seguridad, ejecutor seguro y auditoría
│   │   ├── audit.py
│   │   ├── runner.py
│   │   └── security.py
│   ├── database/                    # Repositorio de base de datos
│   │   └── repository.py
│   ├── detection/                   # Parsers de hardware (PCI, USB, DMI, CPU, fwupd)
│   │   ├── base.py
│   │   ├── cpu.py
│   │   ├── dmi.py
│   │   ├── engine.py
│   │   ├── fwupd.py
│   │   ├── pci.py
│   │   └── usb.py
│   ├── distro/                      # Capa de abstracción de distros y paquetes
│   │   ├── apt.py
│   │   ├── base.py
│   │   ├── detector.py
│   │   ├── dnf.py
│   │   ├── pacman.py
│   │   └── zypper.py
│   ├── models/                      # Modelos de datos y estados
│   │   ├── device.py
│   │   └── recommendation.py
│   ├── recommendation/              # Motor de evaluación y reglas
│   │   └── engine.py
│   ├── installer/                   # Coordinador de instalación asíncrona
│   │   └── executor.py
│   ├── ui/                          # Interfaz GTK4 + Libadwaita
│   │   ├── app.py
│   │   ├── detail_view.py
│   │   ├── device_row.py
│   │   ├── export_dialog.py
│   │   ├── i18n.py
│   │   ├── install_dialog.py
│   │   └── window.py
│   ├── locale/                      # Traducciones gettext (.po y .mo)
│   │   ├── es/LC_MESSAGES/driverfkw.po
│   │   └── en/LC_MESSAGES/driverfkw.po
│   └── main.py                      # Punto de entrada CLI y GUI
├── packaging/
│   ├── flatpak/org.driverfkw.DriverFKW.yaml
│   ├── appimage/AppRun, build_appimage.sh
│   └── deb/debian/, build_deb.sh
├── tests/                           # Suite de pruebas unitarias
├── pyproject.toml
└── README.md
```

---

## Instalación y Ejecución

### 1. Dependencias del Sistema

#### En Ubuntu 20.04 LTS / Debian:
```bash
sudo apt update
sudo apt install python3 python3-gi gir1.2-gtk-3.0 policykit-1 pciutils usbutils lshw
```

#### En Fedora:
```bash
sudo dnf install python3 python3-gobject gtk3 pciutils usbutils lshw polkit fwupd
```

#### En Arch Linux / Manjaro:
```bash
sudo pacman -S python python-gobject gtk3 pciutils usbutils lshw polkit fwupd
```

### 2. Ejecutar desde el Código Fuente
```bash
# Clonar o entrar al directorio del proyecto
cd driverfkw

# Iniciar la interfaz gráfica GTK4
python3 -m driverfkw.main

# O con modo simulación forzado desde CLI:
python3 -m driverfkw.main --dry-run
```

### 3. Uso en Línea de Comandos (CLI / Headless)
```bash
# Imprimir informe de hardware en la terminal
python3 -m driverfkw.main --cli

# Exportar informe estructurado a JSON
python3 -m driverfkw.main --export-json /tmp/mi_hardware.json

# Exportar informe en texto plano
python3 -m driverfkw.main --export-txt /tmp/mi_hardware.txt
```

### 4. Instalación del Paquete `.deb` (Debian / Ubuntu)
```bash
# Compilar el paquete .deb (se genera en dist/)
./packaging/deb/build_deb.sh

# Instalar
sudo dpkg -i dist/driverfkw_1.0.0_all.deb
sudo apt install -f  # Para resolver dependencias si faltara alguna
```

### 5. Compilación del Paquete AppImage
```bash
./packaging/appimage/build_appimage.sh
```

---

## Cómo Añadir Nuevos Controladores a la Base de Datos

La base de datos central reside en `data/drivers_db.json`. Además, DriverFKW admite **archivos adicionales sin modificar el código original**, colocándolos en:
- Directorio de usuario: `~/.config/driverfkw/drivers.d/*.json`
- Directorio del sistema: `/etc/driverfkw/drivers.d/*.json`

### Estructura de una Entrada

Cada entrada se indexa bajo el tipo de bus (`pci`, `usb`, o `cpu`), usando la tupla `vendor_id:device_id` en minúsculas (o con comodín `vendor:*`):

```json
{
  "pci": {
    "10de:2504": {
      "name": "Controlador oficial propietario NVIDIA (GeForce RTX 3060)",
      "category": "gpu",
      "vendor_name": "NVIDIA Corporation",
      "description_es": "Controlador oficial de NVIDIA con soporte 3D, CUDA y Ray Tracing.",
      "description_en": "Official NVIDIA driver with 3D, CUDA, and Ray Tracing support.",
      "is_proprietary": true,
      "requires_dkms": true,
      "reboot_required": true,
      "secure_boot_warning": true,
      "conflicts_warning": "Se detectó el módulo nouveau activo. La instalación creará una regla en modprobe para deshabilitarlo.",
      "packages": {
        "ubuntu": ["nvidia-driver-550", "nvidia-utils-550"],
        "debian": ["nvidia-driver", "firmware-misc-nonfree"],
        "fedora": ["akmod-nvidia", "xorg-x11-drv-nvidia-cuda"],
        "arch": ["nvidia-dkms", "nvidia-utils"],
        "opensuse": ["x11-video-nvidiaG06"]
      }
    }
  }
}
```

### Parámetros Explicados:
- **`vendor_id:device_id`**: Identificador hexadecimal de 4 caracteres obtenido con `lspci -nn` o `lsusb` (ej. `14e4:43a0`).
- **`category`**: `gpu`, `wifi`, `ethernet`, `bluetooth`, `audio`, `storage`, `fingerprint`, `webcam`, `cpu`.
- **`is_proprietary`**: `true` si el controlador contiene blobs o binarios propietarios.
- **`requires_dkms`**: `true` si el paquete debe compilarse contra los headers del kernel anfitrión.
- **`reboot_required`**: `true` si es imprescindible reiniciar la máquina para cargar los módulos.
- **`secure_boot_warning`**: `true` si se debe advertir al usuario sobre la clave MOK en sistemas con arranque seguro UEFI.
- **`packages`**: Diccionario con los nombres de paquete correspondientes a cada gestor de distribución (`ubuntu`, `debian`, `fedora`, `arch`, `opensuse`).

---

## Ejecución de Pruebas Automatizadas

El proyecto incluye tests unitarios con mocks de salidas reales de hardware:
```bash
python3 -m unittest discover tests
```

---

## Plan de Pruebas Manuales en Máquina Virtual

Para verificar la aplicación en entornos limpios antes de despliegues en producción, ejecute el siguiente plan de pruebas estructurado:

### 1. Ubuntu 24.04 LTS (Noble Numbat)
- **Configuración de la VM**:
  - Habilitar UEFI con Secure Boot activado en VirtualBox / virt-manager.
  - Conectar adaptador WiFi USB (ej. Realtek) o simular GPU NVIDIA mediante device passthrough o mock.
- **Casos de Prueba**:
  1. **Inicio y Detección**:
     - Ejecutar `python3 -m driverfkw.main`.
     - Verificar que la distribución se reconozca como `Ubuntu 24.04` y el gestor sea `apt`.
     - Comprobar que la placa base y BIOS se listen correctamente sin haber solicitado contraseña de `root`.
  2. **Prueba de Modo Simulación (Dry-Run)**:
     - Activar el interruptor "Simulación" en la cabecera.
     - Seleccionar un componente con driver sugerido y pulsar "Instalar Driver".
     - Comprobar que en el terminal embebido aparezca el texto `[MODO SIMULACIÓN / DRY-RUN ACTIVO]` y los comandos `apt-get install -y ...` sin alterar ningún paquete.
  3. **Prueba de Elevación Polkit**:
     - Desactivar "Simulación" y confirmar la instalación.
     - Verificar que aparezca el diálogo nativo de autenticación de Polkit solicitando la contraseña del usuario administrador.
     - Verificar que el progreso y la salida de `apt-get` se transmitan en tiempo real en el cuadro de texto.
  4. **Prueba de Advertencia Secure Boot**:
     - Comprobar que para paquetes DKMS (ej. `bcmwl-kernel-source` o `nvidia-driver`), se muestre la advertencia visual sobre la clave MOK.

### 2. Fedora 40 Workstation
- **Configuración de la VM**:
  - Instalación limpia con gestor `dnf`.
- **Casos de Prueba**:
  1. **Detección de DNF y RPM**:
     - Ejecutar `driverfkw --cli`.
     - Verificar que el informe liste los paquetes en formato RPM y detecte la arquitectura `x86_64`.
  2. **Verificación de RPM Fusion**:
     - Probar la recomendación de GPU NVIDIA: verificar que sugiera `akmod-nvidia` y `xorg-x11-drv-nvidia-cuda`.
     - Verificar que al pulsar instalar se invoque `dnf install -y akmod-nvidia`.
  3. **Exportación de Informe**:
     - Probar el botón de exportación en la cabecera y guardar `hardware_report.json`.
     - Abrir el archivo y validar que el JSON contenga todas las claves requeridas (`summary`, `devices`).

### 3. Arch Linux
- **Configuración de la VM**:
  - Instalación base con kernel `linux` y opcionalmente `linux-zen`.
- **Casos de Prueba**:
  1. **Detección de Kernel y Pacman**:
     - Verificar que la app reconozca el gestor `pacman`.
     - Si el kernel en ejecución es `linux`, verificar que para NVIDIA sugiera `nvidia`; si el kernel es `linux-zen` o `linux-lts`, verificar que recomiende automáticamente `nvidia-dkms`.
  2. **Prueba de Rollback**:
     - Tras realizar una instalación simulada o real, consultar el historial de auditoría en `~/.local/share/driverfkw/audit_history.jsonl`.
     - Probar la acción de reversión y verificar que genere `pacman -R --noconfirm <paquete>`.

### 4. Prueba del Demonio fwupd (Todas las distros)
- **Caso de Prueba**:
  1. Conectar periférico compatible con fwupd (o ejecutar en un portátil Lenovo/Dell/HP físico).
  2. Si `fwupdmgr get-updates` tiene versiones pendientes, verificar que el componente se muestre con el icono azul (`UPDATABLE`) y badge "Actualización disponible".
  3. Verificar que la acción ejecute `fwupdmgr update -y <device-id>`.
