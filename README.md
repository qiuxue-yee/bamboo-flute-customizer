# Dizi

Chinese bamboo flutes in five keys, designed with an acoustic model, ready to 3D-print with your own engraving.

[**Open the page**](https://qiuxue-yee.github.io/bamboo-flute-customizer/) · [Paper (PDF)](paper/paper.pdf) · [Print guide](models/PRINTING.md) · [中文说明](README.zh.md)

![The five flutes, from C (680 mm) to G (480 mm)](models/renders/dizi-all-keys.jpg)

## What it is

A dizi is a transverse bamboo flute that plays one major scale easily, so players own several. This repository holds designs in C, D, E, F and G:

- hole positions and sizes computed with an acoustic model,
- printable parts made from them, in STL and 3MF: [C](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-C.zip), [D](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-D.zip), [E](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-E.zip), [F](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-F.zip), [G](https://github.com/qiuxue-yee/bamboo-flute-customizer/releases/download/models-v1/dizi-G.zip),
- a paper on one question: why does a D flute that is shortened to G not play in tune in G?
- a page where you can turn the flutes, see the fingerings and hear each note. The sound is synthesised from the computed resonances,
- a customizer on the same page: choose a drawing or bring your own picture, place it on the head of the flute, and download the head with the drawing cut into it (STL) or the whole flute (GLB). The picture stays in your browser.

![The head of the D flute with the plum blossom engraving](docs/customizer.jpg)

## How it works

1. **Pitch.** A transmission-matrix model with wall losses follows pressure and flow through bore, holes, membrane and mouth. The coupling of the open holes through the outside air is included. A note is taken where the reactance of the tube and of the player's mouth cancel, $\mathrm{Im}[Z_\mathrm{in}(f)+Z_\mathrm{m}(f)]=0$. A separate three-dimensional finite-element solution of the Helmholtz equation checks it. ([acoustics](acoustics/README.md))
2. **Design.** Fourteen dimensions of each flute are fitted by least squares to equal temperament at A4 = 440 Hz, within limits for the reach and size of the fingers.
3. **Shape.** A generator builds the bamboo, joints, plug and engraving round those holes. The finished meshes are measured and put back into the model. ([models](models/README.md))

### Why the bore has to change

An open hole of radius $b$ in a tube of bore radius $a$ does not end the tube. It acts like a further piece of bore of length

$$L_\mathrm{h}=t_\mathrm{e}\left(\frac{a}{b}\right)^2,$$

where $t_\mathrm{e}$ is the acoustic length of the hole, about 9 mm in a 4 mm wall. On the D flute $L_\mathrm{h}$ is 30 mm. It does not shrink when the tube is shortened. If holes and wall stay the same, it keeps its share of the wavelength $\lambda$ only if $\pi a^2\propto\lambda$, that is $a\propto f^{-1/2}$. In the full model the exponent is −0.62 to −0.70, mainly because of the membrane. The derivation is in the [paper](paper/paper.pdf), Sec. 6.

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

## Main sources

- X. Luan, S. Wang, G. Scavone, Z. Li, *J. Acoust. Soc. Am.* 157, 3836 (2025), [doi:10.1121/10.0036742](https://doi.org/10.1121/10.0036742): dimensions and measured admittance of an F dizi, membrane model
- P. Dickens, *Flute acoustics*, PhD thesis, University of New South Wales (2007): hole corrections, mouth impedance, air in a played flute
- A. Lefebvre, G. P. Scavone, J. Kergomard, *Acta Acust. united Acust.* 99, 975 (2013), [doi:10.3813/AAA.918676](https://doi.org/10.3813/AAA.918676): coupling of open holes
- M. Bao, L. Bao, Chinese utility model [CN203480822U](https://patents.google.com/patent/CN203480822U/zh) (2014): dimensions of dizi in six keys

All sources, and how each was read, are in [acoustics/SOURCES.md](acoustics/SOURCES.md).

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

The first version of this repository was a pattern customizer for one flute model. It is in the Git history; the customizer on the page replaces it.

## Licence

Code and models: [MIT](LICENSE). Text of the paper: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The characters engraved on the flutes come from Ma Shan Zheng, the page is set in EB Garamond and Noto Serif SC; all three are under the [SIL Open Font License](site/public/fonts-licence.txt). The page cuts the engraving with [Manifold](https://github.com/elalish/manifold) (Apache 2.0).
