#!/usr/bin/env bash
# Building a self-contained Dictate.app / Dictate-<version>.dmg。
#
# Dependency:
#   - Xcode Command Line Tools（clang）
#   - Network (first download portable Python and wheel）
#
# Optional environment variables:
#   PY_VERSION=3.12.16      Portable Python version
#   PBS_TAG=20261026        python-build-standalone release tag
#   PIP_INDEX_URL=...       pip Mirror (domestic recommendation: Tsinghua source)
#   CODESIGN_IDENTITY=...   Signing identity; if not set ad-hoc Signature
#   SKIP_DMG=1              Build only .app
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$ROOT/packaging/Info.plist")"
PY_VERSION="${PY_VERSION:-3.12.16}"
PBS_TAG="${PBS_TAG:-20261026}"
BUILD="$ROOT/build"
DIST="$ROOT/dist"
APP="$DIST/Dictate.app"
PY_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/cpython-${PY_VERSION}%2B${PBS_TAG}-aarch64-apple-darwin-install_only.tar.gz"

mkdir -p "$BUILD" "$DIST"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app" "$APP/Contents/Resources/site-packages"

# 1. Portable Python(cached to build/）
if [ ! -x "$BUILD/python/bin/python3" ]; then
  echo "==> Download portable Python ${PY_VERSION}（${PBS_TAG}）"
  if [ ! -f "$BUILD/python.tar.gz" ] || ! tar -tzf "$BUILD/python.tar.gz" >/dev/null 2>&1; then
    curl -L --fail --retry 5 --retry-delay 3 -C - -o "$BUILD/python.tar.gz" "$PY_URL"
  fi
  rm -rf "$BUILD/python"
  tar -xzf "$BUILD/python.tar.gz" -C "$BUILD"
  test -x "$BUILD/python/bin/python3"
fi
cp -R "$BUILD/python" "$APP/Contents/Resources/python"
# The interpreter is placed in Contents/MacOS，NSBundle will identify the process as Dictate.app，
# What is shown in the permission pop-up window and system settings is Dictate, instead of python3。
cp "$APP/Contents/Resources/python/bin/python3" "$APP/Contents/MacOS/DictatePython"

# 2. Python Dependency (directly loaded into App, does not depend on the user environment; press requirements Hash cache)
REQ_HASH="$(shasum -a 256 "$ROOT/requirements-app.txt" | awk '{print $1}')"
DEPS_MARKER="$BUILD/.deps-$REQ_HASH"
if [ ! -f "$DEPS_MARKER" ]; then
  echo "==> Install dependencies"
  rm -rf "$BUILD/site-packages"
  mkdir -p "$BUILD/site-packages"
  "$APP/Contents/Resources/python/bin/python3" -m ensurepip --upgrade >/dev/null 2>&1 || true
  PIP_ARGS=(install --no-cache-dir --target "$BUILD/site-packages" -r "$ROOT/requirements-app.txt")
  if [ -n "${PIP_INDEX_URL:-}" ]; then
    PIP_ARGS+=(--index-url "$PIP_INDEX_URL")
  fi
  "$APP/Contents/Resources/python/bin/python3" -m pip "${PIP_ARGS[@]}"
  touch "$DEPS_MARKER"
fi
rm -rf "$APP/Contents/Resources/site-packages"
cp -R "$BUILD/site-packages" "$APP/Contents/Resources/site-packages"

# 3. Application code
cp "$ROOT/dictate.py" "$APP/Contents/Resources/app/dictate.py"
cp "$ROOT/LICENSE" "$ROOT/THIRD_PARTY_NOTICES.md" "$APP/Contents/Resources/"
cp "$ROOT/packaging/Info.plist" "$APP/Contents/Info.plist"
if [ -f "$ROOT/assets/AppIcon.icns" ]; then
  mkdir -p "$APP/Contents/Resources"
  cp "$ROOT/assets/AppIcon.icns" "$APP/Contents/Resources/AppIcon.icns"
fi

# 4. Start shell
clang -mmacosx-version-min=15.0 -O2 -o "$APP/Contents/MacOS/Dictate" "$ROOT/packaging/launcher.c"

# 5. Clear the cache generated during the build process to avoid packaging user directory information
find "$APP/Contents/Resources/site-packages" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$APP/Contents/Resources/site-packages" -name '*.pyc' -delete 2>/dev/null || true
find "$APP/Contents/Resources/python" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$APP/Contents/Resources/python" -name '*.pyc' -delete 2>/dev/null || true
xattr -cr "$APP" >/dev/null 2>&1 || true

# 6. Signature (yes Developer ID just use it, otherwise ad-hoc）
if [ -n "${CODESIGN_IDENTITY:-}" ]; then
  echo "==> Signature:$CODESIGN_IDENTITY"
  codesign --force --deep --options runtime --sign "$CODESIGN_IDENTITY" "$APP"
else
  echo "==> ad-hoc Signature (not notarized; users need to right-click to open it for the first time → open)"
  codesign --force --deep --sign - "$APP"
fi

echo "built: $APP"
du -sh "$APP"

# 7. DMG(with Applications shortcut, drag it in to install)
if [ "${SKIP_DMG:-0}" != "1" ]; then
  DMG="$DIST/Dictate-${VERSION}.dmg"
  STAGE="$BUILD/dmg"
  rm -rf "$STAGE"
  mkdir -p "$STAGE"
  cp -Rc "$APP" "$STAGE/Dictate.app"
  ln -s /Applications "$STAGE/Applications"
  rm -f "$DMG"
  hdiutil create -volname "Dictate" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null
  rm -rf "$STAGE"
  echo "built: $DMG"
fi
