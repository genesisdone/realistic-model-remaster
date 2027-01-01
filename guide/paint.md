# Writing paint.py

Start with `from painter import *` and end with `if __name__=='__main__':run(globals())`. Write one function per finish named in `shape.py`. It gets a piece `p` and the wear `w` (0 clean, 1 worn) and returns five things:

    return color, roughness, metalness, height, relief

Color is 0 to 255 in RGB, the rest 0 to 1. Relief comes from `p.slope(...)`. A sixth value makes clear material (how solid each point is), a seventh makes light (what it gives off).

`python remaster.py paint NAME --draft` repaints without rebuilding the shape.

## Every part gets its own texture run

Do not paint a whole group with one finish called `cast`. A water pump, a compressor and a belt tensioner are all cast aluminium, and no two of them look alike. Go part by part:

1. Open the part's own photo, the one of this part by itself. A finish read off a picture of the whole thing is refused unless the person the model is for agreed to it for this part. Say what you see: base tone, tint, how fine the skin is, how it shines, where it is worn, stained or machined.
2. Write a finish for this part alone. It may start from a shared one, and must keep what that one draws (grooves, print):

        @own('water pump', 'cast')              # the part as named in drawings.json, and the finish it replaces
        def _(p, w):
            c, r, m, h, s = cast(p, w)          # shared base
            ...                                 # this part's own tone, skin, marks
            return c, r, m, h, s

   `only='pumpnose'` limits it to some of its pieces.
3. `python remaster.py part NAME "water pump"` paints that part only, takes its picture alone and lays it beside its photo in `proof/paint`, in about half a minute. The model itself is not touched.
4. Look at the picture, then read the numbers: how far the color is off, and how busy the skin is on both. Fix and repeat. Then write in `looks.json` what you compared on the side-by-side picture (`key` as printed, `same`: three things or more, `differs`: what and why); without it the part does not pass. Go on to the next part only when this one holds.
5. When all parts are done, `python remaster.py paint NAME` paints them together, so that color runs on across seams and all parts share one sheet.

Both ways were tried on the same six engine parts. Painted as a group, the color was off by 18.8 on average and the castings wore lumps like leather. Painted one by one it was 11.8 at the first try, and the lumps were gone. The part picture also showed wrong shapes nobody had noticed on pictures of the whole: when the photo and the part do not show the same thing, fix the shape first.

The color is measured under an even white sky, so glare does not count. The photo has light in it as well (a black shiny part mirrors the sky: a spot on such a reflection is refused): choose a spot without highlight or shadow, and if the whole photo is washed out or tinted, say so in `light`.

**A remake that keeps the color of its original** says so: `color` names a spot on a picture of the original and why the part does not take the color of its photo. Only the color comes from there. Skin, shine and wear are still compared with the photo of the real part.

**Name the pieces that face the camera.** A label, card or sheet with one side is measured from the front only; a piece turned away is left out of the picture. After every build, read the painter's own output too: a sheet that stops with an error keeps its old picture, and old pictures look like finished work.

**Say how it shines** (`shine`): `mirror metal`, `bright metal`, `satin metal`, `dull metal`, `gloss`, `half gloss` or `matt`. What gleams on the photo has to gleam on the model. The check looks at it in a photographer's tent, with bright walls and dark gaps to mirror, and wants real highlights beside real darks; roughness and metalness have to fit too. Bare steel, zinc and aluminium are not matched to the color of the photo, because polished metal shows the color of the room: keep the metal's own light base color and let shine, scratches and dirt vary. Metals with a color of their own (brass, copper, yellow zinc) get `"tinted": true` and are matched. `"white": true` is for things that really are white. A flat shiny face, such as a pane or a plate, mirrors one spot of the room only and can miss every lamp from the two usual sides. It gets a third picture, turned until the edge of a lamp lies across it: smooth glass shows that edge, dull glass does not.

## What a piece knows

Everything is an array with one value per texel, so you paint with real positions instead of guessing where things land on the sheet.

| | |
|---|---|
| `p.x`, `p.y`, `p.z` | real position in mm |
| `p.N` | direction the surface faces |
| `p.u`, `p.v` | place on the flat piece in mm |
| `p.ao` | open (1) to sheltered (0) |
| `p.crest`, `p.crease` | outer edges and inner corners |
| `p.key` | which part and piece this is |

## Scans

- `p.S('PaintedMetal014', 'Roughness', 6, 61)`: a map of a scan at 6 pixels per mm. The last number moves it, so two uses do not line up.
- `p.slope('Leather032', 13, 15, 101)`: its relief, at 13 pixels per mm and up to 15 degrees steep.
- `n(a)` centres a scan around zero, so `color*(1+.05*n(a))` changes it a little without shifting the tone.
- Each piece starts its scans at another place. When one real surface is built from several `poly` pieces, that shows as patches of another tone. Give them one start at LOD0 in shape.py: `isl['case/front1'].update(root='case/front', at=(u, v), span=(w, h))`, where `at` is the piece's lowest corner on the whole surface in mm. `sheet` does this by itself where it cuts a long strip.
- Every scan you name is downloaded when it is first needed. `python remaster.py find rubber black` searches 2,949 sets from ambientCG and Poly Haven.

## Wear

`q = soil(p)` gives masks that belong to this place: `q.dust`, `q.film`, `q.cloud`, `q.hand`, `q.scr` (scratches) and more. Combine them with position and shape, so each mark has a cause:

    worn = step(p.crest*(.75+.5*q.cloud), .62, .8)      # paint rubbed off edges
    c = mix(c, worn, (150,146,138)); m = m+.8*worn
    low = step(p.z, 24, 8)*sat(.3+q.film)               # dirt near the floor

- `mix(color, mask, target)` blends, `step(x, lo, hi)` is a soft threshold (also falling, when lo is larger), `sat` limits to 0..1.
- `metal(p, w, color, scan, ...)` is a complete bare metal. `dirt(p, q, c, r, m, h, s)` settles dust and grime in corners last.
- Change roughness more than color. Finger marks and polish should show up when the light moves.
- Rust, chips and cracks have a dark core, a ragged edge and a stain around them.
- **A break is never a straight cut.** A corner taken off with one flat face, a crack drawn as a line, a chip with an even edge read as simple geometry, however good the color is. Every broken edge, chip and crack on every model shows what the photo of a real one shows:
  - an outline that wanders, with small pieces missing beside the large ones;
  - a face of several shells that overlap, lumpy, with what is inside the material laid bare: stones and sand in concrete, fibres in wood, layers in plaster, bright or rusty steel under enamel and paint;
  - depth that the light can catch: large shells in the mesh, everything smaller in the normal map, from the same description so that both fit;
  - what time did since: rust runs from bare iron, dust in the hollows, edges worn round on old breaks, sharp and pale on fresh ones. Metal broken long ago is rusty, never clean;
  - cracks that branch, change their width and end in nothing.
- `kit/breaks.py` makes them: list the places once (`Break`, `Crack`), cut the casting with `break.tool()`, and give the same list to `broken(p, B)`, `crack(p, C)` and `relief(p, mm)` in `paint.py`. Paint that lifts off metal needs the same care: ragged islands, a raised lip, rust that creeps under it.
- `patches(p, seed, mm)` gives random patches with finer ones on top. Use it for stains, chips and rust. Noise of one size alone looks smeared up close, however well its colors fit.

## Where pieces meet

Every texture piece takes its pattern from its own spot of the scan. Where two pieces of one finish meet on a smooth surface, the painter brings color, shine and metal of both sides together by itself. What it cannot repair is a detail you draw on one side only: draw streaks, stains and scratches from the real position (`p.x`, `p.y`, `p.z`), not from `p.u` and `p.v`, and they run across. A wall that is split by hand into several pieces needs the same `root`, and `at` set to where each piece starts.

## Covered paint

Paint under a screw, a foot or a plate is never seen at LOD0, but a far level that leaves the screw out shows it. The painter fills such covered spots from the paint around them (`uncover`), so do not paint a dark disc there yourself. A painted stand-in for a hole or a vent belongs in the tone the real one shows from a few metres away, which is a soft gray and not black.

**Part by part bake.** `"bake": "parts"` in `model.json` bakes every part of `drawings.json` alone and then adds contact shading only between pieces fixed together for good. What moves (`fit.json` `travel`) or comes off (`model.json` `"comes_off": {"scope": ["scope*"]}`) gets and leaves no shadow. Every gun and every attachment must use it; it suits anything else with moving or removable parts.

Change the shape and you must bake and paint again before export: a sheet painted on an older shape puts its details beside the parts they belong to. The export refuses to run in that case.

## Print and labels

A label that goes round a curve lies on many strips. Its texture must run on from strip to strip with no gap or overlap, or letters double at every seam. No check sees that. Render the label close up and read every word.

Lay every word, number, label and logo with `p.letters(picture, W, H, a, b)`. It stops the painter when the print would come out as a mirror image on the model and says so when it stands on its head. On a piece whose front and back share one finish, `where` says which side carries the print. Then still look at each one close up. The Five-O's gearbox label and oil filter were both mirrored, and no check had seen it.

Draw text with Pillow and `font('arialbd.ttf', size)`; a computer without that font gets a similar one. The examples show how to lay a picture on a flat place in mm. Keep the contrast at 7 to 1, or 4.5 to 1 where it is worn. Where the print is no stronger on the real thing (white on gray, dark on black), do not make it stronger than it is: name photos of it under `real` in `fit.json` and draw your close-up from the camera of that photo, so that both are judged in like light. Look which way round it is on a photo of the same color: a silver scope can have black letters where the black one has white. Letters cut into metal without paint say `"moulded": true` and are judged by their depth. Copy the layout of a real label from the photo, and use symbols from published artwork.

Wear never takes a word away. Let it thin a letter by a third at most, and leave numbers, switch marks and ratings whole. Words, numbers and units have to agree with each other: a scale that reads in steps of 1 g shows `0`, not `0.0`.

A word touches nothing: not the number beside it, not a screw, not a seam. If it does not fit, use two lines or a smaller size, as the real one does.

## Things that give light

Displays, lamps and lit panels need the light value (the seventh return) on every piece of them, on the same sheet. If a film or a pane is cut into several pieces, check that all of them glow. Keep dirt on glass thin: a smoked window with blotches looks broken, not old.

Glass with a mirror coating is colored from one side and clear from the other. Give it its own sheet, make it solid there, and name the sheet in `one_sided` in model.json: its back is not drawn, in the game file or in the pictures.

## Old plastic

It is off-white and only slightly yellow. `kit/tone.py` takes extra yellow out of pale plastic when the model has a `tone.json`.
