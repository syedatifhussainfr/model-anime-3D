# Limits, to tell the user early

- Built for a **standing, human anime figure** with two arms and two legs. No animals, wings, tails or armour with hard plates. Body proportions can be changed in the settings, not replaced by a different anatomy.
- Hair is a short to medium cut from locks. Long hair below the shoulders, twin tails, buns and braids need new parts in the build scripts.
- Clothes: shirt with collar, skirt, apron, belt, cap, socks, loafers, and body-hugging shells (trousers, vest, gloves). Also hoodie, wide trousers and sneakers. Coats, dresses with trains and boots need new parts.
- What the sheet does not show (inside of a skirt, back of the hair without a back view) is guessed. Say so.
- Views on a drawn sheet often contradict each other. Then one view keeps a `FAIL`; explain it, do not bend the model into a shape that is wrong elsewhere.
- Animations are made from 12 key poses, 24 frames per second, 23 frames per loop. No running, jumping, sitting on objects or two characters touching. Talking scenes can be of any length: [talking.md](talking.md).
- The Mac setup script needs Homebrew.
- A skirt follows the legs through its own bones. The animation library simulates them; in `poses.png` or with foreign animations a strongly lifted thigh passes through the skirt.
- Sleeves and trouser legs keep their shape when joints bend. A strong twist of one bone alone (90 degrees and more) still pinches the cloth.
