# Comparing with the drawing

`run.py model` (builds first) or `run.py compare [VIEW]`. Every picture in `DIR/compare` shows, left to right:

1. the drawing
2. the model from the same direction and in the same size
3. **both on top of each other at 50 % opacity**: ghost edges show where they differ
4. **outline map**: red = line of the drawing only, blue = line of the model only, **black = both in the same place**. The goal is black.
5. direction colours of the outline: the same colour side by side means the same slope

`preview.png` is the model alone: four sides, head from three sides, feet.

**Numbers** (in units; the figure is about 942 high): average outline gap up to 2.5, 90 % of the outline within 6, face profile within 2. The text under each view says where the model is wider or narrower and at which height; for the profile it names the zone (nose bridge, lips, chin, jaw).

**Numbers are not enough.** Look at every picture and answer in plain words:

- Side view, close: is the chin too sharp or too flat, the jaw puffed, is there a bump above the nose, do the lips stand out?
- Three-quarter: is the hair round, does the far eye sit correctly, is the cheek soft?
- Front: eye size and distance, fringe, length of the hair, shoulders.
- Body: are hips, thighs and calves believable, also where clothes hide them on the sheet? Legs apart, hands clear of the thighs?
- Edges: gaps in the hair, frayed hems, skin showing through cloth, garments floating?

Change one group of values at a time, build again, look again. Inner lines (hair strands, folds) are drawn freely by artists and count less than the outline.
