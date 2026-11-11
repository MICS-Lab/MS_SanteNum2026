# Regenerating the data, the PDFs and the slides

This folder is self-contained: run `make` in it, with the virtual environment active (`source ../.venv/bin/activate`: numpy, pandas, matplotlib, pillow).
The PDFs and slides also need `pandoc` and `xelatex`.
Everything is seeded, so the outputs are the same on every run.

| Folder | Content |
|---|---|
| `generation/` | the scripts that make the clean cohort and corrupt it, and the published statistics they follow |
| `presentation/` | the introductory deck, for the students, its figures and their script |
| `solutions/` | the solutions deck, for the teacher, its plots and their scripts |
| `tools/` | slide helpers shared by both decks: `slidefig.py` (figure style) and `fit_pptx.py` (autofit) |
| `data/` | everything the scripts write; not in git, except `errors_and_fixes.md` |
| `data_curation_guide.ipynb` | the guide notebook for the students |

```bash
make          # everything below; make only redoes what is out of date
make data     # data/cohort_clean.csv, data/family_trees.csv, then the corrupted files
make docs     # data/cohort_clean_stats.pdf and data/errors_and_fixes.pdf
make slides   # presentation/ and solutions/: figures, then the English and French decks
make -B ...   # rebuild even if up to date
```

`make PYTHON=../.venv/bin/python` works without activating the environment.

The steps, as the Makefile runs them (each reads the output of the previous one):

1. `generation/make_data_curation.py`: clean cohort -> `data/cohort_clean.csv`, `data/family_trees.csv`.
2. `generation/corrupt_data_curation.py`: corrupted files for the students, with their answer keys:
   `data/cohort_raw_easy_logic.csv` + `corruption_log_easy_logic.csv` (4 logical errors only),
   `data/cohort_raw_easy.csv` + `corruption_log_easy.csv` (6 parsing + 4 logical errors),
   `data/cohort_raw_hard_logic.csv` + `corruption_log_hard_logic.csv` (every logical error),
   `data/cohort_raw_hard.csv` + `corruption_log_hard.csv` (every error).
3. `generation/stats_data_curation.py`: statistics of the clean file vs the exercise text -> `data/cohort_clean_stats.pdf`.
4. pandoc: teacher document `data/errors_and_fixes.md` -> `data/errors_and_fixes.pdf`.
5. `presentation/make_figures.py` (with `tools/slidefig.py`): slide figures, in English and French -> `presentation/img/`; then pandoc and `tools/fit_pptx.py` build the decks.
6. `solutions/make_solution_figures.py`: the plots of the solutions -> `solutions/img/`; then pandoc, `tools/fit_pptx.py` and `solutions/mark_files.py` build the decks.

## Options

- `make_data_curation.py --all-relatives`: also writes relatives 4 to 15 of the first degree and the second-degree count and relatives (119 columns instead of 91).
  Steps 2 and 3 adapt to whichever layout they find.
- Each script takes an optional directory (`make_data_curation.py OUTDIR`, `corrupt_data_curation.py DATADIR`).
  `stats_data_curation.py` takes a CSV file and writes `<name>_stats.pdf` next to it, e.g. on a student's cleaned file:
  `python generation/stats_data_curation.py cleaned.csv`.

The counts in `data/errors_and_fixes.md` are for the default seeds and layout.
Update them by hand from the summary printed by step 2 (`make -B data`) if you change either.

## Guide notebook

`data_curation_guide.ipynb` walks the students through `data/cohort_raw_easy.csv`: three plots that break on the parsing errors, fill-in-the-blank fixes, then the same plots showing the logical errors.
The notebook is written for the easy file's errors: update them if you change `PARSING` or `LOGIC` in `generation/corrupt_data_curation.py`.

## Introductory slide

`presentation/project_presentation.md` has four slides, with speaker notes: how the data was made (overview, family trees, links between variables) and the students' task.
`project_presentation_fr.md` is the same deck in French, with the French figures (`presentation/img/*_fr.png`).
`make slides` rebuilds the figures, then both decks.

## Solutions deck

`solutions/project_solutions.md` (for the teacher) goes through every error: for each format error a description, examples and the fix; for each logical error a description, an example, how to detect it and how to fix it, next to a plot.
Its plots come from `make_solution_figures.py` (`solutions/img/sol_*.png`): the logical errors are drawn from `cohort_raw_hard_logic.csv`, with the rows of its log in red.
`project_solutions_fr.md` is the same deck in French, with the French plots (`solutions/img/sol_*_fr.png`).
The examples quote patients of the default seeds: update them by hand if you change the seeds.
Each heading names its errors (`{errors="date_iso"}`): `mark_files.py` reads the corruption logs and puts a dot, top right, for each file that has the error (green `easy_logic`, blue `easy`, orange `hard_logic`, red `hard`).
`make slides` rebuilds both with the other decks.
