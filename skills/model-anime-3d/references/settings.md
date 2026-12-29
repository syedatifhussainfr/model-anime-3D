# Settings (`character.json`)

Write only what differs from `settings/base.json`. A misspelled key stops the build with a message. Keys that start with `_` are comments. A list replaces the whole default list: copy it from `base.json`, then change it. Working example: `settings/example_character.json`.

| Group | Contents |
|---|---|
| `name`, `height_m` | name of the files, real height |
| `parts` | on or off: `skirt`, `apron` (needs skirt), `belt`, `cap`, `emblem` (needs cap), `socks`, `cuffs` |
| `colors` | give the main colours `skin hair iris brow lash shirt skirt apron belt cap emblem socks shoes sole undersuit outline`; shadows, shine and seams (`hair_shadow`, `skin_blush` ...) follow by themselves unless you set them |
| `shells` | garments that follow the body: trousers, shorts, leggings, vest, gloves |
| `reference` | sheet, background, views, `tolerance` |

**Face** (heights above the chin): `head.profile` side outline `[height, forward]`; `head.rows` skull `[side height, front height, back height, half width, side, back, front, squareness]`; `head.jaw` jaw edge `[x, height, -]`; `face.eye_size` `[width, height]` factors; `face.eye_move` `[outwards, up]`; `face.brow_move`; `face.mouth_height`, `face.mouth_half_width`; the remaining `face.*` lists are the drawn lines of lids, lashes and brows, right half, `[x, height]`.

**Hair** (heights above the chin): `hair.rows` volume `[height, half width, front, middle, back]`; `front_locks`, `side_locks`, `loose_locks` are bands with a left edge `L` and right edge `R` of `[x, forward, height]`, `mirror` copies to the other side, `tile` 0 to 7 picks the painted strand (6 bright streak); `back_locks`, `back_centre*`; `diagonal_fullness` `[front, back]` 0 to 0.3 makes the hair rounder between front and side view, only visible in three-quarter. Raise the back value first; a high front value uncovers the ears.

**Body**: `body.torso_rows` `[side height, front height, back height, half width, front, middle, back]`; `body.leg_rows` `[height, x (negative), forward, half width, half depth]` from hip to ankle: keep `-x - half width` at 1 or more so that the legs stay apart; `shoulder elbow wrist knee ankle` `[x, forward, height]`; move the wrist outwards if the hands come close to the thighs. Drawings with a skirt do not show hips and thighs: the default has natural hips and thighs that taper to the knee. Under a skirt the hips are kept inside it automatically.

**Clothes**: `shirt.torso_offset`, `shirt.sleeve_rows` `[position 0 shoulder 1 elbow 2 wrist, half width, half depth]`, `shirt.button_heights` (`[]` for none), collar lists; `skirt.waist_height hem_height half_width front back pleats` (outline as `[height, value]`); `apron.*`; `shoes.sole_top`, `shoes.sole_half_widths`; `cap.bottom`, `cap.top`.

**Shells**

```json
"shells": [{"name": "Trousers", "legs": [70, 560], "torso": [440, 612], "offset": [[62, 9], [225, 7], [290, 12], [440, 5], [612, 3]], "color": "#34405E"},
           {"name": "Gloves", "arms": [1.9, 3], "offset": 1.5, "color": "#FFFFFF"}]
```

`legs` and `torso` are heights from, to; `arms` runs 0 shoulder, 1 elbow, 2 wrist. `offset` is the distance from the body, one number or `[height, distance]` pairs: more at the knee gives straight trousers. Trousers end behind the belt: `skirt` off, `belt` on, `socks` off if they would show through.
