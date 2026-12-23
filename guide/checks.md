# The checks

`python remaster.py check NAME` measures the finished files. Reports are in `checks/`.

| check | fails when | extra list |
|---|---|---|
| surface | a material reads as one flat color, has too little relief or no change in roughness | `finish` in `model.json` |
| fit | a piece floats, a surface is missing or inside out, two faces flicker, a texture is stretched, a far level changes the outline | `fit.json` |
| triangles | over the class ceiling, triangles wasted on flat areas, fans | `class` in `model.json` |
| curves | flat strips stand in for a curve | `facets` in `fit.json` |
| cables and print | a cable stops short of its socket or leaves a gap round it, print lies under hardware, runs off its surface or has no reason | `plugged`, `prints` in `fit.json` |
| unpainted | a level shows texture that was never painted | |
| pieces | a piece of LOD0 is missing on LOD1 or LOD2 | `unseen` in `fit.json`: `{"name": "why nobody can see it"}` |
| raised marks | a symbol or letter sinks into its surface | `seat.json` |
| sockets | a port has the wrong outline or is too shallow | `sockets.json` |
| print | a legend cannot be read | `prints.json`: `{"picture": "proof/x.png", "list": [{"name", "box", "worn"}]}` |

The header of each script in `checks/` explains its list in full.

`fit.json` tells the fit check what the file alone cannot:

- `loose`, `hollow`: pieces that really hang free or are really open, each with a reason from the real object
- `flat`: stickers and print, with test points on and beside them
- `moving`: buttons, wheels, levers: `{"name", "at": [x, y, z]}`, in metres
- `cushions`: `{"name", "at", "normal"}`
- `lit`: everything that glows
- `joints`: plugs in their sockets
- `facets`: real flats, such as a hex nut, with the photo that shows them
- `plugged`: every cable end, `{"name", "mouth": [x, y, z], "out": [x, y, z], "radius", "deep"}`. `out` is the way the cable leaves
- `prints`: every label and word, `{"name", "at", "normal", "up", "size": [width, height], "why"}`. `why` names the photo or the real reason

Both lists have to be there. A prop without cables or print says so with an empty list.

Print goes on a flat area. If a label lies across an edge, a screw or a curve, the check says so. Plug ends sit within .1 to .5 mm of the hole's edge.

**What the file checks do not see** is far paint in the wrong place. `python remaster.py shape NAME` prints it as `WRONG PAINT`, see [shape.md](shape.md).

## Done

`python remaster.py finish NAME` runs every check once more. Only when all pass does it delete what the build left behind: bake measurements, logs and pictures older than the model. `--keep` only lists them.

## Part by part

For a careful review, `python remaster.py review NAME` puts every planned part beside its real photos.

1. The first run writes `shown.json`. Fill in `views`: for each part, the pictures in `proof/` that show it. If a detail was left out, name it in `modeled` with the reason.
2. The second run writes `review.json` and `Inspect.html`, a page with every part, its photos and a question. The photos have to be in the library (`python remaster.py photo ...`).
3. `python remaster.py review NAME verify` fails parts that are missing, unphotographed, simplified or not yet answered.

## What checks cannot do

They do not know if it looks good, or if a photo shows the right product. Open the pictures. `python remaster.py selftest` proves that the checkers still catch their own wrong examples. Run it after changing one.
