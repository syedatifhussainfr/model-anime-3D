# Settings (`character.json`)

Write only what differs from `settings/base.json`. A misspelled key stops the build with a message. Keys that start with `_` are comments. A list replaces the whole default list: copy it from `base.json`, then change it. Working example: `settings/example_character.json`.

| Group | Contents |
|---|---|
| `name`, `height_m` | name of the files, real height |
| `parts` | on or off: `skirt`, `apron` (needs skirt), `belt`, `cap`, `emblem` (needs cap), `socks`, `cuffs`, `hoodie` (replaces the shirt), `trousers` (replaces skirt and belt), `sneakers` |
| `colors` | give the main colours `skin hair iris brow lash shirt skirt apron belt cap emblem socks shoes sole undersuit outline`; shadows, shine and seams (`hair_shadow`, `skin_blush` ...) follow by themselves unless you set them |
| `design` | `mode` `inspired` or `own`, `inspired_by` note, `seed` and `fringe` written by `run.py design` ([design.md](design.md)) |
| `expressions` | the character's own faces: `{"E02": {"Smile": 0.6, "Corner_Up_L": 0.5}}`; a clip that is not named keeps the standard face |
| `shells` | garments that follow the body: trousers, shorts, leggings, vest, gloves |
| `reference` | sheet, background, views, `tolerance` |

**Face** (heights above the chin): `head.profile` side outline `[height, forward]`; `head.rows` skull `[side height, front height, back height, half width, side, back, front, squareness]`; `head.jaw` jaw edge `[x, height, -]`; `face.eye_size` `[width, height]` factors; `face.eye_move` `[outwards, up]`; `face.brow_move`; `face.mouth_height`, `face.mouth_half_width`; the remaining `face.*` lists are the drawn lines of lids, lashes and brows, right half, `[x, height]`.

**Hair** (heights above the chin): `hair.rows` volume `[height, half width, front, middle, back]`; `front_locks`, `side_locks`, `loose_locks` are bands with a left edge `L` and right edge `R` of `[x, forward, height]`, `mirror` copies to the other side, `tile` 0 to 7 picks the painted strand (6 bright streak); `back_locks`, `back_centre*`; `diagonal_fullness` `[front, back]` 0 to 0.3 makes the hair rounder between front and side view, only visible in three-quarter. Raise the back value first; a high front value uncovers the ears.

**Head and jaw line**: `head.scale` makes the head smaller or larger against the body, `height_m` stays the real height; `head.tuck_under` keeps the skin under the jaw behind the jaw edge, so that one clean outline runs round the face; `head.chin_line` width of the outline along the jaw (1 = like the rest); `head.chin_radius`, `chin_blend` round the chin tip; `head.ear_*` place and shape of the ear. `face.jaw_line` paints a line on the skin: leave it empty when `tuck_under` is on, otherwise the line is doubled. `face.shadows`, `neck_shadow` drawn shadow shapes.

**Hair from the drawing** (`hair.from_drawing`): one closed volume takes its outline and its painted strands from the front and side drawings instead of separate locks. `hair.fringe`, `tiers`, `curls`, `traced` add locks on top; `crown` paints strands on the top of the head, `under_layer` darkens the lower back. Best choice for short, dense, spiky hair.

**Body**: `body.torso_rows` `[side height, front height, back height, half width, front, middle, back]`; `body.leg_rows` `[height, x (negative), forward, half width, half depth]` from hip to ankle: keep `-x - half width` at 1 or more so that the legs stay apart; `shoulder elbow wrist knee ankle` `[x, forward, height]`; move the wrist outwards if the hands come close to the thighs. Drawings with a skirt do not show hips and thighs: the default has natural hips and thighs that taper to the knee. Under a skirt the hips are kept inside it automatically.

**Hands**: `body.fingers` `[name, [down the hand, towards the thumb, up], length, thickness, bend, spread]`, `body.thumb` four points, `hand_scale`, `hand_out` (palm further out of the sleeve), `finger_taper` 0.16 round to about 0.35 pointed, `finger_curl`, `hand_line` width of the outline on the hand: about 0.5 on small hands.

**Clothes**: `shirt.torso_offset`, `shirt.sleeve_rows` `[position 0 shoulder 1 elbow 2 wrist, half width, half depth]`, `shirt.button_heights` (`[]` for none), collar lists; `skirt.waist_height hem_height half_width front back pleats` (outline as `[height, value]`); `apron.*`; `shoes.sole_top`, `shoes.sole_half_widths`; `cap.bottom`, `cap.top`.

**Hoodie**: `hoodie.torso_rows`, `sleeve_rows`, `hood_ribs`, `pocket`, `seams`, `folds`, `strings`. **Trousers**: `trousers.waist_rows`, `leg_rows`, `squareness`, `folds`, `fold_shapes`, `lines` (stitching). Rows are written like the body rows. These lists have no defaults: fill them from the drawing when the part is on.

**Physics**: `physics.soft.hair` and `physics.soft.clothes` 0 firm to 1 loose; `physics.clothes` off for a stiff figure; `physics.clips` movements stored in the `.blend` (`[]` for none); `physics.texture_maps` writes colour, shade, normal, roughness and metallic pictures per material.

**Unity**: `unity.faces` most triangles per mesh before the outline is added, `unity.most_triangles` limit of the check.

**Shells**

```json
"shells": [{"name": "Trousers", "legs": [70, 560], "torso": [440, 612], "offset": [[62, 9], [225, 7], [290, 12], [440, 5], [612, 3]], "color": "#34405E"},
           {"name": "Gloves", "arms": [1.9, 3], "offset": 1.5, "color": "#FFFFFF"}]
```

`legs` and `torso` are heights from, to; `arms` runs 0 shoulder, 1 elbow, 2 wrist. `offset` is the distance from the body, one number or `[height, distance]` pairs: more at the knee gives straight trousers. Trousers end behind the belt: `skirt` off, `belt` on, `socks` off if they would show through.
