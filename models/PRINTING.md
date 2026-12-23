# Printing and assembling the dizi

中文版：[PRINTING.zh.md](PRINTING.zh.md)

Dizi in C, D, E, F and G. Every part stands upright on a 220 × 220 × 250 mm printer without supports. All pitches in this guide are computed with the model in [`../acoustics`](../acoustics).

## Files

| File | Part |
|---|---|
| `dizi-D-0-test-a…`, `0-test-b…` | Small test piece. Print this first |
| `dizi-D-1-head-…` | Head, up to the first node. Choose one: `plain`, `cloud`, `plum`, `bamboo`, `fret` |
| `dizi-D-2-mouth` | Mouth section with the embouchure hole and the tuning slide |
| `dizi-D-3-upper` | Upper body: membrane hole, holes 6, 5, 4 |
| `dizi-D-4-lower` | Lower body: holes 3, 2, 1 and the end holes |
| `dizi-D-5-plug` | Plug that closes the bore behind the embouchure |
| `dizi-D-6-spacer-rings-2-4-6mm` | Rings for the gap in the tuning slide |
| `dizi-D-all-parts-….3mf` | Parts 1 to 6 on one plate |

STL and 3MF hold the same shapes. The files are already in print position. Do not scale them: another size is another pitch.

You also need two O-rings, a few metres of PTFE tape or waxed thread for the joints, about 25 m of dark red thread of 0.3 to 0.4 mm for the bindings, and dizi membrane with its glue.

<!-- sizes: made by dizi_models tables -->
| mm | C | D | E | F | G |
|---|---|---|---|---|---|
| Total length | 680 | 630 | 580 | 530 | 480 |
| Bore | 17.25 | 16.25 | 15.25 | 14.25 | 13.25 |
| Outside, at the holes | 25.25 | 24.25 | 23.25 | 22.25 | 20.75 |
| Wall at the holes | 4.00 | 4.00 | 4.00 | 4.00 | 3.75 |
| Height of 1 head | 200 | 197 | 193 | 165 | 150 |
| Height of 2 mouth | 119 | 113 | 107 | 103 | 92 |
| Height of 3 upper | 218 | 193 | 171 | 162 | 148 |
| Height of 4 lower | 205 | 189 | 171 | 160 | 147 |
| Filament change, part 1: bone below z | 22.7 | 21.0 | 19.3 | 17.7 | 16.0 |
| Filament change, part 4: bone below z | 11.5 | 9.5 | 11.0 | 9.5 | 9.1 |
| Plug O-rings, two (inner diameter × cord) | 13 × 2 | 12 × 2 | 11 × 2 | 10 × 2 | 9 × 2 |
| Plug face to embouchure centre | 7.0 | 7.0 | 7.0 | 7.5 | 7.5 |
<!-- end sizes -->

## 1. Print the test piece

It has the same wall, membrane seat, hole edge and joint clearance as the flute, and takes about 2.5 hours.

| Check | Should be | If not |
|---|---|---|
| Tenon in socket | slides with light friction before any thread is wound on; the gap is 0.30 mm on the diameter | too tight: set horizontal expansion to −0.05 mm. Loose is fine, thread takes it up |
| Finger hole | the size in the design file, within 0.1 mm | correct "hole horizontal expansion" |
| Wall, measured beside the hole | the value in the table, within 0.1 mm | correct the extrusion multiplier. The wall matters most: 0.2 mm too thick is up to 10 cents flat |
| Bore | the value in the table, within 0.1 mm | as above |
| Membrane seat | smooth, no ridge at the hole edge | thinner layers, or sand lightly |

## 2. Print the flute

| Setting | Value |
|---|---|
| Position | as loaded. Parts 1, 2, 3: tenon up. Part 4 stands on its wide end cap |
| Material | PLA for the stiffest and cleanest print; PETG if the flute may get warm. Keep PLA out of a hot car |
| Nozzle, layer | 0.4 mm, 0.16 mm |
| Walls | 5 perimeters and 100 % infill, so that the wall is solid and airtight |
| Supports | none |
| Brim | 8 mm, outside only |
| Seam | at the back |
| Speed | outer wall 25 to 40 mm/s; tall thin parts shake at high speed |

`dizi-0.4mm-pla.ini` holds these settings for PrusaSlicer. Print one tall part at a time if your printer shakes. PrusaSlicer estimates 234 g of PLA and 22 hours for the whole D flute (C: 266 g, 25 hours; G: 142 g, 14 hours). It also warns about overhangs on the spacer rings; print those slowly.

Bone-coloured ends need no second nozzle: start parts 1 and 4 in bone white and change to bamboo colour at the height given in the table above.

## 3. Clean up

1. Remove the brim. Run a round stick with 400-grit paper through each bore until it feels even, then stop. Aim for a smooth surface, not a wider bore.
2. The top of each round hole may sag a little. Scrape it round with a knife or a round file and measure it.
3. Leave the edges of the holes as they are. They already have a radius of 0.25 mm (embouchure) and 0.3 mm (finger holes), which raises the computed pitch by 1 to 2.5 cents. The membrane hole must keep its sharp edge.
4. Seal the bore with two thin coats of a clear finish that its maker calls safe for skin contact once cured. Let it cure fully before the flute touches your lips.

## 4. Assemble

1. **Plug.** Put the O-rings on, with a trace of cork grease. Push the plug, flat face first, into the head end of part 2. Stop when the deep line on the stem is level with the end of the section. The fine lines are 1 mm apart.
2. **Middle joint.** Wind PTFE tape or thread into the groove on the tenon of part 3 until it turns stiffly in part 4. Turn the two marks on the back into line. This joint can be glued.
3. **Tuning slide.** Wind the groove on the tenon of part 2 in the same way, so that it still slides. Drop the 4 mm ring into the socket of part 3 and push part 2 in until it touches the ring. The outer rings now stand 4 mm apart and the line round the tenon just shows. This is the nominal position.
4. **Head.** Fit part 1 on part 2 in the same way, marks in line.
5. **Bindings.** Wind the dark red thread side by side into the shallow grooves. Lay a loop of thread under the last turns, pull the end back through it and fix it with a small drop of glue. The band next to the middle joint also hides its seam.

Two rings can be stacked: 2 and 4 make 6 mm, and so on up to 12. Always fill the gap. An open gap of 4 mm widens the bore there and moves the notes apart, by up to 20 cents on the G flute.

## 5. Stick on the membrane

Ask for **dizi membrane** or **dimo** (笛膜). It is a thin film from inside a reed, sold in small bundles by shops for Chinese instruments and on large online marketplaces. The usual glue is **ejiao** (阿胶), sold with it. Garlic juice works too.

1. Cut a rectangle that reaches 3 to 4 mm past the hole on all sides. The grain of the film runs along the flute.
2. Moisten the ejiao and rub a thin film of glue round the hole. Keep glue out of the hole.
3. Lay the membrane on. Before the glue dries, pull it gently lengthwise so that fine, even wrinkles run across the hole.
4. Let it dry for a few minutes and blow. A dull or hoarse sound means it is too loose, a thin one without buzz means it is too tight. Moisten the edge and correct it.

Without the membrane, or with tape in its place, the flute plays sharp and unevenly: these holes are computed for a membrane.

Sources for this section: [Eason Music School](https://www.easonmusicschool.com/?p=3377), [maigoo.com](https://m.maigoo.com/goomai/67977.html) (Chinese), [Wikipedia: Di mo](https://en.wikipedia.org/wiki/Di_mo).

## 6. Tune

Warm the flute by blowing for a few minutes. Play **1** (three holes closed, three open) and compare with the table.

- Sharp: pull the tuning slide out and fit a longer ring.
- Flat: push it in and fit a shorter ring.
- If only the high notes are off, check the plug and the membrane before anything else.

Blowing direction and lip cover move the pitch by 20 cents or more, so judge the slide by several notes.

Computed change of the eight first-octave notes when the slide is moved, in cents, against the nominal 4 mm. The two numbers are the least and the most affected note.

<!-- joint: made by dizi_models tables -->
| Opening, mm | C | D | E | F | G |
|---|---|---|---|---|---|
| 0 | +16 … +29 | +18 … +32 | +20 … +36 | +22 … +37 | +24 … +42 |
| 2 | +8 … +14 | +9 … +16 | +10 … +18 | +11 … +19 | +12 … +21 |
| 4 | 0 | 0 | 0 | 0 | 0 |
| 6 | -14 … -8 | -16 … -9 | -18 … -10 | -18 … -11 | -20 … -12 |
| 8 | -28 … -16 | -32 … -18 | -35 … -20 | -37 … -21 | -40 … -24 |
| 10 | -42 … -23 | -47 … -26 | -52 … -30 | -55 … -32 | -60 … -36 |
| 12 | -56 … -31 | -62 … -35 | -69 … -40 | -72 … -42 | -80 … -48 |
<!-- end joint -->

## 7. Fingering and tuning table

Holes are counted from the end of the flute: hole 6 is nearest the mouth, played by the left index finger; holes 3, 2, 1 belong to the right hand. ● closed, ○ open. 5' and the notes after it are the second octave, blown harder. A4 = 440 Hz. In brackets: computed deviation of the printed shape in cents. The model puts the second octave out of tune by up to about 35 cents; correct it with the breath.

<!-- tuning: made by dizi_models tables -->
| Note | Holes 6 5 4 3 2 1 | C: note, Hz (cents) | D: note, Hz (cents) | E: note, Hz (cents) | F: note, Hz (cents) | G: note, Hz (cents) |
|---|---|---|---|---|---|---|
| 5 | ●●●●●● | G4 392.0 (+0) | A4 440.0 (+0) | B4 493.9 (+0) | C5 523.2 (+0) | D5 587.3 (+0) |
| 6 | ●●●●●○ | A4 440.0 (+4) | B4 493.9 (+4) | C#5 554.4 (+3) | D5 587.3 (+3) | E5 659.3 (+4) |
| 7 | ●●●●○○ | B4 493.9 (+3) | C#5 554.4 (+3) | D#5 622.2 (+3) | E5 659.3 (+4) | F#5 740.0 (+3) |
| 1 | ●●●○○○ | C5 523.2 (+4) | D5 587.3 (+4) | E5 659.3 (+4) | F5 698.5 (+5) | G5 784.0 (+5) |
| 2 | ●●○○○○ | D5 587.3 (+4) | E5 659.3 (+4) | F#5 740.0 (+4) | G5 784.0 (+3) | A5 880.0 (+4) |
| 3 | ●○○○○○ | E5 659.3 (+5) | F#5 740.0 (+5) | G#5 830.6 (+4) | A5 880.0 (+3) | B5 987.8 (+4) |
| 4 | ○●●○○○ | F5 698.5 (+7) | G5 784.0 (+7) | A5 880.0 (+7) | Bb5 932.3 (+6) | C6 1046.5 (+8) |
| #4 | ○○○○○○ | F#5 740.0 (+4) | G#5 830.6 (+4) | A#5 932.3 (+4) | B5 987.8 (+3) | C#6 1108.7 (+5) |
| 5' | ○●●●●● | G5 784.0 (-2) | A5 880.0 (-3) | B5 987.8 (-4) | C6 1046.5 (-6) | D6 1174.7 (-9) |
| 6' | ●●●●●○ | A5 880.0 (-30) | B5 987.8 (-27) | C#6 1108.7 (-29) | D6 1174.7 (-30) | E6 1318.5 (-33) |
| 7' | ●●●●○○ | B5 987.8 (-27) | C#6 1108.7 (-25) | D#6 1244.5 (-24) | E6 1318.5 (-23) | F#6 1480.0 (-23) |
| 1' | ●●●○○○ | C6 1046.5 (-16) | D6 1174.7 (-14) | E6 1318.5 (-12) | F6 1396.9 (-11) | G6 1568.0 (-10) |
| 2' | ●●○○○○ | D6 1174.7 (-14) | E6 1318.5 (-9) | F#6 1480.0 (-5) | G6 1568.0 (-1) | A6 1760.0 (+6) |
| 3' | ●○○○○○ | E6 1318.5 (-7) | F#6 1480.0 (+0) | G#6 1661.2 (+7) | A6 1760.0 (+12) | B6 1975.5 (+25) |
| #4' | ○○○○○○ | F#6 1480.0 (-28) | G#6 1661.2 (-19) | A#6 1864.7 (-14) | B6 1975.5 (-11) | C#7 2217.5 (-2) |
<!-- end tuning -->

The same table on one sheet of A4: [tuning-table.pdf](tuning-table.pdf).
