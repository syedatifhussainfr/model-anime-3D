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

## Reading a position off the drawing

`run.py grid head_side -60 60 -10 170` shows drawing and model side by side under the same grid, in units (heights above the chin for heads). Write down 6 to 12 points along the edge in the drawing, put them into the matching list, build, compare again. This traces an outline in one or two rounds; shifting values by feel takes ten.

Every `model` run is stored in `DIR/compare/rounds` with its settings and close-ups. `run.py rounds` prints the history.

## Angles no sheet shows

Turn the model in Blender or render it from these directions and look:

| Angle | Typical flaw |
|---|---|
| top of the head | stretched texture, visible parting seam |
| neck from behind and above | bare skin or a stray dark patch below the hairline |
| into the collar or hood, under the hem | holes, lining cutting into trousers |
| soles | open mesh |
| jaw from about eight directions, also from slightly below | line that breaks, doubles or shows steps |
| bent knees, turned head, `compare/physics.png` | hair in the face, cloth through cloth |

## When it cannot match

- Views of one sheet often contradict each other. Decide with front and side, name the view that stays `FAIL` and say why.
- A shape that the user drew or approved is fixed. Solve a problem nearby with the outline, shading or hair, not by bending that shape.
- No usable back view: design the back from the front and side hairline, darker underneath, tips over the collar.
