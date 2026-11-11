# Rebuild the cohort files, the teacher PDFs and the slides: `make` (or `make data`, ...).
# Needs Python with numpy, pandas, matplotlib and pillow, plus pandoc and xelatex.

PYTHON ?= python3
PANDOC ?= pandoc

CLEAN := data/cohort_clean.csv data/family_trees.csv
LEVELS := easy_logic easy hard_logic hard
RAW := $(foreach l,$(LEVELS),data/cohort_raw_$(l).csv data/corruption_log_$(l).csv)
FIGURES := $(foreach f,generation family correlation,img/$(f).png img/$(f)_fr.png)
SLIDES := project_presentation.pptx project_presentation_fr.pptx
SOLUTION_FIGURES := $(foreach f,weight_height birth_diagnosis diagnosis_treatment treatment_flags \
                      aneurysm_count relative_count sporadic pack_years height_metres \
                      weight_pounds packs_cigarettes proband_chain duplicates,img/sol_$(f).png img/sol_$(f)_fr.png)
SOLUTIONS := project_solutions.pptx project_solutions_fr.pptx

.PHONY: all data docs slides
all: data docs slides
data: $(CLEAN) $(RAW)
docs: data/cohort_clean_stats.pdf data/errors_and_fixes.pdf
slides: $(SLIDES) $(SOLUTIONS)

# 1. clean cohort
$(CLEAN) &: make_data_curation.py birth_year_counts.tsv hta_numeric_stats.tsv
	$(PYTHON) make_data_curation.py

# 2. corrupted files for the students (logic, easy, hard), with their answer keys
$(RAW) &: corrupt_data_curation.py data/cohort_clean.csv
	$(PYTHON) corrupt_data_curation.py

# 3. statistics of the clean file vs the exercise text
data/cohort_clean_stats.pdf: stats_data_curation.py data/cohort_clean.csv birth_year_counts.tsv hta_numeric_stats.tsv
	$(PYTHON) stats_data_curation.py

# 4. teacher document
data/errors_and_fixes.pdf: data/errors_and_fixes.md
	$(PANDOC) $< -o $@ --pdf-engine=xelatex -V mainfont="DejaVu Sans"

# 5. slide figures (English and French), then the decks
$(FIGURES) &: make_figures.py slidefig.py data/cohort_clean.csv $(RAW)
	$(PYTHON) make_figures.py

$(SLIDES): %.pptx: %.md $(FIGURES) fit_pptx.py
	$(PANDOC) $< -o $@ --slide-level=2
	$(PYTHON) fit_pptx.py $@

# 6. the solutions decks (English and French): every error, an example, how to detect and fix it
$(SOLUTION_FIGURES) &: make_solution_figures.py slidefig.py $(RAW) data/cohort_clean.csv
	$(PYTHON) make_solution_figures.py

$(SOLUTIONS): %.pptx: %.md $(SOLUTION_FIGURES) fit_pptx.py mark_files.py $(RAW)
	$(PANDOC) $< -o $@ --slide-level=2
	$(PYTHON) fit_pptx.py $@
	$(PYTHON) mark_files.py $< $@
