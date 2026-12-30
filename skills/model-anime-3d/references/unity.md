# Unity

`run.py unity` needs a finished `run.py build`. It writes `DIR/out/unity/NAME.fbx` and `DIR/out/unity/Textures`, opens the file again and checks size, bones, weights, textures and face shapes. Look at `DIR/compare/unity.png`: rest pose, head, back, open mouth with one eye shut, and a bent pose.

In Unity:

1. Copy the whole `unity` folder into `Assets`.
2. Select the FBX, **Rig**: Animation Type **Humanoid**, Avatar Definition **Create From This Model**, Apply. The bones carry Unity's names (`Hips`, `LeftUpperArm` ...) and stand in T-pose.
3. **Materials**: Extract Materials, then choose a toon or unlit shader. Materials whose name starts with `Outline` are the ink line: Unlit, black, Render Face **Front** (never Both, otherwise the figure turns black).
4. Pictures ending in `_normal`: Texture Type Normal map.

What is inside: skeleton, skin weights (at most 4 bones per point), face shapes as blend shapes, extra bones for hair, fringe, strings, cuffs and hem. Blender's cloth and hair simulation cannot travel in an FBX: move these extra bones in Unity with a spring-bone component.

The check opens the file in Blender, not in Unity. Tell the user so.
