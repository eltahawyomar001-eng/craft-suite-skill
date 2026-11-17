#!/bin/zsh
# Regenerates reference/<app>.md from the installed CLIs (help text + live MCP
# tool list). Run after ~/craft-suite/install-clis.sh updates anything.
SK=$HOME/.claude/skills/craft-suite
mkdir -p "$SK/reference"
tmp=$(mktemp -d)
for l in $HOME/.local/bin/*craft-cli; do
  app=$(basename "$l" -cli)
  out="$SK/reference/$app.md"
  {
    echo "# $app — $("$l" --version 2>&1 | head -1)"
    echo
    echo "Generated $(date +%Y-%m-%d) from the installed CLI. Regenerate: \`scripts/gen_reference.sh\`."
    echo
    echo "## Command line (\`$app-cli --help\`)"
    echo
    echo '```'
    "$l" --help 2>&1 | head -150
    echo '```'
    echo
    echo "## MCP tools (\`craft_mcp.py tools $app\`)"
    echo
    (cd "$tmp" && perl -e "alarm 90; exec @ARGV" python3 -I "$SK/scripts/craft_mcp.py" tools "$app" --root "$tmp" 2>&1 | head -120)
    echo
    echo "Find engine commands: \`craft_mcp.py commands $app --grep <word>\` (ids + parameter docs)."
  } > "$out"
  echo "$app: $(grep -c '^- ' "$out") MCP tools → $out"
done
# Concat (headless MCP server, no *-cli): live tool list into reference/concat-tools.md.
# reference/concat.md holds the hand-written, tested notes and is never overwritten.
if [ -x "$HOME/craft-suite/bin/concat-mcp" ]; then
  out="$SK/reference/concat-tools.md"
  {
    echo "# concat: MCP tools ($("$HOME/craft-suite/bin/concat-mcp" version))"
    echo
    echo "Generated $(date +%Y-%m-%d) from the installed Concat. Regenerate: \`scripts/gen_reference.sh\`. Tested usage and gotchas: \`reference/concat.md\`."
    echo
    (cd "$tmp" && perl -e "alarm 90; exec @ARGV" python3 -I "$SK/scripts/craft_mcp.py" tools concat 2>&1 | head -120)
    echo
    echo "Edit ops for \`edit_apply\` (\`command.op\`): see the tool's input schema (\`craft_mcp.py\` can dump it) or reference/concat.md."
  } > "$out"
  echo "concat: $(grep -c '^- ' "$out") MCP tools → $out"
fi
rm -rf "$tmp"
