# Dizi

Chinese bamboo flutes in five keys, designed with an acoustic model and ready to 3D-print.

[**Open the page**](https://qiuxue-yee.github.io/bamboo-flute-customizer/) · [Paper (PDF)](paper/paper.pdf) · [Print guide](models/PRINTING.md) · [中文说明](README.zh.md)

![The five flutes, from C (680 mm) to G (480 mm)](models/renders/dizi-all-keys.jpg)

## What it is

A dizi is a transverse bamboo flute that plays one major scale easily, so players own several. This repository holds designs in C, D, E, F and G:

- hole positions and sizes computed with an acoustic model,
- printable parts made from them, in STL and 3MF: [C](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-C.zip), [D](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-D.zip), [E](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-E.zip), [F](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-F.zip), [G](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-G.zip),
- a paper on one question: why does a D flute that is shortened to G not play in tune in G?
- a page where you can turn the flutes, see the fingerings and hear each note. The sound is synthesised from the computed resonances.

## How it works

1. **Pitch.** A transmission-matrix model follows the sound wave through bore, holes, membrane and mouth and gives the pitch of each fingering. A separate three-dimensional finite-element calculation checks it. ([acoustics](acoustics/README.md))
2. **Design.** An optimiser moves and sizes the holes until the first octave is in tune and the fingers can reach.
3. **Shape.** A generator builds the bamboo, joints, plug and engraving round those holes. The finished meshes are measured and put back into the model. ([models](models/README.md))

## Results

All values are computed. 100 cents are one semitone.

| Question | Answer | Source |
|---|---|---|
| Is the first octave in tune? | Within 5.5 cents in all five keys; with the 3-D calculation and its mesh error, the worst note is about 9 cents flat | [notes_*.json](acoustics/results), [checks](acoustics/README.md#checks) |
| And the second? | Not everywhere: from 34 cents flat to 22 sharp | [notes_*.json](acoustics/results) |
| Do two methods agree? | Matrix model and 3-D elements differ by −8.6 to +3.8 cents over 47 fingerings | [fem3d_check.json](acoustics/results/fem3d_check.json) |
| What if a D flute is shortened to G? | Its notes come out 76 to 164 cents flat. The bore has to become narrower too, roughly as frequency to the power −0.6 to −0.7 | [scaling.json](acoustics/results/scaling.json), [paper](paper/paper.pdf) |
| Does the printable shape keep the pitch? | It moves by 1.0 to 2.5 cents in the first octave | [models](models/README.md#pitch-of-the-finished-shape) |
| Does it fit a printer? | Tallest part 218 mm; every part sliced for 220 × 220 × 250 mm | [slicing.json](models/results/slicing.json) |

## Limits

- Against the one dizi for which I found both dimensions and measured resonances, the model is 62 and 68 cents low on average for the first two resonances. The error is nearly the same for every note, with a scatter of 8 and 5 cents. [The cause is only partly known.](acoustics/README.md#where-the-offset-against-the-measured-bangdi-comes-from) The steps between notes are more certain than the pitch of the whole flute, which the tuning slide can move.
- The effect of the player's mouth comes from published data for the Western flute. Lips and breath alone shift the pitch by about 26 cents (one standard deviation).
- The model gives pitch. It does not say how easily a note starts, or how the membrane colours the sound.

## Run it

The page needs [Node.js](https://nodejs.org) 22 or newer:

```sh
npm ci
npm run dev            # http://127.0.0.1:18173
npm test               # data, fingerings, sound: a few seconds
npm run test:browser   # builds the page and tests it in a browser: about a minute
```

On Windows the browser tests use Microsoft Edge. Elsewhere run `npx playwright install chromium` first. The Python commands for the model and the shapes are in [acoustics](acoustics/README.md#run-it) and [models](models/README.md#build-it).

After a change in `acoustics/results`, run `acoustics/.venv/Scripts/python site/build_data.py`; it collects the numbers and pressure curves for the page.

## Folders

| Folder | Content |
|---|---|
| [`acoustics`](acoustics) | Acoustic model, sources, results, figures |
| [`models`](models) | Shape generator, display models, pictures, print guide |
| [`paper`](paper) | *Intonation and Geometric Scaling in the Chinese Transverse Flute (Dizi)*, LaTeX and PDF |
| [`site`](site) | The web page: HTML, CSS and plain JavaScript with three.js |
| [`tests`](tests) | Tests of the page |

An earlier version of this repository was a tool for putting patterns on a flute model. It is in the Git history.

## Licence

Code and models: [MIT](LICENSE). Text of the paper: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The characters engraved on the flutes come from Ma Shan Zheng, the page is set in EB Garamond and Noto Serif SC; all three are under the [SIL Open Font License](site/public/fonts-licence.txt).
