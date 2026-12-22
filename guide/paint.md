# Writing paint.py

Start with `from painter import *` and end with `if __name__=='__main__':run(globals())`. Write one function per finish named in `shape.py`. It gets a piece `p` and the wear `w` (0 clean, 1 worn) and returns five things:

    return color, roughness, metalness, height, relief

Color is 0 to 255 in RGB, the rest 0 to 1. Relief comes from `p.slope(...)`. A sixth value makes clear material (how solid each point is), a seventh makes light (what it gives off).

`python remaster.py paint NAME --draft` repaints without rebuilding the shape.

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

## Print and labels

A label that goes round a curve lies on many strips. Its texture must run on from strip to strip with no gap or overlap, or letters double at every seam. No check sees that. Render the label close up and read every word.

Draw text with Pillow and `font('arialbd.ttf', size)`; a computer without that font gets a similar one. The examples show how to lay a picture on a flat place in mm. Keep the contrast at 7 to 1, or 4.5 to 1 where it is worn. Copy the layout of a real label from the photo, and use symbols from published artwork.

## Old plastic

It is off-white and only slightly yellow. `kit/tone.py` takes extra yellow out of pale plastic when the model has a `tone.json`.
