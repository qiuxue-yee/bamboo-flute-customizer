The formulas of the page as SVG, set in the page's typeface. After a change in `equations.tex`, in this folder with TeX Live on the path:

```sh
latex equations.tex
dvisvgm --no-fonts --exact-bbox --page=1- --output=eq%p.svg equations.dvi
```

Then delete the other files that LaTeX made, and adjust the widths in `site/index.html` and `site/zh/index.html` if a formula became wider.
