# Lessons, and what now guards them

| It went wrong | Rule | Guard |
|---|---|---|
| Face called finished too early | compare front, side, three-quarter before showing | `compare` names missing views |
| Chin too sharp, jaw puffed, bump above the nose | check the profile close up | view with `"profile": true`, limit 2 units |
| Legs merged, lower legs turned back to front | test with bent knees, not only standing | `model`: gap, crossing faces, knee direction; `library`: every frame |
| Heels lifted when the knees bent | feet follow the ground control only | drift and tilt of planted feet |
| Arms passed through each other | place the arm nearest the body first | clipping check on every frame |
| Hands touched thighs or clothes on the way | plan with the real bent fingers and sleeve width | clipping check against every garment; `library` gives the arm more room and builds again |
| False clipping alarms from thin cloth | count only surfaces that really cross | built into the check |
| Knee came through the skirt, shoe sank into the floor | skirt follows the thigh, tilted foot is lifted | both checked on every frame |
| Hips and thighs unnaturally thin | a skirt hides them on the sheet: judge the body without it | look at `preview.png` |
| Mouth opened twice (smile and speech) | expression fades its jaw while speech is active | face controls of the rig |
| Dark specks along the jaw | move the jaw edge as one smooth area | built into the face rig |
| Slower animation had no effect | the strip needs its scale | combine 12, 23 and 46 frames when changing this code |
| Export check missed meshes | importers rename them | names are normalised first |
| Text covered the shoes | look at one frame of every kind of output | step 9 |
| Loop jumped | pose 12 equals pose 1, within 1.5 mm | clip check and file check |
| Figure cut off at the picture edge | keep a margin | PNG check: transparency and edge |
| Hair flat or too round in three-quarter | only that view shows it | `hair.diagonal_fullness` |
| Labels on the sheet counted as character | compare only the figure | built into figure detection |
| Same picture round after round | every round must change the model, positions are read off, not guessed | `grid`, `rounds` |
| Jaw bent to make the chin rounder | an approved shape is fixed | step 7 |
| Painted jaw line doubled the outline or broke | one outline only: skin under the jaw tucked behind the edge | `head.tuck_under`; jaw from eight directions |
| Steps in the outline | a row of the mesh must lie exactly on the edge that carries the line; let its width fade over a long distance | built into the head |
| Overlapping hair shells flickered and gaped | one closed volume with painted strands | `hair.from_drawing` |
| Dark patch on the back of the neck | the hair behind the ear had no lower end and ran down into the collar | it stops at the lowest height in `behind_ear`; look into the collar from behind |
| Head made smaller, figure became too short | real height is measured after building | `real height` in the model check |
| Simulation showed old movement | clear stored caches before simulating | built into the physics check |
| Soft hair trembled and sank | no collision for soft hair, stiffer roots | `comes to rest`, `keeps the modelled shape` |
| Hoodie lining cut into the waistband | lining narrower than the garment, wider than what is under it | crossing faces in the physics check |
| Old pictures judged after a failed build | stop at the first failure, look at the file time | `run.py` stops with a message |
| Skin came through the trousers when the leg was lifted | body and cloth move by the same formula, always covered skin is switched off | `compare/poses.png` |
| Hip got thin, knee and elbow turned into balloons | sharp break on the outer side of the joint, soft fold on the inner side | `compare/poses.png` |
| Hands like boards | tapered fingers, visible palm, thumb that grows out of the palm, thinner line | `compare/poses.png` |
| Open mouth torn after thinning the mesh | closed lips share their points: tell them apart slightly opened | open mouth in `compare/unity.png` |
| Jaw outline stayed when the mouth opened | the outline follows the face shapes | open mouth in `compare/unity.png` |
| New character looked like the last one | an inspiration is never a copy: hair, face and expressions of its own | `design`, `unique` |
| Hairstyle passed the numbers but the skull showed at the temple | numbers do not see holes: look from the side | step 6 of the skill, `compare/head_turn.png` |
| Hair and skirt followed by a fixed delay and could enter the body | simulate them with collision | hair and skirt against the body, every frame |
| Hand snapped for one frame between two key poses | a key far beside its neighbours is moved towards them | `jumps` in the movement check |
| Bare leg below a lifted hem counted as clipping | judge against the hem at that place, prove a new check on a forced collision and on a picture | built into `soft_clip.py` |
| Thicker leg colliders crumpled the skirt | colliders only grow with the legs | hair and skirt outside the body, every stored movement |
| Talking character stood like a statue between gestures | breath, weight, gaze and blinks never stop | freezing and blinks in `talk` |
