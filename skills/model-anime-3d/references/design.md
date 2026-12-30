# An own design

A sheet, a favourite style or another character of the user can be the **inspiration**. The new character shares the mood, never the head: hairstyle, face and expressions are its own.

| `design.mode` | Meaning |
|---|---|
| `inspired` (new characters) | `unique` must pass. The comparison with the drawing covers the body below the shoulders; head and hair are meant to differ |
| `own` | the user said the drawing is their own character: match it exactly, head included |

`run.py design [SEED] [hair face expressions]` writes into `character.json`:

- **Hair**: one of six fringes (side swept, curtain, choppy, blunt, asymmetric, wispy), short, bob or long, two or three layers, tips that hang or flick out, locks in front of the ears, often of different length left and right. A fringe that a neighbouring character already has is not used again as long as another one is free.
- **Face**: size and place of the eyes, height of the brows, width and height of the mouth.
- **Expressions** (`expressions.E01` to `E12`): two tempers out of eight (sunny, reserved, wry, dreamy, fiery, earnest, playful, shy) change every feeling and add a habit, one side of the face is stronger, and the smile has one of five mouths (wide, small, toothy, lopsided, soft). The main sign of a feeling always stays readable. They replace the face of the library clips and are used in talking scenes.

The same seed gives the same design. The settings before are kept in `character.before_design_N.json`. Name parts to keep the others: `run.py design 7 expressions`.

`run.py unique [FOLDER ...]` measures the distance to the standard character, to all character folders beside this one and to the folders named. Keep the characters of one user side by side in one folder, otherwise name them. `FAIL`: design that part again, or change it by hand. Never lower the limit.

**Then look.** `run.py model`, open `compare/preview.png` and `compare/head_turn.png`: no skull at the temples, no lock across an eye, silhouette clearly different from the neighbours. Colours are not chosen by `design`: agree on hair and eye colour with the user. After `library`, look at E02, E04, E07 and E11 in close-up.

Not possible: `design` with a cap (built on the standard hair) or together with `hair.from_drawing` (copies the sheet).
