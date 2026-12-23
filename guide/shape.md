# Writing shape.py

One file builds all four levels. You describe the real object once, in millimetres. The kit samples every surface finely and each level keeps only the points it needs, so all levels share one texture and keep the same outline.

`python remaster.py shape NAME [VIEW ...]` builds it in seconds and writes grey pictures to `proof/shape.png`.

## Layout

- Origin on the floor under the middle, x right, y away from the viewer, z up. Millimetres.
- Define `model()`, which calls one function per group of parts.
- `lod` is the current level, 0 to 3. Use it to simplify parts, not to drop them.
- Each closed piece goes in `with part('name', upto):`. `upto` is the last level that keeps it (default 3). Whatever you give, every piece stays until level 2. Number repeated parts: `foot0`, `foot1`.
- The second argument of a builder is the finish. It must have a function of the same name in `paint.py`.

## Placing things

`W` is the world. `W.at(x, y, z, turn)` is the same frame moved and turned about z. `Fr(origin, x, y)` is a frame facing any way; its third direction is the cross product of the two. Calling a frame turns local points into world points: `fr(a, b, c)`.

## Builders

| call | makes |
|---|---|
| `plate(name, finish, loop, thick, frame, b=.6, holes=())` | flat stock with softened edges `b` and holes cut right through |
| `turn(name, finish, [(radius, height), ...], frame, n)` | anything turned: knobs, bottles, feet, wheels, lamps |
| `along(name, finish, section, path, right)` | a closed section carried along a path: tubes, rails, trim, hoses, wires |
| `sheet(name, finish, P)` | any surface given as a grid of points (rows, columns, 3) |
| `poly(name, finish, points, flat_places, holes)` | a flat face with holes |
| `tray(name, loop, frame, z0, z1)` | a pressed tray with rim, wall and floor |
| `cushion(name, loop, frame, z0, rise, roll, shape)` | padding: rolls up from the edge, then `shape(x, y, gap)` adds crown, hollows and creases |
| `screw(name, frame, r, h)` | pan head, its cross recess painted with depth |
| `bolt(name, frame, across_flats, h)`, `rivet(name, frame, r, h)` | hex bolt with washer, rivet |

Loops: `rr(w, h, r)` and `ring(w, h, r)` are rounded rectangles, `circle(r, x, y, n)`, `rounded(points, radii)` rounds any polygon, `inset(loop, d)` moves one inward.

Ready parts, after `exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))`: `slab` (folded sheet front), `pressed`, `label` (card holder), `pull`, `latch`, `lock`, `glide`.

Read `kit/kit.py` for all arguments. It is short.

## model.json

| key | meaning |
|---|---|
| `name`, `class` | name of the files, and the triangle class |
| `sheets` | texture sheets and their size: `{"Body": 4096}`. The first is the default. Pass `mat='Other'` to a builder for another |
| `finish` | per sheet `textured`, `smooth` or `metal`, which sets how much relief the check expects |
| `tolerance` | how far, in mm, each level may leave the true surface |
| `density` | texture sharpness per finish: 1 is normal, less for what nobody looks at |
| `share` | name beginnings of parts that wear one texture: four casters need one |
| `repeats` | parts left out of the bake because an identical one stands in |
| `shade_reach` | how far, in metres, soft shade reaches into corners |
| `views` | cameras: `[direction it looks from, point it looks at, width in metres, pixels wide, pixels high]` |

## Habits that save time

- Build from the photo's real construction: a folded cabinet is a folded sheet with returns, not a box.
- Let parts touch or overlap by about half a millimetre. Two faces must never share a plane, they flicker.
- Give every visible edge a radius. Light catches it, and it is what makes metal look like metal.
- Put weave, grain, tread and stitching in the relief of `paint.py`, not in triangles.
- Look at every level. Levels 1 and 2 show every piece, level 3 every shape you can still make out.
- A far level borrows the paint of the near one, so a face keeps its name and its corners on every level. Round a loop with fewer points instead of swapping it for a plain box. `shape` prints two warnings: `BORROWED PLACE` lists far faces that the near level does not have, `OTHER CUTS` lists strips cut in other places. Both can end up wearing the wrong side's paint, so look at those parts.
