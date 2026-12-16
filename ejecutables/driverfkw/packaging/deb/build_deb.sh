#!/usr/bin/env bash
# Direct .deb packager using dpkg-deb for Ubuntu 20.04 & Debian
set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PACKAGE_VERSION="1.0.0"
ARCH="all"
DEB_NAME="driverfkw_${PACKAGE_VERSION}_${ARCH}"
BUILD_ROOT="${PROJECT_ROOT}/build/${DEB_NAME}"
OUTPUT_DIR="${PROJECT_ROOT}/dist"

echo "==> Building Debian Package for Ubuntu 20.04: ${DEB_NAME}.deb"
rm -rf "${BUILD_ROOT}"
mkdir -p "${BUILD_ROOT}/DEBIAN"
mkdir -p "${BUILD_ROOT}/usr/bin"
mkdir -p "${BUILD_ROOT}/usr/lib/python3/dist-packages/driverfkw"
mkdir -p "${BUILD_ROOT}/usr/share/driverfkw"
mkdir -p "${BUILD_ROOT}/usr/share/applications"
mkdir -p "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps"
mkdir -p "${BUILD_ROOT}/usr/share/polkit-1/actions"
mkdir -p "${OUTPUT_DIR}"

# Control file for Ubuntu 20.04
cat << 'EOF' > "${BUILD_ROOT}/DEBIAN/control"
Package: driverfkw
Version: 1.0.0
Section: utils
Priority: optional
Architecture: all
Maintainer: DriverFKW Team <team@driverfkw.org>
Depends: python3, python3-gi, gir1.2-gtk-3.0, policykit-1 | pkexec, pciutils, usbutils, lshw
Recommends: fwupd
Description: Hardware scanner and driver installer for Linux
 DriverFKW scans hardware components, identifies kernel drivers and
 firmware status, and provides one-click recommendations and installation
 of official proprietary or open-source drivers and firmware.
 Compatible with Ubuntu 20.04 LTS (Python 3.8 and GTK3).
EOF

cp "${PROJECT_ROOT}/packaging/deb/debian/postinst" "${BUILD_ROOT}/DEBIAN/"
chmod 755 "${BUILD_ROOT}/DEBIAN/postinst"

# Application files (clean out __pycache__)
find "${PROJECT_ROOT}/driverfkw" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
cp -r "${PROJECT_ROOT}/driverfkw/"* "${BUILD_ROOT}/usr/lib/python3/dist-packages/driverfkw/"
cp "${PROJECT_ROOT}/data/drivers_db.json" "${BUILD_ROOT}/usr/share/driverfkw/"
cp "${PROJECT_ROOT}/data/org.driverfkw.policy" "${BUILD_ROOT}/usr/share/polkit-1/actions/"

# Desktop files and icons
cp "${PROJECT_ROOT}/data/driverfkw.desktop" "${BUILD_ROOT}/usr/share/applications/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.desktop" "${BUILD_ROOT}/usr/share/applications/"
cp "${PROJECT_ROOT}/data/driverfkw.svg" "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.svg" "${BUILD_ROOT}/usr/share/icons/hicolor/scalable/apps/"

# Launcher script in /usr/bin/driverfkw
cat << 'EOF' > "${BUILD_ROOT}/usr/bin/driverfkw"
#!/bin/sh
exec python3 -m driverfkw.main "$@"
EOF
chmod 755 "${BUILD_ROOT}/usr/bin/driverfkw"

# Build package
dpkg-deb --build --root-owner-group "${BUILD_ROOT}" "${OUTPUT_DIR}/${DEB_NAME}.deb"
echo "==> Package successfully built at: ${OUTPUT_DIR}/${DEB_NAME}.deb"
