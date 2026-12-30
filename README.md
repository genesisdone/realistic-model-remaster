# Realistic model remaster

Tools and a written guide that let an AI coding model rebuild an old game prop as the real object it stands for: real parts, scanned materials, believable wear, four detail levels, checked and ready for a game.

![Five props from an old game above, the remasters below](docs/img/before-after.jpg)

*Above: original props. Below: made with these tools. [Compare them yourself](https://genesisdone.github.io/realistic-model-remaster/) with a slider, front and back.*

## The idea

**The original says what a prop is, not how well it was made.** It decides the size, the place, the working parts and the color family. The real object, seen in photographs, decides how everything is shaped, joined, finished and worn. An old six-sided knob becomes round, a bare box gets its folded sheet, seams, hinges and feet.

The AI writes two short Python files per prop: one for the shape, in real millimetres, and one for the finishes. The tools lay out the texture, bake, paint, export four levels, check them and take pictures.

## What you need

- [Blender 5.2](https://www.blender.org/download/)
- [Python 3.12](https://www.python.org/downloads/) or newer
- An AI coding agent that can run commands and look at pictures, such as Claude Code or Codex
- 16 GB of memory. A graphics card is best; without one Blender uses the processor, which takes much longer
- About 2 GB of free space to start. Every extra scanned material is about 35 MB

Made and tested on Windows with an NVIDIA RTX 5070. Mac, Linux, AMD and Intel cards are supported in the code but have not been tried. Reports are welcome.

## Install

```
git clone https://github.com/genesisdone/realistic-model-remaster
cd realistic-model-remaster
python -m pip install -r requirements.txt
python remaster.py setup
```

`setup` finds Blender, downloads 13 scanned materials (about 450 MB) from ambientCG and tests every checker. If it cannot find Blender: `python remaster.py setup --blender "path/to/blender"`. To keep the materials on another drive: `--textures FOLDER`.

## Use it with an AI agent

Open the folder in your agent and say something like:

```
Read SKILL.md and follow it. Remaster this prop: PATH/TO/old_model.glb
It is a hospital wheelchair from a 2008 game and should look used, not new.
Find photos of the real one first, show me the plan, then build it.
Do one prop at a time and show me old and new side by side before you call it done.
```

Claude Code reads `CLAUDE.md` and agents that support `AGENTS.md` read that one, and both lead to [SKILL.md](SKILL.md). To use it as a skill from any folder, clone it into your agent's skills folder.

**You get better results when you** say what the prop is and how old it should look, give photos of the exact real one if you have them, and point at what looks wrong in the pictures. The agent fixes that everywhere it occurs.

## Or by hand

| command | does |
|---|---|
| `python remaster.py new chair --original old.glb` | starts `props/chair`, measures and photographs the old model |
| `python remaster.py find rubber black` | searches reference photos and 2,949 scanned materials |
| `python remaster.py have hex bolt M8` | searches what is made already: real fasteners, parts, finishes and scans, with the model and line they are in |
| `python remaster.py plan chair` | says what the plan still lacks |
| `python remaster.py shape chair` | builds the grey shape and pictures in seconds |
| `python remaster.py build chair --draft` | the whole model at half texture size |
| `python remaster.py build chair` | the finished model, checks and pictures |
| `python remaster.py compare chair` | old beside new, same camera and light |
| `python remaster.py light chair` | the quick look, about a minute: text, labels, places, textures and maps |
| `python remaster.py full chair` | the strict look: every part and every visible piece beside the real one, with a page to read |
| `python remaster.py finish chair` | every check once more, then the build's leftovers are deleted |

`python remaster.py` lists the rest. The finished files are in `props/chair/game/`: `Chair_LOD0.glb` to `Chair_LOD3.glb`, with color, normal, roughness, metal and shade textures inside. The original may be glb, gltf, obj, fbx, stl, ply or blend.

## Examples

| prop | original | LOD0 | LOD1 | LOD2 | LOD3 | shows |
|---|---|---|---|---|---|---|
| [Office chair](examples/chair) | 436 | 31,273 | 9,395 | 2,438 | 743 | cushions, cast base, casters |
| [Gurney](examples/gurney) | 1,550 | 34,229 | 14,349 | 5,882 | 1,994 | a folding frame with many parts |
| [Fire extinguisher](examples/extinguisher) | 378 | 6,464 | 2,676 | 1,396 | 484 | the shortest one, with a full plan |
| [Wheelchair](examples/wheelchair) | 2,242 | 43,208 | 14,600 | 4,810 | 2,008 | tubes, spoked wheels, cloth |
| [Centrifuge](examples/centrifuge) | 85 | 7,616 | 3,492 | 1,186 | 299 | a small device with a dial, lamp and labels |

These were finished before the gate (`checks/gate.py`) and have no photo per part, so `build` stops at them now; look at one with `python remaster.py light examples/extinguisher`. How long a build takes: On an RTX 5070 the extinguisher takes about 5 minutes, the centrifuge 7.5, the gurney 8, the wheelchair 9 and the office chair 11. With `--draft` it goes faster. The starter prop that `new` creates took 2.5 minutes on the processor alone, as a draft.

The gurney, the extinguisher and the centrifuge follow today's rules: every piece at every level, inside the triangle ceilings, and passed the checks of their day. [Switch through their four levels here](https://genesisdone.github.io/realistic-model-remaster/#lods).

The other two are older and still to be rebuilt. `build` ends with FAIL lines for them, and `shape` with `WRONG` lines:

| example | what the checks still find |
|---|---|
| Office chair | about four times the triangle ceiling up close; eleven curves up to 1.0 mm off round; far levels leave parts out |
| Wheelchair | over three times the ceiling up close; eleven curves up to 0.9 mm off round; far levels leave parts out |

A new prop should end with every check passing.

`examples/extinguisher/plan.json` is a complete plan. The reference photos belong to others, so it only links to them.

## What is inside

| | |
|---|---|
| [SKILL.md](SKILL.md) | the work order and the rules for the AI |
| [guide/](guide) | how to write a [plan](guide/plan.md), a [shape](guide/shape.md) and a [finish](guide/paint.md), and what the [checks](guide/checks.md) mean |
| `kit/` | shape builders, bake, painter, export, studio pictures |
| `checks/` | plan, surface, fit, triangle, curve, cable, print, socket, far level and part-by-part checks, and the cleanup |
| `library/` | search and download for scanned materials, your own reference photos |
| `rules.json` | the year your game is set, and names that may not appear on a model |

## Used for

[SR2 remodelling](https://genesisdone.github.io/sr2-remodelling/) remakes every model of Saints Row 2 with this. You can claim one and join.

## Changes

**25 December 2026.** Two checks to choose from. `light` looks at the files in about a minute: can every label be read, does it say the right thing, does it sit where it should, are the maps in the right slots and the right way round. `full` goes part by part beside the real item and also asks whether every visible piece was compared, what each part is for and what holds it. In the parts list each part now says so itself, as `does` and `held_by`. The far level check no longer misses a label whose recess was filled in.

**23 December 2026, night.** `far` now fails a model whose labels bend, slide or disappear at a distance, and the kit keeps flat pieces from sliding when their outline gets fewer corners. In `fit.json`, a label wrapped round a curved part can name its true size as `whole`. `pieces` fails parts that get too thin to see far away, and the curve check no longer flags real nuts and folds.

**23 December 2026, evening.** Seams between texture pieces of one material are blended by the painter, and the new check `joins` fails a model where the pattern still breaks off. Far levels are also compared by tint. `finish` hands a model in with its build scripts, if `rules.json` names a `hand_in` script.

**23 December 2026.** Far levels keep the outline, corners and paint of the near one: the kit no longer blunts turned ends or moves paint when a level uses fewer rows, thins turned parts and bolts better, and warns with `WRONG SIZE` and `WRONG PAINT`. New: Allen screws, a `plain` finish for lit and clear surfaces, and [rules for far levels, curves, print and light](guide/shape.md#far-levels). The build now stops when the kit or a shape changed after baking, because every mark would land in the wrong place. The gurney, extinguisher and centrifuge examples are rebuilt.

**22 December 2026.** Every piece at every level, lower triangle ceilings, checks for cables, print, far levels and unpainted spots, and the `finish` command.

## Limits

- Hard props: cabinets, tools, furniture, devices, vehicles' parts. Not made for characters, plants or terrain.
- It writes code from real sizes, so it is slower than tools that guess a mesh from one picture. Every part stays editable.
- The checks find what can be measured. Whether it looks good still needs eyes.
- Reference photos and original game files usually belong to someone else. Use them to look at, and do not publish them.

## Credits

Original props shown for comparison: Saints Row 2 by Volition. ULTOR and Blue2 are made-up brands from that game. No game files are included, and this project is not connected to the game's owners. Scanned materials: [ambientCG](https://ambientcg.com) and [Poly Haven](https://polyhaven.com), CC0. Code: [MIT](LICENSE).
