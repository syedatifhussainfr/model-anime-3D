---
name: model-anime-3d
description: Turns an anime character reference sheet (front, side, back, three-quarter) into an editable, rigged Blender character with cel shading, face controls, cloth and hair movement, plus a library of 24 ready animations and GLB/FBX/PNG/MP4 exports. Use when the user wants a 3D model, rig, game character or animation library made from a character sheet or drawing, or wants such a model corrected against its drawing.
---

# Anime character sheet to rigged 3D character

Works in Blender 5.3 or newer, on Windows and Mac. All commands go through `scripts/run.py` in this skill's folder (`python` on Windows, `python3` on Mac). `--project` is the character's own folder, outside the skill. Never edit the skill's files for one character: everything specific goes into the project's `character.json`.

## Steps, in this order

1. **Tools.** `run.py check`. If something is missing, show the user the setup command in [references/setup.md](references/setup.md) and ask before running it.
2. **Sheet.** Ask for the reference sheet if there is none. Needed: front and side view, full body. A three-quarter view and larger head pictures make the result better. Tell the user what is missing and what will be guessed.
3. **New project.** `run.py new --project DIR`, copy the sheet to `DIR/reference/sheet.png`.
4. **Measure.** `run.py figures`, `run.py measure VIEW`, look at the pictures, fill in `character.json`: [references/measuring.md](references/measuring.md), [references/settings.md](references/settings.md).
5. **Model.** `run.py model`. Builds, checks legs, feet and geometry, compares every view with the drawing.
6. **Look.** Open **every** picture in `DIR/compare` yourself. Say in plain words what is wrong ("the chin is too sharp in the side view"), correct `character.json`, go back to 5: [references/comparing.md](references/comparing.md).
7. **Show the user** the front, side and three-quarter comparison, the preview sheet and the PASS/FAIL list. Repeat 5 to 7 until the user is happy. Do not continue without their yes.
8. **Full build.** `run.py build` (simulates cloth and hair, takes several minutes): `.blend`, `.glb`, `.fbx`, textures in `DIR/out`.
9. **Animation library.** `run.py library`, then `run.py render` and `run.py export`. Look at one output of every kind: [references/animation.md](references/animation.md).
10. **Report.** `run.py report` and give the user the complete list, the failures too.

A new movement (walk, wave, dance ...) is made **only when the user asks for one**, with the `animate-character` skill.

## Must pass before you say "finished"

- Front, side **and** three-quarter view compared and looked at; jaw, chin and nose bridge checked close up from the side.
- `MODEL PASS`: legs separate, shoes do not touch, knees bend forward, planted feet stay still.
- Every animation `PASS`: nothing cuts into anything on any frame, first pose equals last pose.
- Every exported file `PASS` after being opened again.
- A `FAIL` that stays is named to the user with its reason. Never hide it, never raise a tolerance to make it pass.

What went wrong before and which check now catches it: [references/lessons.md](references/lessons.md). What this method cannot do: [references/limits.md](references/limits.md).
