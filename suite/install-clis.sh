#!/bin/zsh
# Installs (or updates) the latest macOS CLI of every Craft app.
#   - downloads <app>-cli-<ver>-macos-universal.zip + SHA256SUMS.txt from the
#     upstream release (storytold/<app>)
#   - verifies the SHA-256 and the Developer ID signature (team DJ6XS33FX8);
#     anything that fails is not installed
#   - unpacks to ~/craft-suite/bin/<app>/<ver>/ and links <app>-cli into
#     ~/.local/bin (on your PATH)
# usage: install-clis.sh [app ...]   (default: all)
set -u
TEAM=DJ6XS33FX8
ROOT=$HOME/craft-suite
LINKDIR=${CRAFT_LINK_DIR:-$HOME/.local/bin}
if [ $# -gt 0 ]; then APPS=("$@"); else APPS=(vectorcraft lightcraft photocraft pdfcraft filmcraft designcraft effectcraft gridcraft cadcraft deckcraft soundcraft wordcraft figcraft anicraft texturecraft materialcraft); fi
mkdir -p "$ROOT/downloads" "$ROOT/bin" "$LINKDIR"
for app in $APPS; do
  tag=$(gh release view -R "storytold/$app" --json tagName --jq .tagName 2>/dev/null) || { echo "✗ $app: no release"; continue; }
  ver=${tag#v}
  zip="$app-cli-$ver-macos-universal.zip"
  dl="$ROOT/downloads/$app/$ver"; mkdir -p "$dl"
  if [ -x "$ROOT/bin/$app/$ver/$app-cli" ]; then echo "= $app $ver already installed"; ln -sfn "$ROOT/bin/$app/$ver/$app-cli" "$LINKDIR/$app-cli"; continue; fi
  if [ ! -s "$dl/$zip" ] || [ ! -s "$dl/SHA256SUMS.txt" ]; then
    gh release download "$tag" -R "storytold/$app" -p "$zip" -p SHA256SUMS.txt -D "$dl" --clobber >/dev/null 2>&1 || { echo "✗ $app: download failed"; continue; }
  fi
  want=$(awk -v f="$zip" '$2 == f || $2 == "*" f { print $1 }' "$dl/SHA256SUMS.txt")
  got=$(shasum -a 256 "$dl/$zip" | awk '{print $1}')
  if [ -n "$want" ] && [ "$want" != "$got" ]; then
    # a partial or stale download: fetch it once more before giving up
    rm -f "$dl/$zip"
    gh release download "$tag" -R "storytold/$app" -p "$zip" -D "$dl" --clobber >/dev/null 2>&1
    got=$(shasum -a 256 "$dl/$zip" 2>/dev/null | awk '{print $1}')
  fi
  if [ -z "$want" ] || [ "$want" != "$got" ]; then echo "✗ $app: checksum mismatch (not installed)"; rm -f "$dl/$zip"; continue; fi
  tmp=$(mktemp -d); ditto -x -k "$dl/$zip" "$tmp"
  bin=$(find "$tmp" -type f -name "$app-cli" -perm -u+x | head -1)
  [ -z "$bin" ] && bin=$(find "$tmp" -type f -name "$app-cli" | head -1)
  if [ -z "$bin" ]; then echo "✗ $app: no binary in zip"; rm -rf "$tmp"; continue; fi
  if ! codesign --verify --strict "$bin" 2>/dev/null || ! codesign -dv "$bin" 2>&1 | grep -q "TeamIdentifier=$TEAM"; then
    echo "✗ $app: signature check failed (not installed)"; rm -rf "$tmp"; continue
  fi
  mkdir -p "$ROOT/bin/$app"; rm -rf "$ROOT/bin/$app/$ver"; mv "$(dirname "$bin")" "$ROOT/bin/$app/$ver"; rm -rf "$tmp"
  chmod +x "$ROOT/bin/$app/$ver/$app-cli"
  ln -sfn "$ROOT/bin/$app/$ver" "$ROOT/bin/$app/current"
  ln -sfn "$ROOT/bin/$app/$ver/$app-cli" "$LINKDIR/$app-cli"
  echo "✓ $app $ver  sha256 ok · signed by $TEAM · $($LINKDIR/$app-cli --version 2>/dev/null | head -1)"
done
