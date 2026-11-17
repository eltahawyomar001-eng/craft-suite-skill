#!/bin/zsh
# Installs OpenToonz (the craft suite's 2D animation app) without sudo and
# without touching /Applications:
#   - downloads OpenToonz.pkg of the latest (or given) GitHub release of
#     opentoonz/opentoonz into ~/craft-suite/downloads/opentoonz-<ver>/;
#   - verifies its SHA-256 against the digest GitHub publishes for the asset
#     (refuses on mismatch). Upstream does not code-sign the pkg — that is
#     reported, not hidden (Homebrew disabled its cask for the same reason);
#   - expands the pkg (pkgutil --expand-full) and installs OpenToonz.app plus
#     its "stuff" folder as ~/craft-suite/apps/opentoonz/{OpenToonz.app,portablestuff}
#     (portable mode: OpenToonz finds its config next to the working dir);
#   - links ~/.local/bin/opentoonz-cli.
# usage: install-opentoonz.sh [vX.Y.Z]
set -euo pipefail
REPO=opentoonz/opentoonz
TAG=${1:-$(gh api repos/$REPO/releases/latest --jq .tag_name)}
VER=${TAG#v}
DL="$HOME/craft-suite/downloads/opentoonz-$VER"
APPS="$HOME/craft-suite/apps/opentoonz"
mkdir -p "$DL" "$HOME/.local/bin"

want=$(gh api repos/$REPO/releases/tags/$TAG --jq '.assets[] | select(.name=="OpenToonz.pkg") | .digest' | sed 's/^sha256://')
[ -n "$want" ] || { echo "no OpenToonz.pkg digest on release $TAG"; exit 1; }
[ -f "$DL/OpenToonz.pkg" ] || gh release download "$TAG" --repo $REPO --pattern OpenToonz.pkg --dir "$DL"
got=$(shasum -a 256 "$DL/OpenToonz.pkg" | awk '{print $1}')
if [ "$got" != "$want" ]; then
  echo "SHA-256 MISMATCH for OpenToonz.pkg ($TAG): got $got want $want — not installing"; exit 1
fi
echo "OpenToonz $TAG: SHA-256 matches the GitHub release digest ($got)"
(pkgutil --check-signature "$DL/OpenToonz.pkg" || true) | sed -n 2p | sed 's/^ */signature: /'

rm -rf "$DL/expanded"
pkgutil --expand-full "$DL/OpenToonz.pkg" "$DL/expanded"
payload="$DL/expanded/OpenToonzBuild.pkg"
mkdir -p "$APPS"
rm -rf "$APPS/OpenToonz.app"
cp -R "$payload/Payload/Applications/OpenToonz.app" "$APPS/"
if [ ! -d "$APPS/portablestuff" ]; then
  tar xjf "$payload/Scripts/stuff.tar.bz2" -C "$APPS"
  mv "$APPS/stuff" "$APPS/portablestuff"
else
  echo "kept existing portablestuff (your settings, presets, library)"
fi
echo "$TAG" > "$APPS/VERSION"
ln -sf "$HOME/craft-suite/bin/opentoonz-cli" "$HOME/.local/bin/opentoonz-cli"
echo "installed: $APPS ($(file -b "$APPS/OpenToonz.app/Contents/MacOS/tcomposer" | cut -d' ' -f1-3))"
"$HOME/.local/bin/opentoonz-cli" version
