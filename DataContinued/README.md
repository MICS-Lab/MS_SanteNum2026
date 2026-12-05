# Data, continued

## Content

### 3D Imaging

- Slides: [md](imaging/slides.md), [pptx](imaging/slides.pptx), fr: [md](imaging/slides-fr.md), [pptx](imaging/slides-fr.pptx)
- Notebook: [exercises](imaging/imaging.ipynb), [solutions](imaging/imaging-solutions.ipynb), fr: [exercices](imaging/imaging-fr.ipynb), [corrigé](imaging/imaging-solutions-fr.ipynb)

Two public datasets, downloaded by the first cell of the notebook (about 63 MB, into
`imaging/data/`, not in git):

- **DICOM**: the chest CT `LIDC-IDRI-0001` (The Cancer Imaging Archive, LIDC-IDRI, CC BY 3.0), 133 slices.
- **NIfTI**: subject `sub-013` of the Lausanne TOF-MRA aneurysm cohort (OpenNeuro `ds003949`, CC0): a brain angiography of 350 x 448 x 144 voxels and the mask of its aneurysm.

The students need `nibabel`, `pydicom` and `dcm2niix` (`uv add nibabel pydicom dcm2niix`),
the **NiiVue** extension of VS Code, and optionally **3D Slicer** (slicer.org).

### Regular expressions

- Slides: [md](regex/slides.md), [pptx](regex/slides.pptx), fr: [md](regex/slides-fr.md), [pptx](regex/slides-fr.pptx)
- Notebook: [exercises](regex/regex.ipynb), [solutions](regex/regex-solutions.ipynb), fr: [exercices](regex/regex-fr.ipynb), [corrigé](regex/regex-solutions-fr.ipynb)

The data, [regex/data/notes.csv](regex/data/notes.csv), is 300 synthetic French clinical
notes written by `scripts/make_regex_data.py` (seeded): no real patient.

### SQL

- Slides: [md](sql/slides.md), [pptx](sql/slides.pptx), fr: [md](sql/slides-fr.md), [pptx](sql/slides-fr.pptx)
- Notebook: [exercises](sql/sql.ipynb), [solutions](sql/sql-solutions.ipynb), fr: [exercices](sql/sql-fr.ipynb), [corrigé](sql/sql-solutions-fr.ipynb)

The students work in **DBeaver** (dbeaver.io, Community edition) on the seven SQLite
files of [sql/data/](sql/data/), the synthetic hospital data warehouse of the EDS
workshop (one file per hospital program). The first cell of the notebook downloads the
files if they are missing and prints the `ATTACH` lines to paste in DBeaver.

The notebook is only where they hand in. Under each of the 20 questions there are two
cells: a Markdown cell for the number (after **Answer:**) and an SQL cell for the query,
copied from DBeaver. The SQL cells are VS Code code cells whose language is set to SQL:
they are not run in the notebook, and nothing checks the answers there. The reference
numbers and queries are in the solutions notebook.


## Building

Run `make` from this folder, with the project's Python (the figures need nibabel and pydicom):

```bash
make PYTHON=../.venv/bin/python data      # download the images, write the notes
make PYTHON=../.venv/bin/python figures   # the slide illustrations
make PYTHON=../.venv/bin/python slides    # every slides*.md -> .pptx (pandoc + fit_pptx.py)
make PYTHON=../.venv/bin/python fr        # the French twins, then `make slides` again
```

The French works as in `Programming01` (see its [BUILDME.md](../Programming01/BUILDME.md)):
the English files are the source, the translations live in
[translations/fr.json](translations/fr.json), and that file is where the French is
corrected. `translations/fixups.fr.json` holds the corrections the engine needs every
time (SQL keywords, DBeaver, *coupe* for a slice, *motif* for a pattern).

The notebooks were generated once from a single description per notebook, so the
exercise and the solutions hold the same Markdown; keep them in step when you edit one.
