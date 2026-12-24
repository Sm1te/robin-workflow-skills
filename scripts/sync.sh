#!/usr/bin/env bash
set -euo pipefail

# Link the skills in this repo into the discovery directories of Claude Code, Codex and Gemini CLI,
# and optionally install the global rules and the PreToolUse guard hooks.
#
# Usage:
#   bash scripts/sync.sh [--profile <name>] [--extra-skills-dir <path>]...
#                        [--pull] [--install-rules] [--install-hooks] [--dry-run]
#
#   --profile           skill list in profiles/<name>.txt (default: core)
#   --extra-skills-dir  also link every <path>/<name>/SKILL.md, e.g. a private team repo (repeatable)
#   --pull              fast-forward this repo first; refuses when the work tree is dirty
#   --install-rules     install rules/ as the global rules of all three tools (existing files are backed up)
#   --install-hooks     register hooks/ in the Claude Code and Codex settings (existing settings are kept)
#   --dry-run           print what would change

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SKILLS_SRC="$REPO_ROOT/skills"

PROFILE="core"
DO_PULL=0
DO_RULES=0
DO_HOOKS=0
DRY_RUN=0
EXTRA_DIRS=()

REEXEC_ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile) PROFILE="${2:?--profile needs a name}"; REEXEC_ARGS+=(--profile "$PROFILE"); shift 2 ;;
    --extra-skills-dir)
      if ! extra_dir="$(cd "${2:-/nonexistent}" 2>/dev/null && pwd)"; then
        echo "Error: --extra-skills-dir is not a directory: ${2:-}" >&2
        exit 2
      fi
      EXTRA_DIRS+=("$extra_dir"); REEXEC_ARGS+=(--extra-skills-dir "$extra_dir"); shift 2 ;;
    --pull) DO_PULL=1; shift ;;
    --install-rules) DO_RULES=1; REEXEC_ARGS+=(--install-rules); shift ;;
    --install-hooks) DO_HOOKS=1; REEXEC_ARGS+=(--install-hooks); shift ;;
    --dry-run) DRY_RUN=1; REEXEC_ARGS+=(--dry-run); shift ;;
    -h|--help)
      sed -n '4,17p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

run() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

if [[ "$DO_PULL" -eq 1 ]]; then
  branch="$(git -C "$REPO_ROOT" rev-parse --abbrev-ref HEAD)"
  if [[ "$branch" == "HEAD" ]]; then
    echo "Error: repo is on detached HEAD; refusing --pull" >&2
    exit 1
  fi
  if [[ -n "$(git -C "$REPO_ROOT" status --porcelain)" ]]; then
    echo "Error: repo has uncommitted changes; refusing --pull" >&2
    exit 1
  fi
  before_sync_blob="$(git -C "$REPO_ROOT" rev-parse HEAD:scripts/sync.sh 2>/dev/null || true)"
  run git -C "$REPO_ROOT" pull --ff-only
  if [[ "$DRY_RUN" -eq 0 && -z "${AGENT_SKILLS_SYNC_REEXECED:-}" ]]; then
    after_sync_blob="$(git -C "$REPO_ROOT" rev-parse HEAD:scripts/sync.sh 2>/dev/null || true)"
    if [[ -n "$after_sync_blob" && "$before_sync_blob" != "$after_sync_blob" ]]; then
      echo "=== scripts/sync.sh updated by pull; re-executing latest version ==="
      AGENT_SKILLS_SYNC_REEXECED=1 exec bash "$REPO_ROOT/scripts/sync.sh" ${REEXEC_ARGS[@]+"${REEXEC_ARGS[@]}"}
    fi
  fi
fi

# Collect desired skills. DESIRED[i] is linked to DESIRED_SRC[i].
DESIRED=()
DESIRED_SRC=()

is_desired() {
  local needle="$1" x
  for x in ${DESIRED[@]+"${DESIRED[@]}"}; do
    [[ "$x" == "$needle" ]] && return 0
  done
  return 1
}

add_skill() {
  local name="$1" src="$2"
  if [[ ! -f "$src/SKILL.md" ]]; then
    echo "Error: missing canonical skill: $src/SKILL.md" >&2
    exit 1
  fi
  if is_desired "$name"; then
    echo "Error: skill '$name' is provided twice (second source: $src)" >&2
    exit 1
  fi
  DESIRED+=("$name")
  DESIRED_SRC+=("$src")
}

add_profile() {
  local file="$REPO_ROOT/profiles/$1" s
  if [[ ! -f "$file" ]]; then
    echo "Error: profile list not found: $file" >&2
    exit 1
  fi
  while IFS= read -r s; do
    add_skill "$s" "$SKILLS_SRC/$s"
  done < <(grep -vE '^[[:space:]]*(#|$)' "$file" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
}

add_profile "$PROFILE.txt"

for extra_dir in ${EXTRA_DIRS[@]+"${EXTRA_DIRS[@]}"}; do
  found=0
  for skill_md in "$extra_dir"/*/SKILL.md; do
    [[ -f "$skill_md" ]] || continue
    src="$(dirname "$skill_md")"
    add_skill "$(basename "$src")" "$src"
    found=1
  done
  if [[ "$found" -eq 0 ]]; then
    echo "Error: no <name>/SKILL.md under --extra-skills-dir $extra_dir" >&2
    exit 1
  fi
done

# A link is ours when it points into this repo or a given extra dir.
# Links that other tools created must survive a sync.
is_our_link() {
  local target="$1" x
  for x in "$SKILLS_SRC" ${EXTRA_DIRS[@]+"${EXTRA_DIRS[@]}"}; do
    [[ "$target" == "$x/"* ]] && return 0
  done
  return 1
}

sync_root() {
  local root="$1"
  echo "=== Syncing $root (profile=$PROFILE, target=${#DESIRED[@]} skills) ==="
  run mkdir -p "$root"

  # 1. Remove our stale symlinks (never delete real dirs)
  if [[ -d "$root" ]]; then
    for entry in "$root"/*; do
      [[ -e "$entry" || -L "$entry" ]] || continue
      local name
      name="$(basename "$entry")"
      [[ "$name" == .* ]] && continue
      if is_desired "$name"; then
        continue
      fi
      if [[ -L "$entry" ]]; then
        local target
        target="$(readlink "$entry")"
        if is_our_link "$target"; then
          echo "  - remove stale link: $name -> $target"
          run rm "$entry"
        fi
      else
        echo "  [WARN] real directory kept untouched (not in profile): $entry"
      fi
    done
  fi

  # 2. Ensure desired symlinks exist
  local i
  for i in "${!DESIRED[@]}"; do
    local s="${DESIRED[$i]}"
    local dst="$root/$s"
    local src="${DESIRED_SRC[$i]}"
    if [[ -L "$dst" ]]; then
      local cur
      cur="$(readlink "$dst")"
      if [[ "$cur" == "$src" ]]; then
        continue
      fi
      echo "  ~ update link: $s -> $src"
      run ln -sfn "$src" "$dst"
    elif [[ -e "$dst" ]]; then
      echo "  [WARN] real file/dir blocks symlink: $dst (resolve manually)"
    else
      echo "  + add link: $s -> $src"
      run ln -s "$src" "$dst"
    fi
  done
}

sync_root "$HOME/.claude/skills"
sync_root "$HOME/.agents/skills"
sync_root "$HOME/.gemini/skills"

# Always ensure handoff directory exists
run mkdir -p "$HOME/.local/state/agent-handoffs"

# Write stdin to $1. An existing different file is backed up next to it first.
install_file() {
  local dst="$1" tmp bak
  tmp="$(mktemp)"
  cat > "$tmp"
  if [[ -f "$dst" && ! -L "$dst" ]] && cmp -s "$tmp" "$dst"; then
    echo "  up to date: $dst"
  elif [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] write $dst"
  else
    mkdir -p "$(dirname "$dst")"
    if [[ -e "$dst" || -L "$dst" ]]; then
      bak="$dst.bak.$(date +%Y%m%d%H%M%S).$$"
      mv "$dst" "$bak"
      echo "  backup: $bak"
    fi
    cp "$tmp" "$dst"
    echo "  installed: $dst"
  fi
  rm -f "$tmp"
}

if [[ "$DO_RULES" -eq 1 ]]; then
  echo "=== Installing global rules ==="
  install_file "$HOME/.codex/AGENTS.md" < "$REPO_ROOT/rules/AGENTS.md"
  sed "s|__HOME__|$HOME|g" "$REPO_ROOT/rules/CLAUDE.md.tmpl" | install_file "$HOME/.claude/CLAUDE.md"

  # Gemini CLI loads ~/.gemini/GEMINI.md, which also holds its saved memories: only add an import line.
  install_file "$HOME/.gemini/AGENTS.md" < "$REPO_ROOT/rules/AGENTS.md"
  gemini_md="$HOME/.gemini/GEMINI.md"
  if ! grep -qxF '@./AGENTS.md' "$gemini_md" 2>/dev/null; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] append '@./AGENTS.md' to $gemini_md"
    else
      printf '\n@./AGENTS.md\n' >> "$gemini_md"
      echo "  import line added: $gemini_md"
    fi
  fi
fi

if [[ "$DO_HOOKS" -eq 1 ]]; then
  echo "=== Installing PreToolUse git-guard hook ==="
  HOOK_SCRIPT="$REPO_ROOT/hooks/git-guard.py"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run] register PreToolUse hook %q in ~/.claude/settings.json and ~/.codex/hooks.json\n' \
      "python3 $(printf '%q' "$HOOK_SCRIPT")"
  else
    python3 - "$HOME/.claude/settings.json" "$HOME/.codex/hooks.json" "$HOOK_SCRIPT" <<'PY'
import json, os, shlex, sys

claude_path, codex_path, hook_script = sys.argv[1], sys.argv[2], sys.argv[3]

def extract_script_token(command, target_name):
    try:
        tokens = shlex.split(command)
    except ValueError:
        return None
    if len(tokens) == 2 and os.path.basename(tokens[0]).startswith("python") and os.path.basename(tokens[1]) == target_name:
        return tokens[1]
    return None

def upsert_hook(path, event, matcher, script_path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = {}
    if os.path.isfile(path):
        with open(path) as f:
            data = json.load(f)
    hooks = data.setdefault("hooks", {})
    pre = hooks.setdefault(event, [])
    target_real = os.path.realpath(script_path)
    target_name = os.path.basename(script_path)
    cmd = f"python3 {shlex.quote(script_path)}"

    stale_hook = None
    for entry in pre:
        if entry.get("matcher") != matcher:
            continue
        for h in entry.get("hooks", []):
            existing = h.get("command", "")
            tok = extract_script_token(existing, target_name)
            if not tok:
                continue
            if os.path.exists(tok) and os.path.realpath(tok) == target_real:
                print(f"  already present in {path}: {existing}")
                return
            if not os.path.exists(tok) and stale_hook is None:
                stale_hook = h

    if stale_hook is not None:
        old_cmd = stale_hook.get("command", "")
        stale_hook["command"] = cmd
        with open(path, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"  repaired stale hook in {path}: {old_cmd} -> {cmd}")
        return

    pre.append({
        "matcher": matcher,
        "hooks": [{"type": "command", "command": cmd}],
    })
    with open(path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"  installed in {path}: {cmd}")

upsert_hook(claude_path, "PreToolUse", "Bash", hook_script)
upsert_hook(codex_path, "PreToolUse", "Bash", hook_script)
PY
  fi
fi

echo "Done (profile=$PROFILE, skills=${#DESIRED[@]}, dry_run=$DRY_RUN)."
