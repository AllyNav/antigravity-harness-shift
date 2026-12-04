RUN ?= gemini_codex

.PHONY: pdf sync-results clean

pdf: main.tex references.bib results/table_ablation.tex
	pdflatex -interaction=nonstopmode main.tex
	bibtex main
	pdflatex -interaction=nonstopmode main.tex
	pdflatex -interaction=nonstopmode main.tex

sync-results:
	@if [ ! -f "../eval_results/$(RUN)/table_ablation.tex" ]; then \
		echo "Missing ../eval_results/$(RUN)/table_ablation.tex. Run eval/colab_eval.ipynb or eval.run_benchmark first."; \
		exit 1; \
	fi
	cp "../eval_results/$(RUN)/table_ablation.tex" results/table_ablation.tex
	@if [ -f "../eval_results/$(RUN)/fig_ablation.pdf" ]; then \
		cp "../eval_results/$(RUN)/fig_ablation.pdf" results/fig_ablation.pdf; \
	fi
	@echo "Synced results from ../eval_results/$(RUN) into paper/results/"

clean:
	rm -f main.aux main.bbl main.blg main.log main.out main.pdf
