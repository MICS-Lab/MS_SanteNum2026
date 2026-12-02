# Rebuild the data, the slide figures, the decks and the French twins of DataContinued.
# The figures need numpy, matplotlib, pillow, nibabel and pydicom: run with the
# project's environment, for example `make PYTHON=../.venv/bin/python figures`.
#
#   ai_usage/   imaging/   regex/   sql/   sacha/   one folder per part, in any order
#   scripts/    data generators, figure scripts, the pptx post-processing, the translation

PYTHON ?= python3
PANDOC ?= pandoc

SLIDE_SOURCES := $(wildcard */slides*.md)
SLIDE_TARGETS := $(SLIDE_SOURCES:.md=.pptx)

# imaging: two public datasets, downloaded (not in git, about 63 MB)
IMAGING_DATA := imaging/data/sub-013_angio.nii.gz imaging/data/sub-013_aneurysm_mask.nii.gz \
                imaging/data/LIDC-IDRI-0001.zip
IMAGING_STEMS := three_planes dicom_hierarchy dicom_vs_nifti slice_order affine windowing mip overlay
IMAGING_FIGURES := $(foreach f,$(IMAGING_STEMS),imaging/img/$(f).png)
# imaging/img/niivue.png and imaging/img/slicer.png are screenshots, committed, not
# generated here: imaging/img/CREDITS.md says where they come from

# regex: synthetic clinical notes, seeded (committed, the notebook downloads them)
REGEX_DATA := regex/data/notes.csv
REGEX_FIGURES := $(foreach f,anatomy greedy_lazy,regex/img/$(f).png)

# sql: the seven SQLite files are copied from the EDS workshop dataset, not generated
SQL_FIGURES := $(foreach f,sources flat_table split_tables keys query_order joins_inner_full joins_right_left group_by,sql/img/$(f).png)

.PHONY: data figures slides fr translation-status clean-slides clean-fr clean-figures
data: $(IMAGING_DATA) $(REGEX_DATA)
figures: $(IMAGING_FIGURES) $(REGEX_FIGURES) $(SQL_FIGURES)
slides: $(SLIDE_TARGETS)

$(IMAGING_DATA) &: scripts/get_imaging_data.py
	$(PYTHON) scripts/get_imaging_data.py imaging/data

$(REGEX_DATA): scripts/make_regex_data.py
	$(PYTHON) scripts/make_regex_data.py regex/data

$(IMAGING_FIGURES) &: scripts/make_figures_imaging.py scripts/slidefig.py $(IMAGING_DATA)
	$(PYTHON) scripts/make_figures_imaging.py imaging/img

$(REGEX_FIGURES) &: scripts/make_figures_regex.py scripts/slidefig.py
	$(PYTHON) scripts/make_figures_regex.py regex/img

$(SQL_FIGURES) &: scripts/make_figures_sql.py scripts/slidefig.py
	$(PYTHON) scripts/make_figures_sql.py sql/img

imaging/slides.pptx imaging/slides-fr.pptx: $(IMAGING_FIGURES) imaging/img/niivue.png imaging/img/slicer.png
regex/slides.pptx regex/slides-fr.pptx: $(REGEX_FIGURES)
sql/slides.pptx sql/slides-fr.pptx: $(SQL_FIGURES)

%.pptx: %.md scripts/fit_pptx.py
	$(PANDOC) $< -o $@ --slide-level=2 --resource-path=$(dir $<)
	$(PYTHON) scripts/fit_pptx.py $@

# translate the prose that changed, then rewrite every *-fr.ipynb and slides-fr.md;
# `make fr slides` then turns every slides-fr.md into its own deck.
# `$(PYTHON) scripts/translate_fr.py --engine none` rebuilds from translations/fr.json only.
fr:
	$(PYTHON) scripts/translate_fr.py

translation-status:
	$(PYTHON) scripts/translate_fr.py --status

clean-slides:
	rm -f $(SLIDE_TARGETS)

clean-fr:
	rm -f */*-fr.ipynb */slides-fr.md */slides-fr.pptx

clean-figures:
	rm -f $(IMAGING_FIGURES) $(REGEX_FIGURES) $(SQL_FIGURES)
