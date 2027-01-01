# The checks

**One gate, every check, every kind of model.** `checks/gate.py` runs every planning check in the folder and shaping, baking, painting and exporting stop until all of them pass; `--final` runs every other check on the finished files. Nobody picks which checks a model gets, not for a gun, a car or a small thing: there is no option for it, and a new check joins by itself. Never run a few checks by hand and call that the plan. The gate also makes `proof/parts_sheet.jpg`: every part, its number and its own photo, red where it is only a piece of a bigger picture. **Show it to the user before you shape anything.**

`python remaster.py plan NAME` runs it. In a shared project a `rules.json` above the models gives the year limit and the library.

There are two checks. Reports are in `checks/`.

| | `python remaster.py light NAME` | `python remaster.py full NAME` |
|---|---|---|
| asks | is anything wrong with the files themselves? | is every part, and every piece of it one can see, like the real item, and does it make sense there? |
| needs | only the finished model and `fit.json` | the parts list, photos and sizes in `drawings.json` as well |
| takes | under a minute | one to a few minutes |
| when | any time: after a change of paint or labels, before showing anybody a picture, for a quick look at an old model | before a model counts as finished. `build` and `finish` run it, and `check` is the same command |
| look at | `checks/light.jpg`: six sides, four levels, every label close up, every map | `checks/full.html`: each part's photo, the model beside it and all that was found on it. It holds other people's photos, so it is never published |

`FAIL` has to be repaired. `LOOK` is for your own eyes: the script saw something it cannot judge.

**The light check** covers:

- maps: color, normal and roughness/metal are there, in the right slot, of the right sheet and the same as in `maps/`; the normal map is not upside down (DirectX); no black holes, no missing-texture pink, no single roughness value; the far levels wear the same pictures
- text: every row of `prints` is looked at square on and read by a text reader (the one in Windows, or tesseract). It fails when it is blank, faint, too small, mirrored, upside down or says something else than `text`
- labels: the place in `prints` cuts through no letters and hangs over no edge; words that stand on no list are named; words from `never_print` in `rules.json` fail
- places: nothing floats, sinks or flickers, all levels have the same size and place, and fewer triangles each
- textures: nothing flat, stretched, unpainted or broken off at a join

Rows of `prints` may say more: `"text": "ULTOR 7000"` (what it reads), `"on": "case_back*"` (the piece it belongs on), `"worn": true` (rubbed off on the real one too), `"moulded": true` (cut, stamped or raised letters without paint: the check measures how deep they are, at least 0.076 mm and 1.6 mm high, and clear of the skin round them), `"symbol": true` (no words), `"turned": "why"` (upside down on the real one), `"real": [{"photo", "box", "source", "says"}]` (the same print on photos of the real product: no more is asked than the real one reaches there, measured by the check itself).

- `"arc": 0.0125`: letters that run round a dial. Radius in metres, their heads point outward, `size` is the length along the arc and the height.
- `"covered": "photo and why"`: a print that stands partly under a cap or a ring on the real one too. It is then judged on its own surface.

Run `full_check.py FOLDER` once without `--fast` on the finished files before `gate.py --final`. Every legend needs its row in `prints` and its box in `prints.json`.

**The full check** runs the light check and everything in the table below, puts each complaint on the part it is about, and then asks of every part in `drawings.json`:

- does every piece one can see belong to a part, and was it compared with the photo?
- `"does"`: what is the real one for? Whoever cannot say that has not understood the part, or it does not belong there
- `"held_by"`: which parts hold it? They have to touch on the model. `"world"` stands for the ground, a wall or a part of another model. A part that touches nothing needs `"hangs"` with the reason

While you are still shaping there is no game file yet: `python checks/full_check.py MODEL --shape F.npz` (`T` in metres, `N` piece names) already asks whether every visible piece belongs to a part, was compared with a real photo and is held by something. `match_check.py MODEL --shape F.npz` does the same for the photo readings alone, so a wrong width, height or outline shows before anything is painted. Heights are measured where the two pieces meet in view, so read them there on the photo, not between two far faces; a piece that is hidden from `front` cannot be read.

If the shape was built again after the game file was made, both checks say so instead of judging the wrong pieces.

| check | fails when | extra list |
|---|---|---|
| surface | a material reads as one flat color, has too little relief or no change in roughness, or a lit screen picture stops short of its frame | `finish` in `model.json`, `screen_border` in `fit.json` |
| fit | a piece floats, at any level, a belt or strap sinks into what it lies on, a surface is missing or inside out, two faces flicker, a texture is stretched, a triangle has no size, a far level changes the outline | `fit.json` |
| match, zoom | a small step beside a long part (a foil on a 2 m rail, a stop at the end of a tube) is measured in a picture round the smaller piece, so it is read to the tenth of a millimeter | |
| triangles | over the class ceiling, triangles wasted on flat areas, fans | `class` in `model.json` |
| curves | flat strips stand in for a curve | `facets` in `fit.json` |
| round holes | a round hole, boss or rim has too few sides for its size (8 up to 10 mm across, 10 up to 25, 12 up to 70, then 16), crooked ones, or fewer than its equals on the same body. The usual cause: the finished body was simplified as a whole, and the screw holes went to pieces while soft areas kept their triangles | `facets` in `fit.json`, for an Allen socket or another real flat |
| cables and print | a cable stops short of its socket or leaves a gap round it, print lies under hardware, runs off its surface or has no reason | `plugged`, `prints` in `fit.json` |
| unpainted | a level shows texture that was never painted | |
| pieces | a piece of LOD0 is missing on LOD1 or LOD2 | `unseen` in `fit.json`: `{"name": "why nobody can see it"}` |
| out of sight | something is built that nobody can see: a whole piece inside another, more than a third of a piece's triangles, or more than 4 % of the model's; a part whose list says it is hidden is built all the same | `left_out` in `drawings.json` and no pieces. Only for what the game shows in another state: `travel` in `fit.json`, `comes_off` in `model.json`, or `seen_when` in `fit.json`: `{"piece*": "how the game brings it into view"}` |
| see-through | one can look right through the model somewhere, at any of its levels: a ring without a back, a follower without an underside, a slit at a lid. A game draws only the front of a triangle; preview pictures draw both sides and hide the fault | `against` in `fit.json` for a side that stands on a wall or the floor, with the reason; nothing else |
| fasteners | a screw, bolt, nut, stud, rivet or washer on the model is not in `fasteners`, has no photo or source, or has another head, width or number than the real one | `fasteners` in `plan.json`, `not_fasteners` in `fit.json`: `{"washer_tank": "what it is instead"}` |
| assembly | a bolt, nut or screw hangs over an edge, sinks in, is cut by the piece beside it or has no room for a wrench; a hose, cable or bent pipe stops in the air with a cut end; something passes through glass or a mirror; a piece has no photo of the real one | in `fit.json`: `seated`: `{"nut#": "photo x: why"}`, `open_ends` and `through`: `{"at", "within", "why"}`; photos in `plan.json`, or `pieces.json`: `{"hose*": {"photo", "source", "shows"}}` |
| drawings | the maker's parts list is not the first document, a part has no number from it, no blueprint, exploded parts drawing or assembly plan was looked up, a part of the maker's parts list is neither on the model nor explained, or the model has a piece no parts list knows | `drawings.json`, or `drawings` in `plan.json`: `documents` (`kind`, `title`, `source`, `page`, `shows`), `parts` (`part`, `drawing`, `pieces` or `left_out`), `none_found` (`looked`, `nearest`) |
| real sizes | a part has no published size with the page it is printed on; a size was read off a photo before a drawing, a manual and a catalogue were all opened; the photo is scaled by one size alone or by two that disagree; the figure is a shipping box; the model measures different | in `drawings.json`, on every part: `sizes` (`on`, `span`, `mm`, `source`, `says`, `second`) or `no_size` (`number`, `looked`, `measured`, `against`) |
| detail | a handle, switch, button, speaker, lock, latch, lamp, gauge or similar small part is one plain lump, or the list of what its close-up photo shows is missing or shorter than three; a keyhole, coin slot, card slot or the like is not a real opening of the listed length, width and depth, or something covers it | in `drawings.json`, on that part: `close_up`, `features` (`what`, `on` a piece or `paint: ...`), or `plain` with the reason and photo; for anything a key, coin or card goes into, its own line in the list with `slot` (`shape`, `mm`, `depth`) |
| nothing skipped | a button, key, knob, wheel, lever or pedal is not in `moving`, a cushion not in `cushions`, a lamp or screen not in `lit`, a socket not in the sockets file, and no reason is given; a raised symbol is sunk or hovers. An empty list is never a pass | rows in `fit.json`, or `still`, `unpadded`, `unlit`, `nosocket`, `inlaid`: `{"piece*": "why"}`; `listed_check.py --fill MODEL` measures the rows for `moving` |
| photo match | a button, key or switch has no open slot round it, or the slot is not as wide and deep as on its photo; a part has no photo of its own (one that shows this part alone), two parts share a picture, or the finished shape does not measure like its photo: outline, sizes, gaps, and what stands level, proud or sunk; pieces that meet in view without a word about how they stand to each other; the pictures of model and photo side by side (`proof/match`) were not looked at since the last change; a part is "measured" against itself; two copies of a part cannot be told apart because `art/names0.npz` is missing or old | in `drawings.json`, on every part: `own_photo` (`source`, `shows`, `file`, or `crop_of`, `box`, `looked`) and `match` (`photo`, `box`, `front`, `level`, `gap`, `size`, `outline`, `without`: pieces that were off when the photo was made, each with how one sees that); in `match.json` what was compared. `python checks/match_check.py` without a model explains every field A `level` may carry its own `front` when the seam is read off another photo. Never copy the model's own numbers in as photo readings: they pass every time and prove nothing. |
| travel (guns, or when `fit.json` has `travel`) | a slide, trigger, hammer, lever or magazine has no travel listed and no reason under `fixed`; on its whole way it cuts into something, ends up hanging in the air, or uncovers an empty inside; two parts cut into each other when both move | list each moving part under `travel` with its pieces, direction or turning axis, length and the source for them; the text at the top of `checks/travel_check.py` shows the form |
| gun (guns only) | the shading was not baked part by part on this very shape, or something that moves was baked as if it were fixed; the outline from the side, front or top leaves the game's own gun, a hand or muzzle point has moved, the paint is not sharp in the hand, or a sight, magazine or other attachment has no model of its own, has not passed all checks as it is now, floats on its mount or cuts into the gun | fill in `gun` in `fit.json` as the text at the top of `checks/gun_check.py` shows; run `python checks/gun_check.py --pass ATTACHMENT` for each attachment first |
| round shapes | a cast, forged, moulded or pressed part is built from simple flat shapes: too little of its surface is curved, it faces few directions, it is a box or one straight extrusion, a large piece of it is a plain block, or a radius read off the photo is missing | in `drawings.json`, on every part: `made`, `curves` (`on`, `mm`, `seen`), `flat` with what the photo shows. Rebuild the part as one body with rounded joins (`kit/cast.py`), do not only soften its edges |
| outline | (with several photos, the view found here also turns the model for `photo match`) a part, turned until it is seen the way its shop photo was taken, overlaps the outline in the photo by less than 0.92 | in `match`: `pose_photos` (all pictures of this part alone, from different sides; one must reach 0.92, every one 0.85), `pose_pieces` (`!name` leaves a piece out), `pose_leave` (areas of the photo to ignore) and `pose_least`, both with `pose_why`, `pose_from` (`[where the camera looks, up in the photo]`: give it whenever front and back have the same outline, or the part is judged the wrong way round and passes), `pose_skip` with the reason. Pictures in `proof/pose`: look at them, an overlap says nothing about what lies inside the outline |
| texture runs | a part has no finish of its own, its color is off from its own photo, its skin is much lumpier, busier or flatter than on the photo, the spot chosen on the photo lies across an edge or a print, the spot is on a picture of the whole thing, or nobody wrote down how the part compares with its photo | in `looks.json` what was compared on each side-by-side picture; in `drawings.json`, on every part: `paint` (`on`, `px`, `what`, `shine`, `tol`, `light`, `white`, `tinted`), one entry per material, or `same_as` / `hidden`. `python checks/paint_check.py` without a model explains every field; the pictures are in `proof/paint` |
| parts list (only `finish`) | a part, fastener, finish or scan of the model did not get onto the list that later models reuse from | |
| far levels | a far level shows a color the closest one does not have there, or lost one it had, or has another tint over a wide spot, such as brown board beside black vinyl; a hose, tube or post left its line or got too thin | `far` in `fit.json`: `{"at", "within", "why"}`; `away`: `{"side": "back", "why"}` for a side fixed to a wall or floor, where nobody can stand |
| joins | the pattern of a material breaks off in a line where two texture pieces meet on a smooth surface | `joined` in `fit.json`: `{"at", "within", "why"}` |
| raised marks | a symbol or letter sinks into its surface | `seat.json` |
| sockets | a port has the wrong outline or is too shallow | `sockets.json` |
| print | a legend cannot be read: printed ones need 7 to 1, 4.5 where worn, or what the real one reaches on a photo of the parts list; cut ones are measured in depth | `prints.json`: `{"picture": "proof/x.png", "list": [{"name", "box", "worn"}]}` |

The header of each script in `checks/` explains its list in full.

`fit.json` tells the fit check what the file alone cannot:

- `loose`, `hollow`: pieces that really hang free or are really open, each with a reason from the real object Name the spot itself, one entry each: an entry whose `within` reaches over more than a fifth of the model is refused, because the test behind it could no longer fail
- outline on a line drawing: ink cannot be laid over a model, so trace the part's outline on the drawing, `pose_outline: [{on: [pieces], px: [[x, y], ...8 or more]}]` (`pose_traced: true` for drawings with grey fields). A drawing without a tracing, a loose photo (`pose_photos`) or an honest `pose_skip` is a fault. `pose_from` takes a third value, how many degrees the camera may lie off, so that a part turned a quarter round cannot pass
- `flat`: stickers and print, with test points on and beside them
- `moving`: buttons, wheels, levers: `{"name", "at": [x, y, z]}`, in metres
- `tucked`: a strap or strip that really lies in a groove, `{"at", "within", "why"}`
- `cushions`: `{"name", "at", "normal"}`
- `lit`: everything that glows
- `joints`: plugs in their sockets
- `facets`: real flats, such as a hex nut, with the photo that shows them
- `plugged`: every cable end, `{"name", "mouth": [x, y, z], "out": [x, y, z], "radius", "deep"}`. `out` is the way the cable leaves
- `prints`: every label and word, `{"name", "at", "normal", "up", "size": [width, height], "why"}`. `why` names the photo or the real reason

Both lists have to be there. A prop without cables or print says so with an empty list.

Print goes on a flat area. If a label lies across an edge, a screw or a curve, the check says so. Plug ends sit within .1 to .5 mm of the hole's edge.

`python remaster.py shape NAME` warns about far paint in the wrong place before the long build, as `WRONG PAINT`. See [shape.md](shape.md).

## Every mistake becomes a check

When you or the user finds a fault that all checks passed, do this before repairing the model:

1. Keep a copy of the broken game files.
2. Write or extend a check that measures this kind of fault on any model. Do not test for this one prop.
3. Run it on the broken copy. It has to fail and name the right place. Run it on models known to be good. They have to pass.
4. Recreate the fault with a few simple boxes or tubes in the script's `--test`, next to an honest version that passes.
5. Repair the model, then run the new check on every finished model. The same fault is usually in more than one.
6. Add a line to the table above and send the change to this repository.

Found this way: belts that sank into a mattress, handle grips left hanging in the air, a hose that no longer fit its sleeve, a black grip showing through its red band, paint grain that ended on a line down a bottle, a brown closing board that stood out round a cushion.

## Done

`python remaster.py finish NAME` runs every check once more. Only when all pass does it delete what the build left behind: bake measurements, logs and pictures older than the model. `--keep` only lists them. Other models that ship in the same folder, such as a second version of a screen or a loose plug, are named in `model.json` as `variants` and `parts`, or they count as leftovers.

Then the model is handed in, if `rules.json` names a `hand_in` script: build scripts, pictures and triangle counts go to the project you work for.

## Part by part

For a careful review, `python remaster.py review NAME` puts every planned part beside its real photos.

1. The first run writes `shown.json`. Fill in `views`: for each part, the pictures in `proof/` that show it. If a detail was left out, name it in `modeled` with the reason.
2. The second run writes `review.json` and `Inspect.html`, a page with every part, its photos and a question. The photos have to be in the library (`python remaster.py photo ...`).
3. `python remaster.py review NAME verify` fails parts that are missing, unphotographed, simplified or not yet answered.

## Detail that reads as simple

`relief_check.py` compares the plain grey model with the photo of each part, edge by edge. Red rings are lines or pieces of the photo the model does not have. It also wants every numbered surface to be there as a surface. Look at the pictures in `proof/relief`, not only at the count: on rough cast metal some rings are only grain, and a part with few lines proves little. Parts of which only a tiny end shows may be judged `by_eye`, with a reason that is printed every run.

## Left, right and place

A round or even part has the same outline from the wrong side. Two rules catch that:

- An outline that only fits mirrored fails. When the photo itself is mirrored, or shows the twin from the other side, write `"mirror": "why"` in the outline line.
- `place`: `{"on": [...], "in": [...], "at": [from left, from top]}` says where the middle of a small piece lies on a bigger one, as a share of its box on the photo. It is asked for whenever a compared piece sits off the middle.
- A piece that slides or screws in and out may leave one direction open: `"at": [0.5, null]` with `why`.

See-through pictures are laid over white before they are measured. Their hidden color is never read.

## What checks cannot do

They do not know if it looks good, or if a photo shows the right product. Open the pictures. `python remaster.py selftest` proves that the checkers still catch their own wrong examples. Run it after changing one.
