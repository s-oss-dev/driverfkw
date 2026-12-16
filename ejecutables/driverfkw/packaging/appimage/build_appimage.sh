#!/usr/bin/env bash
# Build script for DriverFKW AppImage
set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD_DIR="${PROJECT_ROOT}/build/appdir"
OUTPUT_DIR="${PROJECT_ROOT}/dist"

echo "==> Building DriverFKW AppImage"
rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}/usr/bin"
mkdir -p "${BUILD_DIR}/usr/lib/python3/dist-packages"
mkdir -p "${BUILD_DIR}/usr/share/applications"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/scalable/apps"
mkdir -p "${BUILD_DIR}/usr/share/driverfkw"
mkdir -p "${OUTPUT_DIR}"

# 1. Copy source code
cp -r "${PROJECT_ROOT}/driverfkw" "${BUILD_DIR}/usr/lib/python3/dist-packages/"
cp "${PROJECT_ROOT}/data/drivers_db.json" "${BUILD_DIR}/usr/share/driverfkw/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.desktop" "${BUILD_DIR}/usr/share/applications/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.desktop" "${BUILD_DIR}/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.svg" "${BUILD_DIR}/usr/share/icons/hicolor/scalable/apps/"
cp "${PROJECT_ROOT}/data/org.driverfkw.DriverFKW.svg" "${BUILD_DIR}/.DirIcon"
cp "${PROJECT_ROOT}/packaging/appimage/AppRun" "${BUILD_DIR}/AppRun"
chmod +x "${BUILD_DIR}/AppRun"

# 2. Check for appimagetool
if command -v appimagetool &>/dev/null; then
    echo "==> Packaging with appimagetool..."
    appimagetool "${BUILD_DIR}" "${OUTPUT_DIR}/DriverFKW-x86_64.AppImage"
    echo "==> AppImage created at: ${OUTPUT_DIR}/DriverFKW-x86_64.AppImage"
else
    echo "==> appimagetool not found on PATH. Prepared AppDir at ${BUILD_DIR}."
    echo "    To generate the single-file AppImage, run:"
    echo "    wget https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    echo "    chmod +x appimagetool-x86_64.AppImage"
    echo "    ./appimagetool-x86_64.AppImage ${BUILD_DIR} ${OUTPUT_DIR}/DriverFKW-x86_64.AppImage"
fi
