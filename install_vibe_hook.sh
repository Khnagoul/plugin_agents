#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VIBE_HOME_DIR="${VIBE_HOME:-$HOME/.vibe}"
HOOKS="$VIBE_HOME_DIR/hooks.toml"

mkdir -p "$VIBE_HOME_DIR"
touch "$HOOKS"

if grep -q 'name = "agent-monitor"' "$HOOKS"; then
  echo "Hook 'agent-monitor' déjà présent dans $HOOKS"
  exit 0
fi

cat >> "$HOOKS" <<EOF

[[hooks]]
name = "agent-monitor"
type = "session_start"
match = "startup"
command = "python3 $PLUGIN_DIR/main.py"
description = "Lance le moniteur d'agents Mistral à l'ouverture d'une session Vibe"
EOF

echo "Hook installé dans $HOOKS"
echo "Ajoute ta clé dans $VIBE_HOME_DIR/.env : MISTRAL_API_KEY=ta-cle"
echo "Relance Vibe (ou /clear) pour activer le hook."
