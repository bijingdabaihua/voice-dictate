#!/usr/bin/env bash
# For development: build a dependency warehouse .venv of Dictate.app。
# Please use the release version build-app.sh(self-contained Python + dependence).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/Dictate.app"

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
cp "$ROOT/packaging/Info.plist" "$APP/Contents/Info.plist"
clang -O2 -o "$APP/Contents/MacOS/Dictate" "$ROOT/packaging/launcher.c"

if [ -f "$ROOT/assets/AppIcon.icns" ]; then
  mkdir -p "$APP/Contents/Resources"
  cp "$ROOT/assets/AppIcon.icns" "$APP/Contents/Resources/AppIcon.icns"
fi

xattr -cr "$APP" >/dev/null 2>&1 || true
codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true

echo "built dev app: $APP"
