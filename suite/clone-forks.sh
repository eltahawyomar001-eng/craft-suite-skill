#!/bin/zsh
# Clones every craft-suite fork you own into ~/craft-suite/repos (origin = your
# fork, upstream = storytold). Safe to re-run: existing clones just fetch.
ME=${CRAFT_GH_USER:-eltahawyomar001-eng}
DEST=${CRAFT_REPOS:-$HOME/craft-suite/repos}
mkdir -p "$DEST"
while read -r r; do
  [ -z "$r" ] && continue
  if ! gh repo view "$ME/$r" >/dev/null 2>&1; then echo "skip  $r (no fork yet)"; continue; fi
  if [ -d "$DEST/$r/.git" ]; then
    git -C "$DEST/$r" fetch --quiet origin && git -C "$DEST/$r" fetch --quiet upstream 2>/dev/null; echo "fetch $r"; continue
  fi
  case "$r" in
    artcraft|artcraft-services) opts=(--filter=blob:none) ;;  # 1.3 GB each: blobs on demand
    *) opts=() ;;
  esac
  if git clone --quiet "${opts[@]}" "https://github.com/$ME/$r.git" "$DEST/$r"; then
    git -C "$DEST/$r" remote add upstream "https://github.com/storytold/$r.git"
    echo "clone $r"
  else
    echo "FAIL  $r"
  fi
done < "$HOME/craft-suite/.suite-repos"
