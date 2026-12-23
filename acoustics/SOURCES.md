# Sources

Every outside number used in this folder, where it comes from, and how it was read.

Reading depth: **full** = the full text was opened and the value read there. **via** = the value or formula was read in another paper, named in the row; the original was not opened. **page** = a web page, opened, with no stated author method. **snippet** = only seen in a search result; not used as an input.

## 1. Real dizi

| What | Value | Source | Read |
|---|---|---|---|
| One measured F bangdi: bore, all holes, plug | bore 14.4 mm falling to 11.8 mm, holes 8.6 to 9.0 mm across, wall 4 mm, plug 10.6 mm from the embouchure centre, membrane hole at 74.4 mm; full table in `data/luan2025_bangdi_f.json` | [1], Appendix A, Table I | full |
| Its measured admittance peaks, seven fingerings, with and without membrane | `data/luan2025_bangdi_f.json` | [1], Fig. 13, digitised here (about ±1.5 Hz) | full |
| Its measured curves for two fingerings and the authors' model curves | `data/luan2025_curves.json` | [1], Figs. 6, 8, 10, digitised here from the images in the arXiv source | full |
| Air temperature during that measurement | not stated; 20 °C and 40 % humidity are defaults of the authors' model | [1], footnote | full |
| Embouchure length correction | −1.7 mm, chosen by the authors to fit the peaks | [1], sec. III E | full |
| Two back end holes, seen on both sides of the back | their angle is not given; 100 degrees apart is read off the photograph and is an estimate | [1], Fig. 1 | full |
| Bore, outer diameter, every hole position, plug range, for keys C, D, E, F, G, A | `data/patent_cn203480822u.json`, given as ranges 4 to 5 mm wide | [2], description and claims | full |
| Hole sizes, the same for all keys | embouchure 9.5–11 × 8–9.5 mm, membrane 7–9 × 6–8 mm, other holes 8.5–10 × 7–8.5 mm, all oval | [2] | full |
| Hole spacing for D, E, F, G | `data/maker_table_baidu.json`, within about 3 mm of [2] | [3] | page |
| Rule for all keys: holes 1 to 6 at 0.84, 0.74, 0.69, 0.59, 0.51, 0.44 of the distance from embouchure to back holes | compared with the designs in `results/scaling.json`; not used to make them | attributed to the maker Zhou Linsheng on [3] | page |
| C qudi used in a calculation | bore radius 8 mm, membrane hole 90 mm from the embouchure | [4], Fig. 10 caption | full |

[2] is a legal document by instrument makers, not a measurement. Its D-key range for the second front hole is printed as 353–373 mm, where every other range is 4 to 5 mm wide; 353–357 mm is used.

## 2. Fingering and naming

| What | Value | Source | Read |
|---|---|---|---|
| All six closed gives the fifth degree of the key (an F dizi sounds C5) | naming rule | [1], footnote; [4], Table 1 | full |
| First octave, holes from the mouth | 5 ●●●●●●, 6 ●●●●●○, 7 ●●●●○○, 1 ●●●○○○, 2 ●●○○○○, 3 ●○○○○○, 4 ○●●○○○, ♯4 ○○○○○○ | [4], Table 1; [5], chart for "all closed = 5" | full |
| Upper 5 | ○●●●●● | [4]; [5] | full |
| 4 can also be made by half-covering hole 6 | | [5]; [1] sec. I | full |

This answers the question in the plan. Holes a semitone apart near the top of the scale would be about 7 mm apart, so no hole is made for 4. The six holes give 5 6 7 1 2 3 ♯4, where the only semitone, 7 to 1, falls low on the tube and the two holes are 15 to 20 mm apart. The note 4 comes from closing holes 5 and 4 below an open hole 6.

## 3. Membrane

| What | Value | Source | Read |
|---|---|---|---|
| Model: damped mass on a spring in series with the hole | equation | [1] eq. 12, after Tsai's thesis | full / via |
| Mass, damping | 8e-7 kg, 3.5e-3 kg/s | [1] | full |
| Resonance | 4000 Hz fitted in [1]; 2 to 3 kHz usual in [4]. Refitted here to 3300 Hz, see `results/validation.json` | [1], [4] | full |
| Pitch falls when the membrane is free | 20 to 70 cents (measured on [1]); 20 to 60 cents for most notes, and 733→725 Hz and 751→735 Hz on a D qudi, fingering ●○○○○○ [4]. A third group reports less than 5 cents on a G bangdi (Ng et al. 2021, quoted in [1]) | [1], [4] | full / via |

## 4. Acoustic formulas

| What | Source | Read |
|---|---|---|
| Losses in a round tube, Bessel-function form | standard result of Kirchhoff and of Zwikker & Kosten; checked in the tests against the wide-tube and Poiseuille limits | textbook |
| Tone hole as a T-circuit | Keefe (1982), doi:10.1121/1.388248 | via [1] |
| Inner and series corrections of a tone hole | Lefebvre & Scavone (2012), doi:10.1121/1.3685481 | via [1], Appendix B |
| Matching volume of a drilled hole | [1], eq. 11 | full |
| Outer correction for a hole in a cylinder; end correction of a thick-walled pipe | Dalmont, Nederveen & Joly (2001), doi:10.1006/jsvi.2000.3487 | via [1] and [6] |
| Radiation impedance of a flanged pipe | Norris & Sheng (1989) fit | via [6], eqs. 2.24–2.25 |
| Coupling of open holes through the outside air | Lefebvre, Scavone & Kergomard (2013), doi:10.3813/aaa.918676 | via [1] |
| Wall losses as a boundary condition in 3-D | [7], eq. 26b and weak form eq. 31 | full (arXiv version) |

## 5. The player and the air

| What | Value | Source | Read |
|---|---|---|---|
| Mouth impedance of a played flute | flanged pipe of 3.9 mm radius × (2.937 ln m − 11.628), m = MIDI number; fitted to three flutists, checked on a classical flute with two others to about 10 cents | [6], ch. 7, eq. 7.2 | full |
| Lips cover about a quarter of the hole | from photographs of one player | [6], sec. 7.1 | full |
| Earlier constant mouth correction | 6 mm of a 7.8 mm tube | [8], sec. 3.4 | full |
| Temperature in a played flute | T = 30.3 − 7.7 x (°C, x in m) | Coltman (1968) | via [6], sec. 2.2.1 |
| CO2 in the breath | 2.5 %, 12 cents flat | Coltman (1966) | via [6], sec. 2.2.1 |
| Finger pad inside a closed hole | −0.76 b²/a | [6], eq. 4.11, measured with fingers | full |
| Measured outer correction of open holes | `data/dickens2007_hole_outer_correction.json` | [6], Figs. 4.5–4.7, digitised here | full |

## 6. Printing

| What | Value | Source | Read |
|---|---|---|---|
| Accuracy of desktop filament printers | "around ±0.1 mm"; 0.15 to 0.2 mm more realistic for the lab's machines | [9] | page |
| Rough printed bore | a flute printed with 0.254 mm layers needed higher blowing pressure; a finer print did not | [10] | full |

No measured loss of a filament-printed bore was found. The loss multiplier in the uncertainty study is an assumption.

## 7. Looked for and not used

- C.-G. Tsai's thesis (Humboldt University, 2003) could not be downloaded: the repository returned an error. His 2005 paper [4] and the quotations in [1] are used.
- Ng, Tan, Ng & Chen (ICSV27, 2021), impedance of a G dizi: only the abstract and quotations in [1] were seen.
- A table of hole "diameters" 0.84, 0.74, 0.69, 0.59, 0.51, 0.44 cm that circulates online is a misreading: page [3] gives the same six numbers as ratios of hole distance to back-hole distance. It is not used.
- Several Chinese hobby pages refused automated reading and are not cited.

## References

1. X. Luan, S. Wang, G. Scavone, Z. Li, "Acoustic characterization of the resonator in the Chinese transverse flute (dizi)", J. Acoust. Soc. Am. 157(5), 3836–3847 (2025), doi:10.1121/10.0036742. Read as arXiv:2409.04853v2, https://arxiv.org/abs/2409.04853
2. Bao M., Bao L., utility model CN203480822U, "楠竹笛" (2014), https://patents.google.com/patent/CN203480822U/zh
3. Baidu Zhidao, question 2147258805980234028, https://zhidao.baidu.com/question/2147258805980234028.html
4. C.-G. Tsai, W. Auhagen, "中國笛的音準、音域與音色：笛膜的 Duffing 振子模型" (Intonation, tone range and timbre of the Chinese flute), conference paper, Taipei, 10–11 September 2005, https://scholars.lib.ntu.edu.tw/server/api/core/bitstreams/b5a90f8b-85e5-4746-8820-78a0a35ea518/content
5. "6-hole dizi, 5, simplified" fingering chart, https://thelaptop.info/music/articles/dizi-5d4e3b8b914fb25439872f0678ae482f.html
6. P. Dickens, "Flute acoustics: measurement, modelling and design", PhD thesis, University of New South Wales (2007), https://unsworks.unsw.edu.au/server/api/core/bitstreams/a48b3773-a12c-4c46-881e-736958618fd8/content
7. M. Berggren, A. Bernland, D. Noreland, "Acoustic boundary layers as boundary conditions", J. Comput. Phys. 371, 633–650 (2018), doi:10.1016/j.jcp.2018.06.005, arXiv:1801.04177
8. J. Wolfe, J. Smith, J. Tann, N. H. Fletcher, "Acoustic impedance spectra of classical and modern flutes", J. Sound Vib. 243, 127–144 (2001), doi:10.1006/jsvi.2000.3346, https://www.phys.unsw.edu.au/jw/JSV.pdf
9. UAL Creative Computing Institute, Digital Fabrication Lab, "Tolerances", https://wiki.cci.arts.ac.uk/books/digital-fabrication-lab/page/tolerances
10. M. Dabin, T. Narushima, S. Beirne, C. Ritz, K. Grady, "3D modelling and printing of microtonal flutes", Proc. NIME (2016), https://nime.org/proceedings/2016/nime2016_paper0056.pdf
11. G. P. Scavone and others, `acmt` (Matlab toolbox used in [1]), https://github.com/garyscavone/acmt, commit b5958bb of 11 January 2025. Gas constants, wall losses, tone-hole and coupling code read; not run
