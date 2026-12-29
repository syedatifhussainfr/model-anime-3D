# Setup

Needed: Blender 5.3 or newer and Python 3.9 or newer. Git and GitHub CLI are only for installing or publishing the skill, Claude Desktop is where the skill is used. The setup scripts skip whatever is already installed.

Ask the user before installing. Look first, then install (paths relative to the skill folder):

| | Look only | Install what is missing |
|---|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File scripts/setup_windows.ps1 -CheckOnly` | the same without `-CheckOnly` (uses winget) |
| Mac | `bash scripts/setup_mac.sh --check` | `bash scripts/setup_mac.sh` (uses Homebrew) |

Afterwards, in a new terminal: `run.py check`.

- Blender in an unusual folder: set the environment variable `BLENDER` to the full path of the program.
- An older Blender may stay installed next to the new one; `run.py` takes the newest.
- Slow or crowded computer: `--jobs 1` or `--jobs 2` starts fewer Blenders at the same time.
- When a step stops, the message names its log file in `DIR/logs`.
