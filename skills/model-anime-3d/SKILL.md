---
name: model-anime-3d
description: Turns an anime character reference sheet (front, side, back, three-quarter), or a new design inspired by one, into an editable, rigged Blender character with cel shading, face controls, cloth and hair movement with collision, a hairstyle and expressions of its own, talking scenes with natural body language, a Unity-ready FBX, plus a library of 24 ready animations and GLB/FBX/PNG/MP4 exports. Analyses the model against the drawing and corrects it in a loop. Use when the user wants a 3D model, rig, game character or animation library made from a character sheet or drawing, or wants such a model corrected against its drawing.
---

# Anime character sheet to rigged 3D character

Works in Blender 5.3 or newer, on Windows and Mac. All commands go through `scripts/run.py` in this skill's folder (`python` on Windows, `python3` on Mac). `--project` is the character's own folder, outside the skill. Never edit the skill's files for one character: everything specific goes into the project's `character.json`.

## Steps, in this order

1. **Tools.** `run.py check`. If something is missing, show the user the setup command in [references/setup.md](references/setup.md) and ask before running it.
2. **Sheet.** Ask for the reference sheet if there is none. Needed: front and side view, full body. A three-quarter view and larger head pictures make the result better. Tell the user what is missing and what will be guessed.
3. **New project.** `run.py new --project DIR`, copy the sheet to `DIR/reference/sheet.png`.
   **Own design or own drawing?** A new character is only *inspired* by a sheet or by another character, never a copy: `design.mode` stays `"inspired"`. Run `run.py design`: it writes a hairstyle, face proportions and a personal way to smile, laugh and worry that no neighbouring character has. Fill in `design.inspired_by`. Only if the user says that the drawing is their own character and shall be matched exactly, set `"mode": "own"` and skip `design`: [references/design.md](references/design.md).
4. **Measure.** `run.py figures`, `run.py measure VIEW`, look at the pictures, fill in `character.json`: [references/measuring.md](references/measuring.md), [references/settings.md](references/settings.md).
5. **Correction loop.** Repeat until two rounds in a row show nothing left to improve. Do it on your own, without waiting to be asked:
   1. `run.py model`: builds, checks, compares every view with the drawing and stores the round.
   2. Open **every** picture in `DIR/compare` and `DIR/compare/closeups` yourself. Name each difference in plain words ("the chin is too sharp in the side view").
   3. Read the right position off the drawing with `run.py grid VIEW LEFT RIGHT BOTTOM TOP`: drawing and model under the same grid. Never guess a number that can be read off.
   4. Correct `character.json`. Every round must really change the model. One group of values at a time.
   5. `run.py rounds`: closer or worse? Take back a round that made things worse.
   How to look, which angles are never on the sheet, what to do about contradictions: [references/comparing.md](references/comparing.md).
6. **Hidden angles.** Look at what no drawing shows: top of the head, neck under the hair, into the collar or hood, under the hem, soles, and the jaw all the way round. Then `DIR/compare/poses.png`: hands, elbows, hips and knees bent like in an animation. A model that is right in the T-pose can still fail there.
7. **Show the user** the front, side and three-quarter comparison, the preview sheet and the PASS/FAIL list. A shape the user has approved or drawn is fixed: never bend it to solve another problem. Do not continue without their yes.
8. **Full build.** `run.py build` (simulates cloth and hair, takes several minutes): `.blend`, `.glb`, `.fbx`, textures and texture maps in `DIR/out`. Checks the physics too.
9. **Unity**, if wanted: `run.py unity` makes a light rigged FBX with its textures in `DIR/out/unity`: [references/unity.md](references/unity.md).
10. **Animation library**, only if the user wants animations: `run.py library`, then `run.py render` and `run.py export`. Look at one output of every kind: [references/animation.md](references/animation.md).
11. **Talking scene**, if wanted: write the lines into `DIR/talks/ID.json`, `run.py talk ID`, watch the film from start to end: [references/talking.md](references/talking.md).
12. **Report.** `run.py report` and give the user the complete list, the failures too.

A new movement (walk, wave, dance ...) is made **only when the user asks for one**, with the `animate-character` skill.

## Must pass before you say "finished"

- Front, side **and** three-quarter view compared and looked at; jaw, chin and nose bridge checked close up from the side.
- `MODEL PASS`: legs separate, shoes do not touch, knees bend forward, planted feet stay still.
- `DESIGN PASS` (`run.py unique`): hair, face and expressions differ from the standard character and from every other character of the user. The numbers do not see everything: put the heads side by side and look.
- `PHYSICS PASS`: every soft part moves, comes to rest and returns to its shape, hair and skirt stay outside the body in every stored movement, the stored simulation belongs to the current movement.
- Hidden angles and `poses.png` looked at: no skin through cloth, limbs keep their thickness, hands look drawn, not like boards.
- Every animation `PASS`: nothing cuts into anything on any frame, hair and skirt included, no joint jumps, first pose equals last pose.
- Every talking scene `PASS` and watched: mouth closed in the pauses, blinks, breath, no freezing, no snapping.
- Every exported file `PASS` after being opened again.
- A `FAIL` that stays is named to the user with its reason. Never hide it, never raise a tolerance to make it pass.

What went wrong before and which check now catches it: [references/lessons.md](references/lessons.md). What this method cannot do: [references/limits.md](references/limits.md).
