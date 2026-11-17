#!/bin/zsh
# Forks every Craft-suite repo (listed in .suite-repos) into your GitHub
# account. GitHub throttles fork creation, so this backs off (5→15 min) and
# skips forks that already exist — safe to re-run any time.
ME=${CRAFT_GH_USER:-$(gh api user --jq .login)}
while read -r r; do
  [ -z "$r" ] && continue
  wait=300
  for attempt in 1 2 3 4 5 6 7 8; do
    if gh repo view "$ME/$r" >/dev/null 2>&1; then echo "$(date +%H:%M) $r :: exists"; break; fi
    out=$(gh repo fork "storytold/$r" --clone=false --default-branch-only 2>&1 | tail -1)
    echo "$(date +%H:%M) $r :: attempt $attempt :: $out"
    case "$out" in
      *"github.com/$ME/"*) break ;;
      *"no Git content"*) echo "   (upstream repo is empty; nothing to fork yet)"; break ;;
    esac
    sleep $wait; [ $wait -lt 900 ] && wait=$((wait + 150))
  done
done < "$HOME/craft-suite/.suite-repos"
