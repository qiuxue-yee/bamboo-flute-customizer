# "latexmk" without arguments builds paper.pdf.
@default_files = ('paper.tex');
$pdf_mode = 1;
$aux_dir = 'build';
$out_dir = '.';
$pdflatex = 'pdflatex -interaction=nonstopmode -halt-on-error %O %S';
