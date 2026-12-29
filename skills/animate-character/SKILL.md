---
name: animate-character
description: Makes one new 24 fps animation (walk, wave, bow, gesture ...) for a character built with the model-anime-3d skill, from 12 reference frames, and compares every key frame with its reference. Use only when the user explicitly asks for a new or custom animation of such a character, not while building the model or its standard library.
---

# New animation from 12 reference frames

Uses the scripts of the neighbouring skill: `../model-anime-3d/scripts/run.py` (both skills are installed together). `DIR` is the character's project folder, `ID` a new short name such as `C01`.

## 1. Tell the user what is needed, and ask

- a finished character: `DIR/out` holds its model (`run.py model` or `run.py build`)
- what the movement is, and whether it should loop
- **12 reference images** of the movement, evenly spread from start to end: whole body visible, front view, the same camera, size and background in all twelve, one figure per image, PNG, JPG or WebP. For a loop the last image equals the first
- result: 23 frames at 24 frames per second (about one second), as Blender file, transparent PNG, MP4, GLB and FBX

**Always ask for the 12 images first.** Wait for the answer.

- **They have them:** save as `DIR/animations/ID_reference/01.png` ... `12.png`. Look at all twelve; if frames are missing, cropped or from another angle, say which and ask for new ones.
- **They have none and still want it:** make the reference frames yourself. Write the 12 poses (step 2), run `run.py storyboard ID`, look at the picture, show it to the user and agree on the movement before building.

## 2. Write the poses

Create `DIR/animations/ID.json` with 12 poses; format in [animation.md](../model-anime-3d/references/animation.md). Read the arm angles from the images. Then `run.py lines ID --project DIR`: the red, green and blue lines must lie on upper arm, forearm and hand in every frame. Correct the numbers until they do. (Skip `lines` for your own storyboard.)

## 3. Build and compare

`run.py animation ID --project DIR` builds the clip, checks all 23 frames, compares the 12 key frames with the references and makes the video.

Look at the pictures in `DIR/library/checks` and at `DIR/library/sheets`: reference, model, both at 50 % opacity, and the outline map (red reference, blue model, black both). Say in plain words what differs, frame by frame, correct the poses and repeat.

## 4. Must pass

- movement `PASS`: hands, sleeves, legs and skirt never cut into anything, feet do not slide or sink, first pose equals last pose in a loop
- frames `PASS`: upper arm, forearm and hand within the allowed angle of the reference in all 12 frames
- you looked at every frame and at the movement from the side

Show the user the sheet, the video and the PASS/FAIL list, change it until they are happy, then `run.py export ID --project DIR`.
