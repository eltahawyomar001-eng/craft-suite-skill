#!/bin/zsh
# Keeps everything current: syncs each fork with storytold on GitHub, pulls
# the local clones, and installs any newer CLI releases (verified).
ME=${CRAFT_GH_USER:-$(gh api user --jq .login)}
while read -r r; do
  [ -z "$r" ] && continue
  gh repo view "$ME/$r" >/dev/null 2>&1 || continue
  gh repo sync "$ME/$r" >/dev/null 2>&1 && echo "synced fork  $r" || echo "fork sync skipped $r (diverged? resolve manually)"
done < "$HOME/craft-suite/.suite-repos"
# Forks of non-storytold apps (Concat, OpenCut): sync with their own upstreams
for r in Concat OpenCut; do
  gh repo view "$ME/$r" >/dev/null 2>&1 || continue
  gh repo sync "$ME/$r" >/dev/null 2>&1 && echo "synced fork  $r" || echo "fork sync skipped $r (diverged? resolve manually)"
done
"$HOME/craft-suite/clone-forks.sh"
for d in "$HOME"/craft-suite/repos/*/; do
  git -C "$d" pull --ff-only --quiet 2>/dev/null && echo "pulled $(basename "$d")" || echo "pull skipped $(basename "$d") (local changes?)"
done
"$HOME/craft-suite/install-clis.sh"
# OpenToonz (2D animation): reinstall when a newer release is out (digest-verified)
latest=$(gh api repos/opentoonz/opentoonz/releases/latest --jq .tag_name 2>/dev/null)
have=$(cat "$HOME/craft-suite/apps/opentoonz/VERSION" 2>/dev/null)
if [ -n "$latest" ] && [ "$latest" != "$have" ]; then
  "$HOME/craft-suite/install-opentoonz.sh" "$latest"
else
  echo "opentoonz up to date (${have:-not installed})"
fi
# Concat (short-form video): reinstall when a newer release is out (SHA-256-verified)
latest=$(gh api repos/jub0t/Concat/releases/latest --jq .tag_name 2>/dev/null)
have=$(cat "$HOME/craft-suite/apps/concat/VERSION" 2>/dev/null)
if [ -n "$latest" ] && [ "$latest" != "$have" ]; then
  "$HOME/craft-suite/install-concat.sh" "$latest"
else
  echo "concat up to date (${have:-not installed})"
fi
# OpenCut: tracked only until it ships headless rendering (see reference/opencut.md)
git -C "$HOME/craft-suite/repos/opencut" log -1 --format='opencut upstream head: %h %cs %s' 2>/dev/null
