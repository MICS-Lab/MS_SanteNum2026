# Rebuild the cohort files, the teacher PDFs and the slides: `make` (or `make data`, ...).
# Needs Python with numpy, pandas, matplotlib and pillow, plus pandoc and xelatex.
#
#   generation/     the scripts that make the clean cohort and corrupt it
#   presentation/   the introductory deck, for the students
#   solutions/      the solutions deck, for the teacher
#   tools/          slide helpers shared by both decks
#   data/           everything the scripts write (not in git, except errors_and_fixes.md)

PYTHON ?= python3
PANDOC ?= pandoc

CLEAN := data/cohort_clean.csv data/family_trees.csv
LEVELS := easy_logic easy hard_logic hard
RAW := $(foreach l,$(LEVELS),data/cohort_raw_$(l).csv data/corruption_log_$(l).csv)
FIGURES := $(foreach f,generation family correlation,presentation/img/$(f).png presentation/img/$(f)_fr.png)
SLIDES := presentation/project_presentation.pptx presentation/project_presentation_fr.pptx
SOLUTION_FIGURES := $(foreach f,weight_height birth_diagnosis diagnosis_treatment treatment_flags \
                      aneurysm_count relative_count sporadic pack_years height_metres \
                      weight_pounds packs_cigarettes proband_chain duplicates,\
                      solutions/img/sol_$(f).png solutions/img/sol_$(f)_fr.png)
SOLUTIONS := solutions/project_solutions.pptx solutions/project_solutions_fr.pptx

.PHONY: all data docs slides
all: data docs slides
data: $(CLEAN) $(RAW)
docs: data/cohort_clean_stats.pdf data/errors_and_fixes.pdf
slides: $(SLIDES) $(SOLUTIONS)

# 1. clean cohort
$(CLEAN) &: generation/make_data_curation.py generation/birth_year_counts.tsv generation/hta_numeric_stats.tsv
	$(PYTHON) generation/make_data_curation.py

# 2. corrupted files for the students (easy_logic, easy, hard_logic, hard), with their answer keys
$(RAW) &: generation/corrupt_data_curation.py data/cohort_clean.csv
	$(PYTHON) generation/corrupt_data_curation.py

# 3. statistics of the clean file vs the exercise text
data/cohort_clean_stats.pdf: generation/stats_data_curation.py data/cohort_clean.csv \
                             generation/birth_year_counts.tsv generation/hta_numeric_stats.tsv
	$(PYTHON) generation/stats_data_curation.py

# 4. teacher document
data/errors_and_fixes.pdf: data/errors_and_fixes.md
	$(PANDOC) $< -o $@ --pdf-engine=xelatex -V mainfont="DejaVu Sans"

# 5. introductory deck: figures (English and French), then the decks
$(FIGURES) &: presentation/make_figures.py tools/slidefig.py data/cohort_clean.csv $(RAW)
	$(PYTHON) presentation/make_figures.py

$(SLIDES): %.pptx: %.md $(FIGURES) tools/fit_pptx.py
	$(PANDOC) $< -o $@ --slide-level=2 --resource-path=$(<D)
	$(PYTHON) tools/fit_pptx.py $@

# 6. solutions decks (English and French): every error, an example, how to detect and fix it
$(SOLUTION_FIGURES) &: solutions/make_solution_figures.py tools/slidefig.py $(RAW) data/cohort_clean.csv
	$(PYTHON) solutions/make_solution_figures.py

$(SOLUTIONS): %.pptx: %.md $(SOLUTION_FIGURES) tools/fit_pptx.py solutions/mark_files.py $(RAW)
	$(PANDOC) $< -o $@ --slide-level=2 --resource-path=$(<D)
	$(PYTHON) tools/fit_pptx.py $@
	$(PYTHON) solutions/mark_files.py $< $@
