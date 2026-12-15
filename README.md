# ASCII Ruins — Torch Walk

A real-time night scene rendered through an ASCII post-process: a wanderer carries a torch along a ruined path through wind-blown grass, past broken pillars, into a crystal-lit dungeon.

Built with [Three.js](https://threejs.org) in a single HTML file, with no build step.

## Run

Serve the folder over HTTP (models load via fetch):

```sh
python -m http.server 8765
# open http://localhost:8765/index.html
```

URL options:

| param | effect |
|---|---|
| `?zoom=0.3` | camera distance, smaller = closer (default `0.6`) |
| `?cell=5` | glyph cell size in CSS px (default `6`) |
| `?clean` | hide the on-screen hint |

Controls: WASD / arrow keys to walk; autopilot resumes after 2.5 s idle. Click once to enable wind and torch sound.

## How it works

- The scene renders into a half-float target, then a full-screen shader replaces each cell with a glyph whose density matches the cell's brightness, tinted by its colour.
- Grass, characters and fire write alpha 0, so the pass leaves them as painted strokes over the ASCII world, with a faint glyph grain.
- One wind field (direction + gusting strength) drives grass waves, tree sway, blown leaves, drifting mist, fireflies, flame and smoke.
- The torch fire is a CPU particle system (flames, embers, smoke) with a flickering, shadow-casting point light.

## Files

- `index.html`: current version
- `index-v1.html`: earlier lantern version
- `index-knight.html`: same scene with a low-poly CC0 knight
- `models/`: character and companion models; see `models/CREDITS.md`

## Credits

- Fox model: Khronos glTF Sample Assets, CC0 / CC-BY 4.0 (see `models/Fox-LICENSE.md`).
- Soldier model: loaded at runtime from the three.js examples (`examples/models/gltf/Soldier.glb`); not included in this repo.
- Knight model: "LowPoly Animated Knight" by Quaternius, CC0.
