#!/bin/bash
# Installs what the skill needs on a Mac and skips everything that is already there:
# Blender 5.3 or newer, Git, GitHub CLI, Python 3 and Claude Desktop. Needs Homebrew (https://brew.sh) only if something is missing.
#   bash setup_mac.sh --check     only look
#   bash setup_mac.sh             install what is missing
set -u
CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1
MISSING=""
newer() { # newer FOUND NEEDED : is FOUND at least NEEDED (major.minor)
  [ -n "$1" ] || return 1
  local a1="${1%%.*}" r="${1#*.}" b1="${2%%.*}" b2="${2#*.}"
  local a2="${r%%.*}"
  [ "$a1" -gt "$b1" ] || { [ "$a1" -eq "$b1" ] && [ "$a2" -ge "$b2" ]; }
}
blender_version() {
  local p v
  for p in "${BLENDER:-}" "$(command -v blender 2>/dev/null)" /Applications/Blender.app/Contents/MacOS/Blender "$HOME/Applications/Blender.app/Contents/MacOS/Blender"; do
    [ -n "$p" ] && [ -x "$p" ] || continue
    v="$("$p" --version 2>/dev/null | sed -n 's/^Blender \([0-9]*\.[0-9]*\).*/\1/p' | head -1)"
    if newer "$v" 5.3; then echo "$v"; return 0; fi
  done
  return 1
}
have() {
  case "$1" in
    blender) blender_version >/dev/null ;;
    git) git --version >/dev/null 2>&1 ;;
    gh) command -v gh >/dev/null 2>&1 ;;
    python) newer "$(python3 --version 2>/dev/null | sed 's/Python //')" 3.9 ;;
    claude) [ -d /Applications/Claude.app ] || [ -d "$HOME/Applications/Claude.app" ] ;;
  esac
}
need() { # need KEY "Name" brew-arguments...
  local key="$1" name="$2"; shift 2
  if have "$key"; then echo "already installed, skipped: $name"; return; fi
  if [ "$CHECK" = 1 ]; then echo "missing: $name"; MISSING="$MISSING $key"; return; fi
  if ! command -v brew >/dev/null 2>&1; then
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
  fi
  if ! command -v brew >/dev/null 2>&1; then echo "Homebrew is missing. Install it from https://brew.sh and run this again."; exit 1; fi
  echo "installing: $name ..."
  brew install "$@"
  have "$key" || { [ "$key" = blender ] && brew upgrade --cask blender; }
  have "$key" || { echo "could not install $name"; MISSING="$MISSING $key"; }
}
need blender "Blender 5.3+" --cask blender
need git "Git" git
need gh "GitHub CLI" gh
need python "Python 3.9+" python
need claude "Claude Desktop" --cask claude
if [ -n "$MISSING" ]; then echo "Not ready. Missing:$MISSING"; exit 1; fi
echo "Everything is there. Next: python3 run.py check"
