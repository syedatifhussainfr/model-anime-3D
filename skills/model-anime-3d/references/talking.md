# Talking scenes

`DIR/talks/T01.json`, then `run.py talk T01` (needs `run.py library` first). Result in `DIR/library/talks`: `T01.blend` with one editable action, `T01.mp4`.

```json
{"name": "Greeting", "lines": [
  {"text": "Hello! I'm so *happy* you came today."},
  {"text": "Shall we start with the garden?", "pause": 1.4},
  {"text": "No, don't worry. I will *stay* right here.", "gesture": "E09", "face": "E09"}]}
```

| Key | Meaning |
|---|---|
| `text` | `*word*` marks the word that carries the sentence; without stars the long words do. Commas and full stops make pauses. Latin and Devanagari letters |
| `at` / `pause` | start in seconds / silence after the line (default 0.7) |
| `seconds`, `speed` | length of the line / faster or slower than normal |
| `audio` | voice recording (`.wav`, path inside the project): sets the length of the line and goes into the film |
| `gesture` | library clip for the hands; `""` for none; without it the skill chooses from the words |
| `face` | E01 to E12; without it chosen from the words |
| scene: `move` | a looping clip that goes on underneath, for example a walk: `"move": "W01"`. Only arms, hands, head and face talk then |
| scene: `seed`, `start`, `end`, `seconds` | another variation, silence before and after, minimum length |

**What happens by itself.** The hand reaches its strongest point on the stressed word and gives small beats on the next ones. Stressed words get a nod and sometimes the brows. "No" shakes, "yes" nods, a question tilts the head. Breath goes in before a line and out while speaking. Between the lines weight goes from leg to leg, the eyes wander off and come back, the head follows a moment later. Blinks come at the end of sentences and at least every five seconds.

**Checked on every frame**: hands, sleeves, hair, skirt and legs against everything; joints that jump; feet that slide; a mouth that moves in silence or stays shut while speaking; blinks; freezing. A gesture that touches something is left out and named in the result, other contacts make the whole movement smaller. What still fails is a `FAIL`.

**Watch the film.** Does the face fit the sentence? Is the same gesture used twice in a row? Does the stress sit on the right word? Then set stars, `gesture` and `face` by hand.

**Walk**: copy `settings/examples/walk.json` to `DIR/animations/W01.json` and run `run.py library W01`. It walks on the spot; its note says how far to move the character per frame.

Limits: mouth shapes are timed from the letters, not from the sound, so with a recording they fit the line but not every syllable. One character per scene, 24 frames per second. GLB and FBX export is made for the 23-frame clips, a scene stays in `.blend` and MP4.
