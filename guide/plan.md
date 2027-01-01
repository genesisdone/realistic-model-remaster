# Planning a prop

A good plan means nobody has to look anything up while building. `python remaster.py plan NAME` lists what is missing until it says FULL. `examples/extinguisher/plan.json` is a complete one.

## Find the real one

1. Name what you see on the original: features, counts, places, color family.
2. Find the exact product: make, model, year. Good sources are service manuals, parts lists, patents, catalogs, museum pages, Wikimedia Commons and sale listings.
   **Open the maker's parts list first**, before you look for a single size or photo. It says which parts exist, what they are called and their numbers, and every later search runs on those numbers. It is the first of the `documents`, and every part carries its `number`. `build` stops at once without it. No such list anywhere: `no_parts_list` names three places you looked and what you listed the parts from instead.
   Then get the drawings before you shape anything: blueprint with dimensions, exploded parts drawing, assembly plan. Go down the parts list line by line: every part is built, or `drawings` says why nobody can see it.
   Work out every joint now, not while shaping: for each part write in `joins` how it meets its neighbours and what closes the corners, and in `seen_in` the photo or page that shows that joint. Parts that are one pressing on the real thing are one piece on the model. `build` refuses a new model without this.
   Small parts get the same care as big ones. For every handle, switch, button, speaker, lock, latch, lamp or gauge find a close-up and write down at least three things it shows (`features`): the keyhole, the seam round the flap, the dished rocker, the arrows, the grille holes. `build` refuses a plan without them. Anything a key, coin or card goes into gets its own line, with the opening of the real one: `slot` (`shape`, `mm`, `depth`). It is cut into the part, never drawn on.

   Every part gets its own photo (`own_photo`): one that shows this part alone, off the car, out of the box, on a parts shop page or in a teardown. Take the part number from the parts drawing and look it up. One picture of the whole object does not count for all its parts, and two parts never share a picture. Only when nobody shows a part alone may you use a close crop of the built-in one, and you name the places where you looked. A part seen alone shows its real outline, its back, its mounting and which area is a hollow and which one stands out; on a photo of the whole object these are easily mixed up.

   **Sizes come from paper, never first from a picture.** For every part open, in this order: a drawing with dimensions, the workshop manual, the maker's or a rebuild-parts catalogue under the part's own number. Write what they print into `sizes` (`on`, `span`, `mm`, `source` = the page itself, `says` = its exact words). `build` refuses a new model without them, and refuses any size read off a photo unless a drawing, a manual and a catalogue were all opened first and `no_size` names each page and what stood there. Then the photo is scaled by two published sizes that agree with each other. This is not paperwork: a car starter listed as "Length 11.3 in" was really that long only in its box; scaled by it, the motor came out at 98 mm instead of the 78 mm in the manual. So a bare outer length, width or height over 100 mm needs a second page with the same figure. `python checks/size_check.py` without a model explains every field.

   Where such pages are found: the maker's own parts site (product pages with large clean pictures, by part number), online workshop manuals (drawings, torques, wear limits), maker's data sheets as PDF (their drawing page), rebuild-parts catalogues (length, diameter, bolt circle). Standard parts carry a size with them: a bolt torque in the manual gives the bolt, a pipe thread or a hexagon across its flats (`span`: `flats`) has one size in its standard. So a photo that shows an M6 hole or a 13 mm hexagon can be scaled by it.

   Make sure the page and the photo show YOUR version of the part. Makers change a part under the same name: check the year, the engine and the superseded numbers, and find one photo of it mounted. A fuel pressure sensor was built after a clean shop photo of the type used five years earlier, and had to be made again.

   Say of every photo whether it shows the part by itself: `own_photo.alone` true or false (`laid_out: true` when it lies loose beside other loose parts). A piece cut out of a picture of the whole object is `alone: false`. It counts only with `searched`: three pages or more on three different sites that you really opened for this part, `[{"where": page address, "words": what you looked for, "found": what the page shows}]`, one of them under the part's own number, and with `shown.beside`: what stands round it on the picture and hides which side. Write each part by itself. The same sentence under two parts, or one reason for taking many pieces out of the comparison, is refused.
   Searching does not settle it. A crop is refused until the person the model is for has agreed to it for that part: show them what was searched, ask, and write the question and their own words under `own_photo.agreed` (`asked`, `words`, `when`). The gate prints every such part each time it runs.
   A small, blurred or dark photo is refused. Look the part up by its number and take the large pictures of its product page. When nothing better exists, `only_photo` says why, and `own_photo.searched` holds the pages (below).

   The photo has to **show the part**: whole, nothing in front of it, no words or arrows drawn over it. Look at it and write what you see (`own_photo`: `shown`: `share`, `covered`, `marks`). Under 80 %, cut off by the edge of the picture, or with drawn marks, it is refused. An engine block was once shaped from a photo of the finished engine in the car, where the pump, the hoses and the brackets hide most of it; it came out as a set of flat slabs. The bare block of an engine rebuilder showed every bulge and rib. For anything cast, forged or moulded look for three sides (`sides`): rebuilders and used-parts sellers photograph a bare part all round.

   **Number every surface before shaping.** Open the photo of the part large and put a number on each face, slope, step, hollow, groove and rib it shows (`surfaces`: px on the photo, what it is; three at least, or `surfaces_plain` says why there are fewer). Each number has to be a surface of its own on the model. People see at once when a thing with twenty faces was built from four; the outline check does not, because both have the same outline. `python checks/relief_check.py --plan MODEL` says what is missing. After shaping, `relief_check.py MODEL` lays the plain grey model under the photo, from the photo's own camera, and rings every line of the photo the model lacks. Where the outline can not give the camera, list places known on both (`relief`: `points`, `front`, `photo` with `why` when it is another picture). A ring is closed by building the detail, or in `relief.json` one by one, with what it really is (scratch, print, reflection, shadow, dirt) and words of its own. Show that list to the person the model is for.

   **A place read off one slanted photo is not a measurement.** A gun turned a few degrees put its catch 8 mm and its text box 5 mm too far back, and doubled the length of its front sight, because the pixels were divided by one scale. Solve the camera from places known on both sides first, and read the rest through it; two photos, one from each side, have to agree.

   **Round things are never put together from boxes.** Say for each part how the real one was made (`made`: cast, forged, moulded, pressed, milled, turned, tube, cut, woven; or one answer per piece when a part is made of several). A cast, forged, moulded or pressed part has no sharp edge and hardly a flat face, so read its round shapes off the photo with their radius (`curves`: on, mm, seen): the small roundings of the edges as well as the big bulges, at least three. Such a part is built as ONE body whose ribs, bosses and bulges run into each other over fillets. `python checks/form_check.py MODEL` measures it: share of curved surface, number of directions it faces, how much of it is a box or one straight extrusion, and whether each radius is there. A face that really is flat (a machined joint, a label) goes into `flat` with what the photo shows. `kit/cast.py` makes such bodies. Every radius needs its own reading: at least four points read off an enlarged picture with a pixel grid, the circle drawn over the picture and looked at, lying on the edge within about half a pixel. Work out the scale from a size printed in that same view, never from another view or by eye, and say in `seen` where it was read. Three points always give a circle, also a wrong one.

   Photos give the shape: outline, folds, ribs, what stands proud. Compare each part with its photo BEFORE shaping it (`match`): trace the outline, read the sizes, the gaps, and for every two pieces that meet whether one stands level, proud or sunk. Also read WHERE each smaller piece sits in the bigger one (`place`: share from the left, share from the top): a red dot sight passed every check with its spanner holes on the wrong side, right in size and depth, mirrored in place. The check asks for it as soon as a piece stands off the middle. While building, `python checks/match_check.py MODEL` measures the model the same way, names what is off and puts photo and model side by side in `proof/match`. Finding a wrong shape is the job of this check and of whoever builds the model, never of the person who asked for it.
   Give each part its spot of color too, BEFORE painting it (`paint`): for every material one can see, a box on its own photo that shows only this material (`px`, no edge, no print, no glare), and in words what it is and how its skin looks (`what`). Is that photo too dark or taken with a flash, name a better one of the same part in the spot (`photo`). `python checks/paint_check.py --plan MODEL` says what is missing.
   Every button, key and switch moves, so it stands in an open slot that goes down into the panel. Read the slot's width off the photo and list it (`buttons` in `match`: on, in, mm, deep). A painted line, a ridge round the button, or a button standing on a closed face fails. Only a sealed foil keypad has none, and then the list says so.
3. Find it from the front, back, side, top and underside, then each part close up. Search at least four different ways before writing that no photo exists.
4. Look at each photo, then keep it:

   `python remaster.py photo FILE --source URL --object "hospital bed" --shows "crank handle; red grip" --tags "bed crank" --view detail`

   You can also put photos in the prop's folder and list them in `photos.json`: `[{"id", "file", "object", "shows": [], "view", "url"}]`.

## The fields

| field | holds |
|---|---|
| `object`, `slug`, `file`, `class` | name, folder, original file, and the class from the triangle table |
| `original` | `size_mm` (3 numbers), `features` (3 or more), `places`, `pictures` |
| `current` | `faults` of the model there is now, and what to `keep` |
| `counterpart` | `variant` (make and model), `why` it matches, `sources` (2 or more), `period` with `introduced`, `source`, `note` |
| `limits` | what the old model could not show: `feature`, `original`, `real`, `photos`, `build` |
| `earlier` | what an earlier remake does better, as `better` and `kept`, or `{"none": why}` |
| `shared` | `{"places": []}`, or `{"single": why it can only stand here}` |
| `drawings` | blueprints, exploded parts drawings, assembly plans, parts lists and service manuals: `documents`, and `parts`, the whole real parts list with the pieces of the model that are that part, or why it is left out. Every part says what the real one is for (`does`) and which parts hold it (`held_by`). See `checks/drawings_check.py` |
| `dimensions` | 6 or more: `what`, `mm`, `from` (drawing, manual or catalogue page; measured or scaled from a photo only where `no_size` shows that nothing is published) |
| `views` | photo ids for `front`, `back`, `side`, `top`, `underside`; without a photo: `none`, `tried`, `instead` |
| `parts` | `id`, `shape` (how it is made), `size_mm`, `joins`, `photos`, `material`, `details` |
| `fasteners` | `id`, `type` with its thread (`bolt M8 x 25`), `head`, `drive`, `finish`, `size_mm` (first the width of the head as seen, across the flats for a hexagon), `count`, `where`, `photos`, `pieces` (names in `shape.py`, `#` for numbers), `known`: `published` with `source`, `photo` or `standard`; `washer_mm` for a washer or flange that is its own piece |
| `moving` | `part`, `travel`, `gap_mm` |
| `cushions` | `part`, `crown_mm`, `sag_mm`, `creases`, `seams` |
| `glow` | `part`, `color`, `where` |
| `sockets` | `part`, `standard` (id in `library/sockets.json`), `depth_mm` |
| `marks` | `id`, `text` or `symbol`, `source`, `size_mm`, `place`, `sits`, and `only_here` for shared props |
| `materials` | `name`, `scan` (ids), `finish` (`textured`, `smooth`, `bare metal`, `clear`), `rgb`, `roughness` (low, high), `wear` (3 or more of `what`, `where`, `how`), `uv` |
| `coverage` | for each category the parts or materials that cover it, or `{"absent": why}` |
| `lods` | four entries: `triangles`, `keeps` |
| `steps`, `proof` | the build order, and the pictures that will prove it |
| `decisions` | `question`, `chosen`, `why` wherever sources differ |
| `reuse`, `open` | parts shared with other props; open questions, which must end up empty |

## Limits, the field that matters most

Write down every place where the old model shows its age, and what will be built instead:

    {"feature": "horn", "original": "six flat sides", "real": "round molded cone with a rolled mouth",
     "photos": ["horn-close"], "build": "round, 32 sides near, rolled 5 mm mouth"}

"As in the original" is never a reason to keep a facet, a straight strip or a bare box. A photo of a real one made that way is.

**Labels are parts.** Search the maker's parts lists for the word label and find each one on a photo before the plan is closed. On one cot a black band had been built as grip tape; the list names it as a printed label with a yellow field, and three more labels were missing.
