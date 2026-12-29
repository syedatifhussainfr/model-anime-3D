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
