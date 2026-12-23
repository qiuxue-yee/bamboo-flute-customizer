# Paper

| File | Content |
|---|---|
| `paper.pdf` | *Intonation and Geometric Scaling in the Chinese Transverse Flute (Dizi): A Transmission-Matrix Study*, 8 pages |
| `refs.bib` | References, with a note on which text of each was read |
| `numbers_tex.py`, `numbers.tex` | Every computed number in the text, read from `../acoustics/results` |
| `figures.py`, `figures/` | The figures at printed size, drawn with the code and results of `../acoustics` |

All results are computed. Nothing was measured for this paper.

## Build

```sh
latexmk
```

Run it in this folder. It builds `paper.pdf` with pdfLaTeX; no other program is needed. TeX Live 2026 was used (`C:\texlive\2026\bin\windows` must be on the `PATH` on Windows). All fonts come with TeX Live.

## After a change in `../acoustics/results`

With the Python environment described in [../acoustics/README.md](../acoustics/README.md) (`bin/python` in place of `Scripts/python` on Linux and macOS):

```sh
python numbers_tex.py
../acoustics/.venv/Scripts/python figures.py
latexmk
../acoustics/.venv/Scripts/python -m pytest
```

The tests take a few seconds. They fail if `numbers.tex`, the figures or the PDF do not belong to the current results, if a result is typed into the text by hand, or if a printed equation or constant differs from the code.

## Licence

Text and figures of the paper: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code in this folder: [MIT](../LICENSE).
