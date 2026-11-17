#!/bin/zsh
# Installs the craft suite's audio pipeline without sudo and without touching
# /Applications. Every download is checked against the SHA-256 digest GitHub
# publishes for the release asset (refuses on mismatch); sources are cloned into
# ~/craft-suite/repos/<name>.
#
#   soundtrack   ACE-Step 1.5 (music generation, MIT)  -> repos/ACE-Step-1.5 (+ .venv via uv), models/ace-step
#                LMMS 1.3 (arrangement, looping, GPL)  -> apps/lmms/LMMS.app
#   sfx          Surge XT (synth, GPL) as surgepy       -> apps/surge/surgepy*.so (+ factory patches)
#                jfxr (sfxr-style FX, BSD)             -> repos/jfxr/lib/dist
#   finishing    Audacity 3.7 (edit/clean/export, GPL) -> apps/audacity/Audacity.app
#                (3.7, not 4.x: 4.x has no mod-script-pipe scripting)
#
# usage: install-audio.sh [lmms] [audacity] [surge] [jfxr] [acestep] [acestep-models]
#        (no arguments = everything except acestep-models, the 10 GB model download)
set -euo pipefail
CS="$HOME/craft-suite"
APPS="$CS/apps"
DL="$CS/downloads"
REPOS="$CS/repos"
mkdir -p "$APPS" "$DL" "$REPOS" "$HOME/.local/bin"
want=("$@")
[ ${#want[@]} -gt 0 ] || want=(lmms audacity surge jfxr acestep)

# fetch REPO TAG ASSET DIR: download a release asset and verify its digest
fetch() {
  local repo=$1 tag=$2 asset=$3 dir=$4
  mkdir -p "$dir"
  local digest
  digest=$(gh api "repos/$repo/releases/tags/$tag" --jq ".assets[] | select(.name==\"$asset\") | .digest" | sed 's/^sha256://')
  [ -n "$digest" ] || { echo "no digest for $asset on $repo $tag"; return 1; }
  [ -f "$dir/$asset" ] || gh release download "$tag" --repo "$repo" --pattern "$asset" --dir "$dir"
  local got
  got=$(shasum -a 256 "$dir/$asset" | awk '{print $1}')
  if [ "$got" != "$digest" ]; then
    echo "SHA-256 MISMATCH for $asset: got $got want $digest — not installing"; return 1
  fi
  echo "$asset: SHA-256 matches the GitHub release digest"
}

# from_dmg DMG APPNAME DEST: copy APPNAME out of a disk image into DEST
from_dmg() {
  local dmg=$1 app=$2 dest=$3 mnt
  mnt=$(mktemp -d)
  hdiutil attach -nobrowse -readonly -quiet -mountpoint "$mnt" "$dmg"
  mkdir -p "$dest"
  rm -rf "$dest/$app"
  cp -R "$mnt/$app" "$dest/"
  hdiutil detach -quiet "$mnt"
  rmdir "$mnt" 2>/dev/null || true
  xattr -dr com.apple.quarantine "$dest/$app" 2>/dev/null || true
  local who
  who=$(codesign -dvv "$dest/$app" 2>&1 | grep -E "^Authority=Developer ID Application" | head -1 | sed 's/^Authority=//')
  echo "  signature: ${who:-ad-hoc only (unsigned upstream; trusted by the release digest above)}"
}

for w in "${want[@]}"; do
  case $w in
  lmms)
    TAG=v1.3.0-alpha.2; ASSET=lmms-1.3.0-alpha.2-mac11.0-arm64.dmg
    fetch LMMS/lmms $TAG $ASSET "$DL/lmms"
    from_dmg "$DL/lmms/$ASSET" LMMS.app "$APPS/lmms"
    echo $TAG > "$APPS/lmms/VERSION"
    ;;
  audacity)
    TAG=Audacity-3.7.9; ASSET=audacity-macOS-3.7.9-arm64.dmg
    fetch audacity/audacity $TAG $ASSET "$DL/audacity"
    from_dmg "$DL/audacity/$ASSET" Audacity.app "$APPS/audacity"
    echo $TAG > "$APPS/audacity/VERSION"
    ;;
  surge)
    # surgepy: Surge XT's engine as a Python module, for offline rendering
    [ -d "$REPOS/surge/.git" ] || git clone --depth 1 --recurse-submodules --shallow-submodules https://github.com/surge-synthesizer/surge.git "$REPOS/surge"
    PY=$(uv python find 3.12 2>/dev/null || (uv python install 3.12 >/dev/null && uv python find 3.12))
    cmake -S "$REPOS/surge" -B "$REPOS/surge/ignore/bpy" -DSURGE_BUILD_PYTHON_BINDINGS=ON -DCMAKE_BUILD_TYPE=Release \
      -DPython3_EXECUTABLE="$PY" -DPYTHON_EXECUTABLE="$PY" >/dev/null
    cmake --build "$REPOS/surge/ignore/bpy" --parallel --target surgepy
    mkdir -p "$APPS/surge"
    cp "$REPOS"/surge/ignore/bpy/src/surge-python/surgepy*.so "$APPS/surge/"
    rm -rf "$APPS/surge/data"
    cp -R "$REPOS/surge/resources/data" "$APPS/surge/data"
    (cd "$REPOS/surge" && git rev-parse --short HEAD) > "$APPS/surge/VERSION"
    echo "$PY" > "$APPS/surge/PYTHON"
    ;;
  jfxr)
    [ -d "$REPOS/jfxr/.git" ] || git clone --depth 1 https://github.com/ttencate/jfxr.git "$REPOS/jfxr"
    (cd "$REPOS/jfxr/lib" && npm install --no-audit --no-fund --silent && npm run build --silent)
    ;;
  acestep)
    [ -d "$REPOS/ACE-Step-1.5/.git" ] || git clone --depth 1 https://github.com/ace-step/ACE-Step-1.5.git "$REPOS/ACE-Step-1.5"
    (cd "$REPOS/ACE-Step-1.5" && uv sync)
    ;;
  acestep-models)
    # the main bundle (10.1 GB): 2B turbo DiT 4.8, 1.7B LM 3.8, Qwen3 text encoder 1.2, VAE 0.3
    export ACESTEP_CHECKPOINTS_DIR="$CS/models/ace-step"
    mkdir -p "$ACESTEP_CHECKPOINTS_DIR"
    (cd "$REPOS/ACE-Step-1.5" && uv run acestep-download --dir "$ACESTEP_CHECKPOINTS_DIR")
    ;;
  *) echo "unknown part: $w"; exit 1 ;;
  esac
done

for t in lmms-cli audacity-cli surge-render jfxr-render acestep-gen; do
  [ -f "$CS/bin/$t" ] && ln -sf "$CS/bin/$t" "$HOME/.local/bin/$t"
done
echo "audio pipeline: done (${want[*]})"
