# Acoustics of the dizi

This folder computes hole positions and sizes for transverse bamboo flutes (dizi) in C, D, E, F and G, A4 = 440 Hz, meant to be 3-D printed. Everything here is simulation. The model is compared with measurements published by others.

**Result.** In all five keys every note of the first octave is within 5.5 cents of equal temperament in the matrix model, and within 4.2 cents once the difference to an independent 3-D calculation is applied. The 3-D mesh itself reads 1.5 to 4.4 cents high; allowing for that, the worst note (the cross-fingered 4) is about 9 cents flat. The second octave is reported but not in tune everywhere: between −34 and +22 cents.

![Predicted intonation](figures/intonation.png)

## Which geometry file to use

| File | Use |
|---|---|
| `results/geometry_C.json` … `geometry_G.json` | **The final designs.** For a flute played with a membrane on the membrane hole, as a dizi normally is. |
| `results/geometry_C_sealed.json` … `geometry_G_sealed.json` | Variants for a flute that will always have tape over the membrane hole. Not the final design. |

Both exist because a free membrane lowers the pitch, and lowers high notes more than low ones. Taping over the membrane hole raises the notes of the final D design by 11 to 35 cents and those of G by 22 to 77, so one set of holes cannot be in tune in both states.

Lengths are in mm. `x = 0` is the centre of the embouchure hole and `x` grows towards the open end. `angle_deg` is measured round the bore axis: 0 is the line of the embouchure and finger holes, 180 is the back. Holes are radial, straight through the wall, without undercut. `size_axial` and `size_around` are the full axes along and across the tube. `h6` is the finger hole nearest the mouth. The two back holes, at 130 and 230 degrees, are both needed. Every `x` below the tuning joint already contains its nominal 4 mm opening.

| Key | bore / outer | h6 | h5 | h4 | h3 | h2 | h1 | back | open end |
|---|---|---|---|---|---|---|---|---|---|
| C | 17.25 / 25.25 | 166.0 | 198.1 | 230.2 | 269.1 | 287.1 | 326.0 | 390.1 | 446.1 |
| D | 16.25 / 24.25 | 146.3 | 174.9 | 203.6 | 238.3 | 254.3 | 292.0 | 345.9 | 400.9 |
| E | 15.25 / 23.25 | 128.7 | 154.1 | 179.8 | 210.4 | 225.4 | 259.1 | 307.3 | 357.3 |
| F | 14.25 / 22.25 | 122.2 | 146.7 | 171.0 | 199.8 | 214.8 | 246.5 | 291.5 | 337.5 |
| G | 13.25 / 20.75 | 107.6 | 129.6 | 151.7 | 177.2 | 192.2 | 220.2 | 260.2 | 305.2 |

The wall is 4.0 mm in C, D, E and F and 3.75 mm in G. The thinner G wall comes from the source: the patent allows an outer diameter of 20 to 21.5 mm for G, one step less than the pattern of the other keys, and the design takes the middle of each range. G was tuned with 3.75 mm, so print it that way.

Finger holes are 7.15 to 9.35 mm across. Oval holes of the same area change the pitch by about 1 cent (3-D calculation, D), so ovals may be used.

## Run it

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # .venv/bin/python on Linux or macOS
.venv/Scripts/python -m dizi_acoustics                      # everything, about 40 minutes; the mesh step needs 7 GB
.venv/Scripts/python -m dizi_acoustics notes figures        # only some steps
.venv/Scripts/python -m pytest                              # 30 tests, about 40 s
```

Steps: `design fem mesh notes validate offset scaling uncertainty figures`. Run the commands in this folder.

| File in `results/` | Content |
|---|---|
| `notes_<key>.json` | fingering, target, model frequency, cents, resonances with Q for both octaves; effect of taping the membrane hole; tuning-joint table |
| `fem3d_check.json` | 47 fingerings by both methods |
| `fem3d_convergence.json` | 3-D result against element size and size of the air domain |
| `validation.json` | comparison with published measurements |
| `offset_study.json` | where the offset against the measured bangdi comes from |
| `scaling.json` | turning a D dizi into a G dizi |
| `uncertainty.json` | sensitivities and Monte Carlo |

## How a dizi plays its scale

With all six holes closed the dizi sounds the fifth degree. Opening holes from the far end gives 5 6 7 1 2 3 ♯4. The only semitone among these, 7 to 1, falls low on the tube, where holes 2 and 3 are 15 to 18 mm apart. There is no hole for the natural 4. It is a cross-fingering, ○●●○○○, which the designs put in tune. Half-covering hole 6 also gives a note near 4: with exactly half the area open it is about 45 cents sharp, so the finger must cover more than half.

## Model

**Matrix model** (`tmm.py`). Pressure `p` and volume flow `u` are carried along the bore by 2 × 2 matrices.

- Bore: `[cosh ΓL, Z sinh ΓL; sinh ΓL / Z, cosh ΓL]`, with Γ and Z from the exact round-tube solution including viscosity and heat conduction.
- Closed hole: a side branch of length `t + t_m` that ends on the finger pad, which fills −0.76 b²/a of it.
- Open hole: a side branch with acoustic length `t_e = t + t_m + t_i + t_r`: wall, matching volume, inner correction, outer correction. Each hole also adds a small negative series length `t_a`.
- Open holes and the open end act on each other through the outside air, as point sources in free space.
- Plug: the stopped cavity between plug and embouchure hole, in parallel with the bore.
- Membrane: `Z = [R + j(ωm − K/ω)] / S²` in series with its hole.
- Player: the note sounds where `Im(Z_in + Z_face) = 0`. `Z_face` is the empirical mouth impedance that Dickens fitted to flutists; it depends on frequency. A factor κ, 1 in the design, stands for more or less lip cover.
- Air: 30.3 °C at the mouth, falling 7.7 °C per metre, saturated, 2.5 % CO2. We take this to be a warmed-up flute in a room near 22 °C.

**3-D finite elements** (`fem3d.py`). The Helmholtz equation is solved for the air inside the bore and holes and around the tube, on curved tetrahedra, with wall losses as a boundary condition. No hole or end correction is put in. It covers the passive flute with the membrane hole sealed; the difference between the methods is then carried over to the played note.

**1-D finite elements** (`fem1d.py`). A second solution of the lossy horn equation, to check taper, losses and temperature gradient.

**Design** (`design.py`). Least squares over seven positions, six diameters and the plug, for eight first-octave notes, with a light weight on the second octave and on equal hole sizes. Bore, wall, embouchure and membrane hole are the mid-range values of a published set of instruments. Limits: holes 7.0 to 9.6 mm, spacing 15 to 39 mm, plug 7 to 11 mm. The first pass showed the matrix model up to 9 cents above the 3-D one (on the lowest note up to 4 below), by nearly the same amount in every key, so the final design aims half way between them.

All sources, and how each was read, are in [SOURCES.md](SOURCES.md).

## Checks

![Validation](figures/validation.png)

| Comparison | Outcome |
|---|---|
| 3-D elements against matrix model, 47 fingerings on 6 instruments | −8.6 to +3.8 cents, mean size 3.9 |
| 3-D elements on finer meshes, 3 fingerings | the mesh in use reads 0.6 to 1.9 cents above the finest one, and by extrapolation 1.5 to 4.4 cents above the limit; size of the air domain: below 0.6 cents |
| 1-D elements against matrix model, 7 fingerings | below 0.02 cents |
| Plain open pipe, 3-D against theory | below 1.5 cents (test) |
| Measured F bangdi, first two resonances, 7 fingerings, membrane hole sealed | **model 62 and 68 cents low**; note-to-note scatter 8 and 5 cents; partly explained, see below |
| Same, with the −1.7 mm embouchure term the authors fitted to their set-up | 29 and 36 cents low; scatter 9 and 4 cents |
| Pitch drop caused by the membrane, 14 values | after refitting one constant: rms error 8.4 cents |
| Same, on a D dizi measured by others | model 31 cents, measured 19 to 37 |
| Published dimensions of C, D, E, F, G instruments, nothing fitted | 13 cents sharp on average, scatter within a key 13 to 17 cents; the cross-fingered 4 lands within −7 to +33 cents |
| Measured outer correction of single holes | formula and 3-D within the scatter of the measurements for larger holes |
| Hole-position rule attributed to a maker, not used in the design | differs from the designs by at most 0.026 of the distance from embouchure to back holes |

The 3-D calculation contains no fitted corrections and sides with the matrix model.

### Where the offset against the measured bangdi comes from

What was measured is the input admittance at the outer face of the embouchure hole, through a printed coupler, and its maxima are compared. No mouth or radiation term belongs there and none is added. The authors' own model does better than ours: in the one fingering they plot against the measurement (their Fig. 6, ●●●●○○) its first three peaks are 4 to 13 cents low, ours with the same table and the same −1.7 mm term 27 to 39 cents low (read from the zero-phase crossings; reading error up to 8 cents). To find out why, `offset.py` rebuilds their model from the printed equations and the toolbox they name, without using our code, and changes one assumption at a time.

The dips of the admittance, between the peaks, help to separate causes. A wrong embouchure length moves the peaks and leaves the dips alone; a wrong bore, hole or temperature moves both.

| Change to the authors' model as printed (●●●●○○) | peaks, cents | dips, cents |
|---|---|---|
| embouchure correction −3.4 mm instead of −1.7 mm | +29 | 0 |
| embouchure correction left out | −28 | 0 |
| no inner length correction at the embouchure | +38 | 0 |
| flanged radiation added at the embouchure (wrong here) | −62 | 0 |
| matching volume of a flush hole | −10 | −4 |
| plug 1 mm nearer the embouchure | +1 | +7 |
| no coupling between open holes; other coupling or back-hole factor | 0 to +2 | 0 to +3 |
| unflanged instead of flanged open end | 0 | 0 |
| air at 25 °C instead of 20 °C | +14 | +14 |
| wall 3.5 mm instead of 4 mm at every hole | +20 | +9 |
| putty 1 mm deep in the closed holes | +7 | +6 |
| listed positions read as edges instead of centres | −29 | −31 |

1. **Our model against theirs: explained.** Rebuilt as printed, their model agrees with ours to 4 cents on average (5 at most) and is 28 cents below the curve they plot. For the main tube without the embouchure section it matches their plotted curve (Fig. 10, ○ on the last three holes) to 1 cent on average and 6 at most. The difference is therefore all in the embouchure hole. Their plotted curve fits an embouchure correction of −3.4 mm, twice the printed −1.7 mm. With −1.7 mm it cannot be reproduced. How the second −1.7 mm got in, or whether something equivalent was done, cannot be told from the paper.
2. **Both models against the measurement: only partly explained.** Their correction was chosen to fit the peaks, so agreement there is not a test. At the second dip, which no embouchure correction can move, the measurement is 24 cents above our model and 21 above their plotted one. This evidence is thin: the first dip does not show it (12 cents below our model, where one pixel of the published figure is about 16 cents), and the third could not be read. Together with the peaks it suggests an embouchure part, equal to a hole 1 to 3 mm shorter than calculated, and a general part of roughly 15 to 47 cents. The data do not fix the split. The paper does not state the air temperature of the measurement (20 °C is its model's default), and gives one rounded wall thickness, 4 mm, for all holes. A warmer room, a thinner wall or putty pushed into the holes would each act in the right direction. None can be checked, so nothing was adjusted.

No error was found in the matrix model, and the designs do not use this correction. If the same unknown cause acts on a printed flute, it will play some tens of cents sharp as a whole, with 5 to 9 cents of scatter between notes. The tuning joint can lower the D flute by 35 to 62 cents.

## Why a shortened D dizi is not a G dizi

![Scaling](figures/scaling.png)

The lowest note would need 99 mm less tube. A single cut cannot give that: only 70 mm lie between embouchure and membrane hole, and 45 mm between hole 1 and the back holes. If instead every distance along the tube is multiplied by 0.749 while bore, holes and wall stay the same, the notes come out 76 to 164 cents flat. Retuned so that the lowest note is right, the top notes are still 90 to 106 cents flat.

The reason is that an open hole does not end the tube where it is drilled. It acts as if the bore went on by about

    ΔL = t_e (a / b)²

with `a` the bore radius, `b` the hole radius and `t_e` the acoustic length of the hole. On the D flute this is 30 mm, and the embouchure hole adds a similar term. These lengths do not shrink when the tube is cut. They are a larger share of a short tube, and largest for the high notes.

What must change follows from the same formula. Fingers and walls keep `b` and `t_e` nearly fixed, so ΔL shrinks in step with the wavelength if the bore **area** does: `a ∝ f^(−1/2)`. In the full model, scaling the lengths by 1/f and the bore by f^(−p) keeps the scale most even at p = 0.62 and gives the right pitch at p = 0.70. With the membrane hole sealed the two values are 0.50 and 0.56, close to the formula's 1/2, so most of the excess comes from the membrane. The published instruments follow p = 0.71 from D to G. With such a bore, hole positions stay close to proportional to 1/f (exponents between −0.97 and −1.07).

Scaling **every** dimension by 0.749 also works almost perfectly in a lossless tube: exact transposition, and 2 to 3 cents flat with wall losses. It fails in practice because lips and membrane do not scale (3 to 27 cents sharp here) and because the finger holes shrink to about 6 to 7 mm.

## How sure is it?

![Effect of 0.2 mm](figures/sensitivity.png)

| Cause (assumed spread, one standard deviation) | absolute pitch | between notes |
|---|---|---|
| Blowing: κ ± 0.3, CO2 ± 0.5 % | 26 cents | 6.5 cents |
| Room 15 to 30 °C (uniform) | 11 | 0 |
| Printing: 0.1 mm per dimension, 0.1 mm common to all holes, plug 0.5 mm | 6 | 2.5 |
| Membrane tension: 3300 ± 350 Hz | 5 | 1.8 |
| Finger pads ± 25 %, wall loss ± 25 % | 3 | 1.0 |

Values are for D. Together the 95 % range is about ±37 cents on the lowest note and ±74 on the highest. After the whole flute is tuned it is about ±22 cents at the ends of the scale and ±5 to 9 in the middle. If printing were the only error, 79 % (G) to 88 % (C) of prints would keep all eight notes within 10 cents after tuning.

- Most important dimensions: wall thickness (0.2 mm too thick: up to 10 cents flat), diameter of hole 6 (0.2 mm: 9 cents on the note 4), bore, embouchure hole. A 0.2 mm error in a hole's position is worth about 1 cent.
- The tuning joint matters. Between embouchure and membrane hole it should open from 0 to 12 mm, nominally 4. On D, closing it raises the notes by 18 to 32 cents, opening it to 12 mm lowers them by 35 to 62.

## Limits

- No jet is modelled. The model gives the pitch at which the tube wants to sound. It does not say how easily a note starts or how loud it is.
- The mouth impedance comes from Boehm-flute players. For a dizi it is an assumption, and it is the largest uncertainty.
- The angle between the two back holes is an estimate from a photograph.
- No loss measurement of a printed bore was found. The bore should be printed smooth: more loss lowers the pitch slightly and weakens the sound.
- The effect of the membrane on **timbre** is not modelled. Its linear effect on the resonances is (`figures/admittance.png`). The bright buzz comes from the nonlinear motion of the wrinkled film. The published model needs a jet model as a source and constants that its author found to change within an hour of measuring, so any spectrum computed from it would be a guess.
- Carving the outside changes wall thickness. Keep the full wall (4 mm, G 3.75 mm) round every hole, or recompute.
