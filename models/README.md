# Printable dizi

![Dizi in C, D, E, F and G](renders/dizi-all-keys.jpg)

Bamboo-style transverse flutes in C, D, E, F and G, generated from the acoustic designs in [`../acoustics/results`](../acoustics/results). The generator reads bore, wall, holes and lengths from `geometry_<key>.json`; the outside shape, joints and engraving are built round them.

- **Print one:** [PRINTING.md](PRINTING.md), Chinese in [PRINTING.zh.md](PRINTING.zh.md). Tuning sheet: [tuning-table.pdf](tuning-table.pdf).
- **Files:** one zip per key with STL and 3MF, made by the build below.
- **For web pages:** `display/dizi_<key>.glb` (plain, without engraving) and `display/holes_<key>.json`. For the customizer, `display/engraving_<key>.json` holds the free area, the surface and the drawings, and `display/head_<key>.bin` the plain printable head.

![Close-up](renders/dizi-D-close.jpg)

## How it is made

| Part of the shape | Rule |
|---|---|
| Round every hole | the outside is exactly the design cylinder, so the wall is the design wall |
| Elsewhere | the bamboo stands 0.4 mm or more above that cylinder; nodes, rings and caps add more. Nothing is cut below it except the engraving on the head, more than 60 mm from the embouchure, and the key letter on the lower body, more than 9 mm from the nearest hole |
| Thread bindings | grooves 0.36 mm deep in the added material, for real thread |
| Joints | tenon and socket with a 0.15 mm gap all round, a groove for thread or tape, 45° noses that need no support, marks on the back |
| Tuning slide | between embouchure and membrane hole, 0 to 12 mm, a line at the nominal 4 mm, rings to fill the gap |
| Middle joint | between holes 4 and 3, between the hands |
| Hole edges | outer radius 0.25 mm at the embouchure, 0.3 mm at finger and end holes, sharp at the membrane hole |
| Engraving | 0.6 mm deep; at least 3.5 mm of wall is left |

![Parts](renders/dizi-D-exploded.jpg)

## Pitch of the finished shape

The meshes are measured again (sections through the wall, bore and joints) and the result is put back into the acoustic model. Computed change against the design, in cents, with the 4 mm spacer ring in the slide:

<!-- built: made by dizi_models tables -->
| Key | 5 | 6 | 7 | 1 | 2 | 3 | 4 | #4 | second octave |
|---|---|---|---|---|---|---|---|---|---|
| C | +1.0 | +1.4 | +1.5 | +1.5 | +1.4 | +1.4 | +2.3 | +1.6 | +0.8 to +2.6 |
| D | +1.1 | +1.4 | +1.5 | +1.5 | +1.4 | +1.4 | +2.3 | +1.6 | +0.8 to +2.6 |
| E | +1.2 | +1.5 | +1.6 | +1.6 | +1.5 | +1.4 | +2.3 | +1.6 | +0.8 to +2.8 |
| F | +1.2 | +1.5 | +1.6 | +1.6 | +1.4 | +1.4 | +2.4 | +1.5 | +0.8 to +2.8 |
| G | +1.3 | +1.6 | +1.6 | +1.7 | +1.4 | +1.4 | +2.5 | +1.6 | +0.8 to +2.9 |
<!-- end built -->

Most of it comes from the rounded hole edges. Their effect is taken from a separate flow calculation, [`tools/edge_rounding.py`](tools/edge_rounding.py). Without the spacer ring the gap in the slide moves notes by up to 20 cents, which is why the rings exist.

## Engraving

`plain`, `cloud`, `plum`, `bamboo`, `fret` (回纹). The drawings are curves written in [`dizi_models/art.py`](dizi_models/art.py). The line beside them is by Li Bai (701–762):

> 谁家玉笛暗飞声
> "From whose house does the sound of a jade flute fly in the dark?"

It opens 春夜洛城闻笛, "Hearing a flute in Luoyang on a spring night". The text was compared in [Wikisource](https://zh.wikisource.org/wiki/春夜洛城聞笛) and in two anthologies there, 唐詩品彙 and 御定佩文齋詠物詩選, which print it as 誰家玉笛暗飛聲. The engraving uses simplified characters.

## Build it

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt    # .venv/bin/python on Linux or macOS
.venv/Scripts/python -m dizi_models                        # parts, display models, tables, zips: about 3 minutes
.venv/Scripts/python -m pytest                             # about 1 minute
```

`python -m dizi_models slice` and `render` repeat the slicing check and the pictures; they need PrusaSlicer and Blender. Print files go to `out/`, which is not in git.

## Checks

| Test | Limit |
|---|---|
| Every STL closed, every edge shared by exactly two faces, one body | all 60 files |
| No triangle passes through another | 10 parts, chosen among the finest engravings |
| Hole centres, hole axes, bore, wall at every hole, measured on the STL files, against the design | 0.05 mm |
| Pitch change, first octave | 3 cents |
| Joint gap, no overlap between parts at 0, 4 and 12 mm opening, joints clear of holes | 0.02 mm |
| Engraving depth, remaining wall | 0.6 mm ± 0.03 (median), over 2 mm |
| Height of parts | 240 mm |

PrusaSlicer 2.9.8 slices every part in all five keys, with one of the five head versions per key, for a 220 × 220 × 250 mm printer (`results/slicing.json`). It warns about small overhangs on the spacer rings.

## Limits

- The pitch comes from a model. Its uncertainties are listed in [`../acoustics/README.md`](../acoustics/README.md).
- Outer corrections of the holes are computed for a plain cylinder; the shallow slope round the pads is ignored.
- There is no STEP file: the kernel ([Manifold](https://github.com/elalish/manifold)) works with meshes.

## Licences

Models, textures and drawings are made by this code and share the licence of the repository. The characters are outlines of Ma Shan Zheng, SIL Open Font License 1.1 ([fonts/OFL.txt](fonts/OFL.txt)); `fonts/` holds a subset with 13 characters. No photographs or outside textures are used.
