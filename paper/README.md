# Senior design paper

`main.tex` is the LaTeX source, `references.bib` contains the citations, and
`main.pdf` is the compiled 29-page paper. Figures are drawn in the LaTeX source
with TikZ, so separate image files are not required.

To rebuild from this folder, use a LaTeX installation with BibTeX, TikZ, and
the standard packages named in `main.tex`. For example, `latexmk -pdf main.tex`
or `tectonic main.tex`. Compile twice if references or the table of contents
have not updated on the first pass.

Review the wording, references, and AI-assistance statement before submission.
The original dataset CSV files are downloaded separately and excluded from Git.
