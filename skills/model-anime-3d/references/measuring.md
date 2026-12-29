# Measuring the sheet

**Units.** The model is measured in units: ground 0, chin always 782, whatever the size of the picture. `x` runs from the middle to the character's left, `forward` towards the viewer in the front view, heights upwards. Face, hair and cap heights count from the chin. `height_m` only sets the final size in metres.

1. `run.py figures` finds the drawn figures and prints for each the crop, ground line and middle axis; it also prints the background colour. Look at `measure/figures.png`. Labels and titles on the sheet are not part of the character.
2. In the front figure read the picture row of the chin tip (`chin_y`). `scale = (ground_y - chin_y) / 782`.
3. Fill `reference.background` and `reference.views`:

```json
"views": {
 "front": {"angle": 0,   "axis_x": 186, "ground_y": 1020, "scale": 1.0, "crop": [20, 30, 330, 1000], "zoom": 1.6},
 "side":  {"angle": -90, "axis_x": 463, "ground_y": 1020, "scale": 1.0, "crop": [340, 30, 240, 1000], "zoom": 1.6},
 "face_profile": {"angle": -90, "axis_x": 463, "ground_y": 1020, "scale": 1.0, "crop": [475, 85, 75, 170], "zoom": 12, "profile": true},
 "head_threequarter": {"angle": -33, "axis_x": 1700, "chin_y": 562, "scale": 2.33, "crop": [1400, 80, 510, 520], "zoom": 1.9}
}
```

   - `angle`: 0 front, 180 back, 90 when the character looks to the left of the picture, -90 to the right, about 30 to 40 (same sign) for three-quarter.
   - `axis_x`: picture column of the body's middle; in the side view the column through the middle of the neck and ankle.
   - Whole figure: `ground_y`. Head only: `chin_y` and its own `scale` (compare the head height with the front view).
   - `crop`: left, top, width, height. Keep other figures and labels out.
   - `"profile": true` adds the close check of forehead, nose, lips, chin and jaw. Always make this view.
   - A drawing in its own file: `"image": "reference/other.png"` inside the view.
4. `run.py measure front`, `run.py measure side` and so on: a grid in model units over the drawing, and the outline at every height. A second number sets the grid step: `run.py measure face_profile 2`.
5. Move those numbers into `character.json` ([settings.md](settings.md)). Order that works: colours, parts, clothes outline, hair outline, side profile of the face, eyes, three-quarter roundness.

If two views of the sheet disagree (common in drawn sheets), follow front and side of the full figure, and tell the user which view cannot match and why.
