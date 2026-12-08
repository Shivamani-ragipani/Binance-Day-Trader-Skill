#!/usr/bin/env bash
# Install skills into ~/.claude/skills (override with CLAUDE_SKILLS_DIR).
set -euo pipefail
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$DEST"
cp -R "$ROOT/skills/"trader-* "$DEST/"
cp -R "$ROOT/shared" "$DEST/shared"
echo "Installed 12 trader skills (11 core + optional smartmoney) + shared/ to $DEST"
echo "Public data needs no key. Paper/testnet is the default."
