# Animation

## Library
`run.py library` puts 24 ready clips on the character and checks every frame.

- E01 to E12, body and face: neutral, gentle smile, open smile, laugh, questioning, thinking, surprise, wink, reassuring, concerned, sad, focused
- S01 to S12, speech and eyes: rest, AH, EE, OH, OO, M/B/P, F/V, L, S/Z, SH/CH, half blink, full blink

Output in `DIR/library`: `Animation_Master.blend` (all actions, also as separate body, hand, face, eye and speech layers), `clips/*.blend`, `glb`, `fbx`, `png` (transparent), `mp4`, `sheets`. `run.py render E08 C01` and `run.py export E08` make only those.

**Combining**, in Blender: 3D view, N panel, tab "Character". Or in a terminal:
`blender -b DIR/library/Animation_Master.blend --python scripts/blender/anim_library.py -- --body E09 --face E02 --eyes Natural_Blink --say "hello there" --frames 72 --hold --out talk.blend`

**Hair and skirt** are simulated for every clip (`softbody.py`): springs with weight, held off from head, neck, shoulders, chest and legs. A loop is simulated until it repeats by itself. `physics.soft` makes them looser. Every bone key can still be edited.

**Expressions** come from `expressions` in `character.json` if the character has its own ([design.md](design.md)).

**Talking for longer than one gesture**: [talking.md](talking.md). A ready walk: `settings/examples/walk.json`.

## Own animations (`DIR/animations/<ID>.json`)
Twelve key poses become frames 1, 3, 5 ... 23 at 24 fps; the frames between are calculated without overshooting. Pose 12 must equal pose 1 so that it loops (`"loop": false` for a movement that does not return).

```json
{"id": "C01", "name": "Wave", "note": "friendly wave with the right hand",
 "face": {"Open_Smile": 0.8, "Brow_Raise_L": 0.3},
 "acting": {"right": {"depth": [14, 18, 4], "palm": [0, -1, 0]}, "left": {"hang": true}, "chest": [-1, 0, -2]},
 "poses": [{"weight": 0, "headRoll": 0, "right": [12, 14, 14, "rest"], "left": [12, 14, 14, "rest"], "face": 0}, "... 12 in all"]}
```

| Per pose | Meaning |
|---|---|
| `weight` | 0 rest to 1 full gesture |
| `right`, `left` | `[upper arm, forearm, hand, hand shape]`: angles in the picture, 0 hangs down, 90 straight out to the side, 180 up, negative crosses the body. "right" is the character's right arm, on the left of the picture. Optional fifth entry: three angles towards the viewer |
| hand shape | `rest palm spread index pinch think fist cup` |
| `face` | 0 to 1, strength of the controls in `face` |
| `headRoll`, `head`, `torso`, `hips` | tilt; `[down, turn]`; `[forward, side, turn]`; `[left, forward, up]` in units |
| `feet` | `{"L": [forward, up, outward, toes down], "R": [...]}` for steps; feet without this stay planted |

`acting`: `depth` how far upper arm, forearm and hand point towards the viewer; `palm` direction of the palm; `hang` for an arm that just hangs; `touch` and `to` `[x, forward, height]` when the hand should reach a point; `first` for the arm nearest the body; `chest`, `head`, `hips` movement at full weight.

`run.py lines ID` draws the arms of the numbers over the 12 reference frames; `run.py animation ID` builds, checks, compares and films it.
