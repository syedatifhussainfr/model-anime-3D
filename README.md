# model-anime-3D

Two Claude skills that turn an anime character reference sheet into an editable, rigged 3D character in Blender, and animate it.

| Skill | Command | What it does |
|---|---|---|
| model-anime-3d | `/model-anime-3d:model-anime-3d` | reference sheet in, rigged character, Unity FBX and 24 animations out (`.blend .glb .fbx .png .mp4`) |
| animate-character | `/model-anime-3d:animate-character` | one new 24 fps animation from 12 reference frames; runs only when you ask for it |

Every view is laid over your drawing at 50 % opacity and turned into an outline map (red = drawing, blue = model, black = both agree). Claude names the differences, corrects them and compares again, in a loop. Every animation is checked on every frame. A new character is only inspired by a sheet: it gets a hairstyle, face and expressions of its own, and a check compares it with your other characters. Hair and skirt are simulated with collision. New characters need no code changes: all their values live in one `character.json`.

## Install

```
claude plugin marketplace add syedatifhussainfr/model-anime-3D
claude plugin install model-anime-3d@model-anime-3d
```

Inside Claude Code the last two are `/plugin marketplace add syedatifhussainfr/model-anime-3D` and `/plugin install model-anime-3d@model-anime-3d`.

**Short commands instead** (`/model-anime-3d` and `/animate-character`): copy both folders from `skills/` into your personal skills folder. Keep them next to each other, the second uses the scripts of the first.

```
git clone https://github.com/syedatifhussainfr/model-anime-3D
```

Windows (PowerShell):

```
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item model-anime-3D\skills\* "$HOME\.claude\skills" -Recurse -Force
```

Mac:

```
mkdir -p ~/.claude/skills && cp -R model-anime-3D/skills/* ~/.claude/skills/
```

## Programs it needs

Blender 5.3+ and Python 3.9+. The setup scripts install these together with Git, GitHub CLI and Claude Desktop, and skip whatever is already there. In the folder `skills/model-anime-3d/scripts`:

```
powershell -ExecutionPolicy Bypass -File setup_windows.ps1
bash setup_mac.sh
```

Add `-CheckOnly` (Windows) or `--check` (Mac) to only look.

## Use

> Use the model-anime-3d skill. Here is my reference sheet: ...

> Use the animate-character skill: make my character walk. Here are 12 reference images.

Without Claude, in the same `scripts` folder:

```
python run.py new --project MyCharacter
python run.py design --project MyCharacter
python run.py model --project MyCharacter
python run.py build --project MyCharacter
python run.py unity --project MyCharacter
python run.py library --project MyCharacter
python run.py talk T01 --project MyCharacter
python run.py report --project MyCharacter
python run.py --help
```

## Requirements for the pictures

- **Character:** full body from the front and the side; back, three-quarter and larger head drawings make it better.
- **Animation:** 12 images of the movement, whole body, front view, same camera and size. None available? The skill draws its own storyboard and asks you to agree first.

Suited to standing human anime figures with short to medium hair. Limits: `skills/model-anime-3d/references/limits.md`.

## License

MIT, see `LICENSE`.

## Author

syedatifhussainfr
