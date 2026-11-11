---
title: "Cohort cleaning exercise: errors and fixes"
geometry: margin=1.6cm
fontsize: 10pt
---

`corrupt_data_curation.py` turns `data/cohort_clean.csv` into the four files the
students clean, one per level: `easy_logic`, `easy`, `hard_logic` and `hard`, written
to `data/cohort_raw_<level>.csv`. Every error can be fixed from the raw file alone, using a
format rule, a domain mapping or another column of the file. Nothing is deleted:
there are no missing values and no file-level problems (encoding, separators,
quoting). Each `data/corruption_log_<level>.csv` lists every corrupted cell of its
file with its clean value.

The counts below are for the default seeds: 4051 patients, 4102 rows in the hard
file. Each cell holds at most one error, except for stray whitespace.

By default the relatives follow the ICAN export: `Nb apparentés atteints (1er degré)`
and `Apparenté atteint 1` to `3 (1er degré)`, nothing on the second degree.
`make_data_curation.py --all-relatives` adds `Apparenté atteint 4` to `15 (1er degré)`,
`Nb apparentés atteints (2ème degré ou plus)` and its 15 relative columns; only then
are relatives moved to the wrong degree's columns.

# Four levels of difficulty

| File | Errors | Rows |
|-------------------------|--------------------------------------------|----:|
| `cohort_raw_easy_logic.csv` | 4 logical errors only: weight and height swapped (48), birth and diagnosis dates swapped (27), pack-years computed with cigarettes (42), exact duplicate rows (28) | 4079 |
| `cohort_raw_easy.csv` | the 4 logical errors of `easy_logic`: weight and height swapped (48), birth and diagnosis dates swapped (27), pack-years computed with cigarettes (42), exact duplicate rows (30); and 6 parsing errors: ISO date (183), decimal comma (339), unit written in the cell (275), Oui/Non spelling (470), sex spelling (193), leading zeros lost (344) | 4081 |
| `cohort_raw_hard_logic.csv` | 9 logical errors only: the 4 of `easy_logic`, with weight and height swapped (48), birth and diagnosis dates swapped (27), pack-years computed with cigarettes (40), exact duplicate rows (30); and diagnosis and treatment dates swapped (25), treatment flags contradicted (59), aneurysm count too low (16), relative count too low (67), sporadic flag contradicted (38) | 4081 |
| `cohort_raw_hard.csv` | all the errors below | 4102 |

The tables below give the counts of `cohort_raw_hard.csv`.

# Facts the students need

- Data extraction date: 31/12/2023. Every patient is at least 16 at diagnosis or
  inclusion, and was born on or after 01/01/1900.
- Nobody smokes before 18. A pack holds 20 cigarettes. Pack-years = packs a day x
  years of smoking. Nobody smokes more than 5 packs a day.
- The declared number of affected relatives is never lower than the number listed.
  It can be higher: only three first-degree relatives fit in the default columns.
  `nb d anevrismes` is never lower than the number of `AIC X` blocks filled in.
- First-degree relatives are père, mère, fils, fille, frère and sœur. Every other
  kinship belongs in the "2ème degré ou plus" columns.
- A patient is sporadic (`oui`) if and only if they have no affected relative and
  nobody else in the file has the same proband. In the default layout, a `non`
  without any visible relative is possible (second-degree relatives are not shown),
  so only an `oui` contradicted by a first-degree relative or a family can be fixed.
- `AIC X Traité` and `AIC X TTT 1 (Oui/Non)` are always equal, and the treatment date
  is filled in exactly when they are `Oui`.

# Errors within a column

| Error | Rows | Example | Fix |
|---|--:|---|---|
| Date separator | 238 | `24 09 2019`, `24-09-2019`, `24.09.2019` | parse `-`, `.` and spaces as `/` |
| ISO date | 182 | `1978-07-27` | parse AAAA-MM-JJ |
| Excel serial number | 117 | `44289` | days since 30/12/1899 |
| French month name | 115 | `27 décembre 1964` | map the month names |
| Month and day swapped | 59 | `12/28/1998` | second number > 12: it is the day |
| Two-digit year | 132 | `10/02/82` | keep the century that agrees with the row's other dates |
| Decimal comma | 346 | `0,75` | replace `,` with `.` |
| Unit written in the cell | 269 | `3.9 mm`, `65kg`, `1 p/j` | keep the number |
| Approximate value | 39 | `environ 68`, `~68`, `env. 68` | keep the number |
| Height in metres | 40 | `1.69` | height < 3: multiply by 100 |
| Weight in pounds | 23 | `187.4 lbs` | divide by 2.20462 and round |
| Cigarettes instead of packs | 34 | `25` packs a day | above 5: divide by 20 (pack-years confirms it) |
| Oui/Non spelling | 464 | `OUI`, `ouI`, `o ui`, `O`, `yes`, `1`, `nion`, `N`, `0` | map to oui/non |
| Sex spelling | 196 | `f`, `Femme`, `féminin`, `H`, `Homme`, `masculin` | map to F/M; **H means homme** |
| HTA spelling | 187 | `HTA ttt`, `HTA sans traitement`, `HTAG`, `pas d'HTA` | map to the four categories |
| Artery synonym | 272 | `sylvienne`, `MCA`, `carotide interne` | map to the reference names below |
| Kinship spelling | 80 | `pere`, `SOEUR`, `gd-mère`, `oncle pat.` | lower-case, add the accents back, expand the abbreviations |
| Leading zeros lost (Excel) | 327 | `9963` | pad the ID to 5 digits |
| Letter instead of a digit | 57 | `4456Z`, `8344I` | O→0, l/I→1, S→5, B→8, Z→2 |
| Stray whitespace | 302 | `"ACI  "`, non-breaking spaces | strip, collapse repeated spaces |

# Errors across columns and rows

| Error | Rows | Example | Fix |
|---|--:|---|---|
| Weight and height swapped | 48 | poids 157, taille 67 | poids > taille: swap them |
| Birth and diagnosis dates swapped | 27 | born after being diagnosed | swap the two dates |
| Diagnosis and AIC 1 treatment dates swapped | 25 | treated before being diagnosed | swap the two dates |
| Treatment flags contradict each other | 59 | Traité `Non`, TTT 1 `Oui`, date filled in | majority of Traité, TTT 1 and "date filled in" |
| Aneurysm count too low | 16 | `nb d anevrismes` 1, two AIC blocks | count the AIC blocks filled in |
| Relative count too low | 67 | count 0, one relative listed | count the relatives listed |
| Relative in the wrong degree's columns | 0 (*) | `grand-père maternel` in the 1st-degree columns | move it to the other degree's columns |
| Sporadic flag contradicted | 38 | `oui` but relatives listed | recompute it from the rule above |
| Proband chain | 27 | A points to B, and B points to the proband | follow the pointers to a patient who is their own proband |
| Pack-years computed with cigarettes | 40 | 0.5 packs x 5 years, written as 50 | recompute packs x years |
| Exact duplicate rows | 31 | same row twice | drop duplicates |
| Duplicates that differ only in format | 20 | same row with an ISO date | fix the formats first, then drop duplicates |

(*) only with `--all-relatives`: about 35 rows.

## Reference values

- **HTA**: `HTA traitée` (tt, ttt, sous traitement), `HTA non traitée` (non tt, non ttt,
  sans traitement), `HTA gravidique` (HTAG, grav., de grossesse), `Non` (pas d'HTA, N).
- **Arteries**:
  - `ACM`: sylvienne, MCA, cérébrale moyenne
  - `AComA`: ACoA, Acom, communicante antérieure
  - `ACI`: carotide interne, ICA, carotide
  - `AComP`: PComA, communicante postérieure
  - `Tronc basilaire`: TB, BA, basilaire
  - `ACA`: cérébrale antérieure, péricalleuse
  - `PICA`: AICP, cérébelleuse postéro-inférieure
  - `Vertébrale`: AV
- **Abbreviations**: `pat.` / `mat.` stand for paternel(le) / maternel(le), and `gd-`
  for `grand-`.

# Suggested cleaning order

1. Strip whitespace, normalise the spellings, the identifiers, the numbers and the
   dates. Leave two-digit years for last.
2. Repair the swaps (weight/height, dates), then the two-digit years, using the
   repaired dates of the same row.
3. Repair what can be recomputed: units, pack-years, counts, treatment flags,
   relatives in the wrong degree, proband chains, and the sporadic flag last.
4. Drop duplicate rows.

A cleaning that follows these rules gives back `cohort_clean.csv` exactly. The only
thing it cannot restore is the order of the relatives inside a list, which carries no
information.
