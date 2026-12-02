#!/usr/bin/env bash
set -euo pipefail

# Antigravity Harness Shift Installer
# Supports installing as:
#   --plugin     Global Antigravity plugin (~/.gemini/config/plugins/harness-shift) [default]
#   --skill      Global standalone skill (~/.gemini/config/skills/harness-shift)
#   --workspace  Workspace-local skill (<dir>/.agents/skills/harness-shift)
#   --no-hooks   Disable hooks.json when installing as a plugin
#   --uninstall  Remove global plugin/skill installation

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

MODE="plugin"
WORKSPACE_DIR=""
NO_HOOKS=false
PLUGIN_NAME="harness-shift"

usage() {
  cat <<'EOF'
Usage: ./scripts/install.sh [OPTIONS]

Options:
  --plugin                Install as a global Antigravity plugin (default)
                          -> ~/.gemini/config/plugins/harness-shift
  --skill                 Install as a global standalone skill (no hooks)
                          -> ~/.gemini/config/skills/harness-shift
  --workspace <path>      Install as a workspace-local skill
                          -> <path>/.agents/skills/harness-shift
  --no-hooks              When used with --plugin, omit hooks.json
  --uninstall             Remove global plugin and skill installations
  -h, --help              Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --plugin)
      MODE="plugin"
      shift
      ;;
    --skill)
      MODE="skill"
      shift
      ;;
    --workspace)
      MODE="workspace"
      WORKSPACE_DIR="${2:-}"
      if [[ -z "${WORKSPACE_DIR}" ]]; then
        echo "Error: --workspace requires a directory path." >&2
        exit 1
      fi
      shift 2
      ;;
    --no-hooks)
      NO_HOOKS=true
      shift
      ;;
    --uninstall)
      MODE="uninstall"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 1
      ;;
  esac
done

copy_skill_tree() {
  local dest="$1"
  rm -rf "${dest}"
  mkdir -p "${dest}"
  cp -R "${REPO_ROOT}/skills/harness-shift/." "${dest}/"
  # Bundle common.py alongside harness_cli.py so CLI works standalone too
  cp "${REPO_ROOT}/hooks/common.py" "${dest}/scripts/common.py"
  chmod +x "${dest}/scripts/harness_cli.py"
}

if [[ "${MODE}" == "uninstall" ]]; then
  rm -rf "${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  rm -rf "${HOME}/.gemini/config/skills/${PLUGIN_NAME}"
  echo "Uninstalled ${PLUGIN_NAME} from ~/.gemini/config/{plugins,skills}/."
  exit 0
fi

if [[ "${MODE}" == "plugin" ]]; then
  DEST="${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  rm -rf "${DEST}"
  mkdir -p "${DEST}/assets" "${DEST}/rules" "${DEST}/skills/${PLUGIN_NAME}" "${DEST}/hooks"

  cp "${REPO_ROOT}/plugin.json" "${DEST}/plugin.json"
  cp "${REPO_ROOT}/README.md" "${DEST}/README.md"
  cp "${REPO_ROOT}/assets/logo.svg" "${DEST}/assets/logo.svg"
  cp "${REPO_ROOT}/rules/AGENTS.md" "${DEST}/rules/AGENTS.md"
  cp -R "${REPO_ROOT}/skills/harness-shift/." "${DEST}/skills/${PLUGIN_NAME}/"
  cp -R "${REPO_ROOT}/hooks/." "${DEST}/hooks/"
  chmod +x "${DEST}/hooks/"*.py "${DEST}/skills/${PLUGIN_NAME}/scripts/harness_cli.py"

  if [[ "${NO_HOOKS}" == "false" ]]; then
    cp "${REPO_ROOT}/hooks.json" "${DEST}/hooks.json"
  fi

  echo "Installed Harness Shift as a global Antigravity plugin:"
  echo "  ${DEST}"
  if [[ "${NO_HOOKS}" == "true" ]]; then
    echo "  (hooks.json omitted via --no-hooks)"
  else
    echo "  (anti-drift PreInvocation + PostToolUse + Stop verification hooks active)"
  fi
  echo ""
  echo "Try telling Antigravity:"
  echo "  - \"Think like Claude Code for this task\""
  echo "  - \"Switch to Codex CLI mode\""
  echo "  - \"Back to native Antigravity\""
  exit 0
fi

if [[ "${MODE}" == "skill" ]]; then
  DEST="${HOME}/.gemini/config/skills/${PLUGIN_NAME}"
  copy_skill_tree "${DEST}"
  echo "Installed Harness Shift as a global standalone Antigravity skill:"
  echo "  ${DEST}"
  exit 0
fi

if [[ "${MODE}" == "workspace" ]]; then
  WS_ABS="$(cd "${WORKSPACE_DIR}" && pwd)"
  DEST="${WS_ABS}/.agents/skills/${PLUGIN_NAME}"
  copy_skill_tree "${DEST}"
  echo "Installed Harness Shift into workspace:"
  echo "  ${DEST}"
  exit 0
fi
