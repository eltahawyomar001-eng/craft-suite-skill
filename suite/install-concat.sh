#!/bin/zsh
# Installs Concat (the craft suite's short-form video editor, jub0t/Concat)
# without sudo and without touching /Applications:
#   - downloads Concat-<ver>-macos-arm64.dmg of the latest (or given) GitHub
#     release into ~/craft-suite/downloads/concat-<ver>/;
#   - verifies its SHA-256 against the digest GitHub publishes for the asset
#     and against the release's SHA256SUMS (refuses on mismatch). Upstream does
#     not notarize the macOS build; the signature status is reported, not hidden;
#   - mounts the DMG with -nobrowse (no Finder window), copies Concat.app to
#     ~/craft-suite/apps/concat/, clears the quarantine flag only after the
#     checksums matched, and deletes the DMG to save disk;
#   - links ~/.local/bin/concat-mcp (headless MCP server, never opens a window).
# usage: install-concat.sh [vX.Y.Z]
set -euo pipefail
REPO=jub0t/Concat
TAG=${1:-$(gh api repos/$REPO/releases/latest --jq .tag_name)}
VER=${TAG#v}
ARCH=$([ "$(uname -m)" = arm64 ] && echo arm64 || echo x86_64)
DMG="Concat-$VER-macos-$ARCH.dmg"
DL="$HOME/craft-suite/downloads/concat-$VER"
APPS="$HOME/craft-suite/apps/concat"
mkdir -p "$DL" "$APPS" "$HOME/.local/bin"

want=$(gh api repos/$REPO/releases/tags/$TAG --jq ".assets[] | select(.name==\"$DMG\") | .digest" | sed 's/^sha256://')
[ -n "$want" ] || { echo "no $DMG digest on release $TAG"; exit 1; }
[ -f "$DL/$DMG" ] || gh release download "$TAG" --repo $REPO --pattern "$DMG" --dir "$DL"
gh release download "$TAG" --repo $REPO --pattern SHA256SUMS --dir "$DL" --clobber
got=$(shasum -a 256 "$DL/$DMG" | awk '{print $1}')
sums=$(awk -v f="$DMG" '$2==f || $2=="*"f {print $1}' "$DL/SHA256SUMS")
if [ "$got" != "$want" ] || [ "$got" != "$sums" ]; then
  echo "SHA-256 MISMATCH for $DMG ($TAG): got $got, GitHub digest $want, SHA256SUMS $sums; not installing"; exit 1
fi
echo "Concat $TAG: SHA-256 matches the GitHub digest and SHA256SUMS ($got)"

MNT=$(mktemp -d /tmp/concat-dmg.XXXXXX)
hdiutil attach -nobrowse -readonly -mountpoint "$MNT" "$DL/$DMG" >/dev/null
trap 'hdiutil detach -quiet "$MNT" 2>/dev/null || true; rmdir "$MNT" 2>/dev/null || true' EXIT
rm -rf "$APPS/Concat.app"
cp -R "$MNT/Concat.app" "$APPS/"
hdiutil detach -quiet "$MNT"; trap - EXIT; rmdir "$MNT"
xattr -dr com.apple.quarantine "$APPS/Concat.app" 2>/dev/null || true
echo "signature: $( (codesign -dv "$APPS/Concat.app" 2>&1 || true) | grep -E '^(Authority|Signature|TeamIdentifier)' | head -2 | tr '\n' ' ')"
echo "$TAG" > "$APPS/VERSION"
rm -f "$DL/$DMG"

ln -sf "$HOME/craft-suite/bin/concat-mcp" "$HOME/.local/bin/concat-mcp"
echo "installed: $APPS/Concat.app ($(file -b "$APPS/Concat.app/Contents/MacOS/concat" | cut -d' ' -f1-4))"
