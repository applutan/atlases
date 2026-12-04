# Makefile for An Atlas of Composition Mosaics (Z_1..Z_9 + Uniform Z_12)

MAIN = allmosatlas
PDF = allmosatlas.pdf
PLATES = plates/plates_z1_z8.pdf plates/plates_z9.pdf plates/plates_z12_uniform.pdf

.PHONY: all plates pdf clean distclean

all: $(PDF)

plates: $(PLATES)

plates/plates_z1_z8.pdf: plates/plates_z1_z8.tex
	cd plates && pdflatex -interaction=batchmode plates_z1_z8.tex

plates/plates_z9.pdf: plates/plates_z9.tex
	cd plates && pdflatex -interaction=batchmode plates_z9.tex

plates/plates_z12_uniform.pdf: plates/plates_z12_uniform.tex
	cd plates && pdflatex -interaction=batchmode plates_z12_uniform.tex

$(PDF): $(MAIN).tex $(PLATES) sec/*.tex gen/*.tex
	latexmk -pdf -interaction=nonstopmode $(MAIN).tex
	@echo "✓ Successfully compiled $(PDF)"

clean:
	rm -f $(MAIN).aux $(MAIN).log $(MAIN).out $(MAIN).toc $(MAIN).bbl $(MAIN).blg $(MAIN).fls $(MAIN).fdb_latexmk $(MAIN).lot
	cd plates && rm -f *.aux *.log *.out

distclean: clean
	rm -f $(PDF) $(PLATES)
