# Writing shape.py

One file builds all four levels. You describe the real object once, in millimetres. The kit samples every surface finely and each level keeps only the points it needs, so all levels share one texture and keep the same outline.

`python remaster.py shape NAME [VIEW ...]` builds it in seconds and writes grey pictures to `proof/shape.png`.

## Layout

- Origin on the floor under the middle, x right, y away from the viewer, z up. Millimetres. The real front, where the controls are, faces the viewer (-y).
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
| `screw(name, frame, r, h)` | pan head, its cross recess painted with depth. `drive='hex'` paints the socket of an Allen screw |
| `bolt(name, frame, across_flats, h)`, `rivet(name, frame, r, h)` | hex bolt with washer, rivet |

Loops: `rr(w, h, r)` and `ring(w, h, r)` are rounded rectangles, `circle(r, x, y, n)`, `rounded(points, radii)` rounds any polygon, `inset(loop, d)` moves one inward.

Ready parts, after `exec(compile((K/'steel_file.py').read_text(encoding='utf8'),'steel_file.py','exec'))`: `slab` (folded sheet front), `pressed`, `label` (card holder), `pull`, `latch`, `lock`, `glide`.

**Cast, forged and moulded bodies** (housings, blocks, pumps, grips, brackets with ribs): never a pile of boxes and slabs. Make them with `kit/cast.py`, outside Blender: you add bars, boxes, cylinders, outlines and bent pipes, each melting into the body over the fillet you give, and cut bores and pockets the same way. It writes four levels that stay true to the body. After `exec(compile((K/'castpiece.py').read_text(encoding='utf8'),'castpiece.py','exec'))`, `castpart(name, finish, file)` puts it into the model. The head of `kit/cast.py` shows a whole example.

Read `kit/kit.py` for all arguments. It is short.

## model.json

| key | meaning |
|---|---|
| `name`, `class` | name of the files, and the triangle class |
| `sheets` | texture sheets and their size: `{"Body": 4096}`. The first is the default. Pass `mat='Other'` to a builder for another |
| `finish` | per sheet `textured`, `smooth` or `metal`, which sets how much relief the check expects. A clear lens, a lit panel or a clean display is `{"plain": "why"}` |
| `tolerance` | how far, in mm, each level may leave the true surface |
| `density` | texture sharpness per finish: 1 is normal, less for what nobody looks at |
| `share` | name beginnings of parts that wear one texture: four casters need one |
| `repeats` | parts left out of the bake because an identical one stands in |
| `shade_reach` | how far, in metres, soft shade reaches into corners |
| `views` | cameras: `[direction it looks from, point it looks at, width in metres, pixels wide, pixels high]` |

## Only what can be seen

Model what shows, not what is there. A screw in its hole is a head, a tap in the wall is what stands out of the wall, a cushion on a pan has no underside, a lens tube has no thread behind its ring. End a piece just inside the surface that covers it, by less than a millimetre on small things, so no gap opens at a far level. Leave off the faces that lie on another piece.

A part that is covered completely stays on the parts list with `left_out` and the reason, without `pieces`. Read its photo all the same when it decides how a visible neighbour looks.

What the game opens, moves or takes off is seen: the trunk under its lid, the seat of a magazine, the frame behind a slide. Behind clear glass is seen too. `python checks/hidden_check.py MODEL --shape F.npz` names every piece with triangles no side shows and where they lie.
The other way round it is a fault as well: what is left out must not open a view. Game engines draw the front of a triangle only, so a missing end, back or underside shows the sky through the model, while every preview still looks whole. `python checks/through_check.py MODEL --shape F.npz --level N` finds it before the bake; do it for all four levels, most of these holes are in the far ones. Let the piece reach in under its neighbour, or give it the missing face.

## Habits that save time

- Build from the photo's real construction: a folded cabinet is a folded sheet with returns, not a box.
- Let parts touch or overlap by about half a millimetre. Two faces must never share a plane, they flicker.
- Folded sheet steel has soft bends of 4 to 5 mm, not a hairline bevel. Give every visible edge a radius. Light catches it, and it is what makes metal look like metal.
- Put weave, grain, tread and stitching in the relief of `paint.py`, not in triangles.
- Look at every level. Levels 1 and 2 show every piece, level 3 every shape you can still make out.

## Far levels

All four levels wear the texture painted for LOD0. A far face that is named, sized or placed differently from the near one shows the wrong piece of that texture: a dark halo beside a plate, a lever without its ON, a red dot as wide as half a plate. So:

- **Give every level the same full outline and the same profile, and let the kit thin it.** Do not write a second, simpler list for far levels, and do not swap a rounded shape for a plain box. Every builder takes `tol`, a factor on the model's `tolerance`. Give one per level: `tol=(.3, 1, 1, 1)[lod]` keeps LOD0 finer, a larger number thins more. For small corner radii use a small factor at LOD3 too, or the four corners come out uneven.
- When a level needs certain rows of a profile, name them with `rows=` (or `cols=` in `sheet`), counted in the full list. Do not hand over a shorter list.
- A cap or a hole edge must use the corners its wall kept: `c = loops(...)` returns them, then `outline[c[:-1]]`.
- Take corners away where nobody can see it: a full circle can be thinned evenly with `[::(1, 2, 3, 4)[lod]]`.
- Real screw wells, slots and small holes in a flat face belong to LOD0. From LOD1 on leave the face closed: the dark hole is already in the paint.
- A panel that is a frame with an inner sheet at LOD0 and one plain face far away must wear the inner sheet's name and size. The frame has a hole there, and the far face turns black.
- Parts that share one texture (`share`) have to face the same way in their own frame. A mirrored left and right part cannot share when it carries print or one-sided wear.
- Paint ink, labels and scales as `part(..., face=normal)`, one flat face without a back.
- **What lies on something follows the surface that level really has.** A mattress, dome or seat gets lower between its corners when it is thinned, so a belt, strap, label or cable placed on the ideal surface sinks in or hangs above it. Measure the finished triangles of that level and lay the belt on those.
- **Whatever holds a part stays as long as the part does.** If a grip, rail or tube is drawn at a level, so are the joints that carry it, or the tube is made long enough to reach the frame.
- **A hose or tube has at least four sides, the same count and turn as its sleeve,** and enough points on its bend to stay on its line. Three sides sit off center and stick out of the sleeve.
- **A band round a part has its corners where that part has its corners at that level,** a little further out. Fewer corners cut inside it and the part shows through.
- Two pieces that meet at a rounded corner must round it the same way at every level. If one keeps the curve and the other squares it off, a slit opens between them.
- When far corners square off and reach further out, pass the paint places of the full shape (`flat=`), or all paint between them slides a few mm.
- Never end a level branch with `return`: every part written below it silently disappears at that level.
- Merge corners that fall on each other. A triangle without any size costs memory and shades wrongly.
- Whatever holds a part stays as long as the part does: no knob without its shaft, no strap end without its hook, no guide without its sleeve.
- Screw heads that are only a flat face far away lie on the surface, not at the height of the full head.
- A soft top that is thinned on its own no longer meets its side. Build the top first and end the side on the border the top really has at that level (`rim` in the gurney example).
- Keys and buttons that stand over a well: bring the floor of the well up under them far away, or they float.
- The picture on a lit screen reaches the frame on all four sides. When the device is off, its lamp is off too.
- A tray that something fills, such as a cushion in its pan: give `tray` the height the filling starts at as `deep`. Far levels are then closed there. Closed level with the rim, the board covers the rolled edge of the cushion.
- A bent tube or neck that ends over a wheel needs its corners where the wheel is: check the gap at every level, not only at LOD0.
- Aim for every level at no more than 55 % of the one before.

`shape` prints four warnings. Look at every part they name, at every level:

| warning | means |
|---|---|
| `BORROWED PLACE` | a far face has a name the near level does not have |
| `OTHER CUTS` | a far strip is cut into pieces at other places |
| `WRONG SIZE` | a far face is much larger or smaller than the near one of that name |
| `WRONG PAINT` | a far face shows paint from another spot, with the distance in mm. A few mm on a plain, even surface does no harm |

The paint is laid out from `kit.py` and your `shape.py`. When either changes after baking, `build` stops at the assembly step and tells you to build again. Do that: an old layout puts every mark in the wrong place.

Your own eyes come last: put the four levels under each other in one picture. The checks can all pass while a far level looks wrong.

## Curves

The curve check fails flat strips that stand in for a bend when they leave the true curve by more than half a millimetre. Take more steps where it bends tightly, fewer where it is nearly straight, and roll soft edges in steps of about 20 degrees. Real flats, such as a hexagon head or the bevelled well of a mains inlet, go in `facets` in `fit.json` with their photo.

Round holes, bosses and rims do not have to be perfect circles, they have to be even: the same number of sides for the same size, evenly spread. Never simplify a body with its holes in it. Simplify it solid, then cut the holes and lay the round bosses over it with a fixed number of sides, and take the triangles for that from the soft areas. `kit/cast.py` does both by itself for everything made with `cyl`, and stays inside the limit you give it. The round hole check refuses a model whose holes came out crooked.
