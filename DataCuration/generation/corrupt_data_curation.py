#!/usr/bin/env python3
"""Corrupt the clean cohort into the raw file the students have to clean.

Reads data/cohort_clean.csv (from make_data_curation.py) and writes, for each
level of difficulty in LEVELS:

- cohort_raw_<level>.csv: the same cohort with errors injected,
- corruption_log_<level>.csv: one line per corrupted cell, with its clean and raw
  values, which is the answer key.

The levels: "logic" only has four logical errors (LOGIC below), "easy" adds six
typical parsing errors (PARSING), "hard" has every error of ERRORS.

Every injected error can be fixed from the raw file alone, with a format rule, a
domain mapping (sylvienne = ACM, H = homme...) or a redundant column (pack-years,
the relatives listed, the dates of the same row...). Errors that destroy the
information, and missing values or file-level problems, are deliberately absent.

Two kinds of errors are injected, the cross-column ones first so that the
evidence needed to fix them is never corrupted by another error:

- logical errors across columns or rows: weight and height swapped, dates swapped,
  flags contradicting the rest of the row, counts lower than what is listed,
  relatives in the wrong degree columns, proband chains, duplicate rows;
- errors within a column: date and number formats, units, Yes/No spellings, kinship
  spellings, medical synonyms, mangled identifiers, stray whitespace.

The fix rules, error by error, are in ERRORS below.

Usage: corrupt_data_curation.py [datadir]      (default: DataCuration/data)
"""

from __future__ import annotations

import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

EXTRACTION = date(2023, 12, 31)  # as in make_data_curation.py
EARLIEST_BIRTH = date(1900, 1, 1)
MIN_AGE = 16
EXCEL_EPOCH = date(1899, 12, 30)

# error -> (share of the eligible cells, rows or families, how to fix it)
ERRORS = {
    # across columns and rows
    "weight_height_swap": (0.01, "poids > taille: swap them back"),
    "birth_diagnosis_swap": (0.008, "born after the diagnosis: swap the two dates"),
    "diagnosis_treatment_swap": (
        0.01,
        "treated before the diagnosis: swap the two dates",
    ),
    "treatment_flag_contradiction": (
        0.01,
        "Traité, TTT 1 and the treatment date disagree: majority vote",
    ),
    "aneurysm_count_too_low": (
        0.02,
        "fewer aneurysms than AIC blocks described: count the blocks",
    ),
    "relative_count_too_low": (
        0.05,
        "fewer relatives than listed: count the listed relatives",
    ),
    "relative_wrong_degree": (
        0.04,
        "kinship of the other degree: move it to the right columns",
    ),
    "sporadic_flag_contradiction": (
        0.03,
        "sporadique = oui iff no affected relative and alone in the family",
    ),
    "proband_chain": (0.15, "proband who is not their own proband: follow the chain"),
    "pack_years_inconsistent": (0.015, "recompute paquets/an = paquets/jour x années"),
    "duplicate_exact": (0.005, "drop exact duplicates"),
    "duplicate_reformatted": (0.005, "drop rows identical once formats are fixed"),
    # within a column
    "packs_as_cigarettes": (
        0.015,
        "cigarettes instead of packs: /20, check with paquets/an",
    ),
    "height_in_metres": (0.01, "height below 3: metres, x100"),
    "weight_in_pounds": (0.005, "unit lbs written: /2.20462"),
    "two_digit_year": (
        0.01,
        "the other century contradicts the other dates of the row",
    ),
    "date_separator": (0.02, "- . or space instead of /"),
    "date_iso": (0.015, "AAAA-MM-JJ"),
    "date_excel_serial": (0.01, "days since 30/12/1899"),
    "date_month_name": (0.01, "French month name"),
    "date_month_day_swap": (0.01, "MM/JJ/AAAA, detectable since the day is above 12"),
    "decimal_comma": (0.02, "comma decimal separator"),
    "number_unit": (0.01, "unit written in the cell"),
    "number_approx": (0.005, "~, env., environ before the number"),
    "yes_no_variant": (0.015, "spelling of oui/non"),
    "sex_variant": (0.05, "spelling of F/M (H is homme)"),
    "hta_variant": (0.05, "spelling of the HTA status"),
    "location_synonym": (0.05, "other name of the artery"),
    "kinship_variant": (0.05, "spelling of the kinship"),
    "id_leading_zero": (0.5, "Excel dropped the leading zeros: pad to 5 digits"),
    "id_lookalike": (0.01, "letter instead of a lookalike digit (O, l, S, B, Z)"),
    "whitespace": (0.003, "leading, trailing, doubled or non-breaking spaces"),
}

LOGIC = {
    "weight_height_swap",
    "birth_diagnosis_swap",
    "pack_years_inconsistent",
    "duplicate_exact",
}
FULL_LOGIC = {
    "weight_height_swap",
    "birth_diagnosis_swap",
    "pack_years_inconsistent",
    "diagnosis_treatment_swap",
    "treatment_flag_contradiction",
    "aneurysm_count_too_low",
    "relative_count_too_low",
    "relative_wrong_degree",
    "sporadic_flag_contradiction",
    "duplicate_exact",
}
PARSING = {
    "date_iso",
    "decimal_comma",
    "number_unit",
    "yes_no_variant",
    "sex_variant",
    "id_leading_zero",
}
LEVELS = {  # level -> errors injected, None for all of them
    "easy_logic": LOGIC,
    "easy": PARSING | LOGIC,
    "hard_logic": FULL_LOGIC,
    "hard": None,
}

UNITS = {
    "poids (kg)": ["kg", " kg", "kgs", " Kg"],
    "taille (cm)": ["cm", " cm", " CM"],
    "quantite alcool par semaine (g)": ["g", " g", " g/sem"],
    "nb de paquets/jour": [" paquet", " p/j", " paq/j"],
    "duree en annees": [" ans", "ans", " années"],
    "nb de paquets/an": [" PA", " pa"],
}
MM = [" mm", "mm"]  # the AIC X Grand axe mm columns
MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
YES_NO = {
    "oui": ["Oui", "OUI", "oui", "ouI", "O", "o", "o ui", "ouii", "yes", "1"],
    "non": ["Non", "NON", "non", "nOn", "N", "n", "nion", "nnon", "no", "0"],
}
SEX = {
    "F": ["f", "Femme", "femme", "féminin", "Fem"],
    "M": ["m", "Homme", "H", "h", "masculin"],
}
HTA = {
    "HTA traitée": [
        "HTA tt",
        "HTA ttt",
        "hta traitee",
        "HTA sous traitement",
        "HTA TRAITEE",
    ],
    "HTA non traitée": [
        "HTA non tt",
        "HTA non ttt",
        "hta non traitee",
        "HTA sans traitement",
    ],
    "HTA gravidique": ["HTAG", "HTA grav.", "hta gravidique", "HTA de grossesse"],
    "Non": ["non", "NON", "pas d'HTA", "Pas d'HTA", "N"],
}
LOCATIONS = {
    "ACM": ["sylvienne", "MCA", "acm", "cérébrale moyenne"],
    "AComA": ["ACoA", "Acom", "communicante antérieure", "acoma"],
    "ACI": ["carotide interne", "ICA", "aci", "carotide"],
    "AComP": ["PComA", "communicante postérieure", "Acomp"],
    "Tronc basilaire": ["TB", "basilaire", "BA", "tronc basilaire"],
    "ACA": ["cérébrale antérieure", "péricalleuse", "aca"],
    "PICA": ["AICP", "cérébelleuse postéro-inférieure", "pica"],
    "Vertébrale": ["vertébrale", "AV", "vertebrale"],
}
LOOKALIKE = {"0": "Oo", "1": "lI", "5": "S", "8": "B", "2": "Z"}
FIRST = "(1er degré)"
SECOND = "(2ème degré ou plus)"
SIDES = {
    "paternel": "pat.",
    "paternelle": "pat.",
    "maternel": "mat.",
    "maternelle": "mat.",
}


def parse(s: str) -> date:
    return datetime.strptime(s, "%d/%m/%Y").date()


def shift_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 February
        return d.replace(year=d.year + n, day=28)


def strip_accents(s: str) -> str:
    s = s.replace("œ", "oe")
    return "".join(
        c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
    )


class Corruptor:
    def __init__(
        self,
        clean: pd.DataFrame,
        rng: np.random.Generator,
        errors: set[str] | None = None,
    ) -> None:
        self.rates = {
            e: rate if errors is None or e in errors else 0.0
            for e, (rate, _) in ERRORS.items()
        }
        self.clean = clean
        self.df = clean.copy()
        self.rng = rng
        self.touched: set[tuple[int, str]] = set()  # one error per cell
        self.evidence: set[tuple[int, str]] = set()  # cells another fix relies on
        self.log: list[dict] = []
        self.columns = list(clean.columns)
        self.dates = [
            c
            for c in self.columns
            if c.startswith("date ") or c.endswith("date de TTT")
        ]
        self.blocks = sorted(
            {int(c.split()[1]) for c in self.columns if c.startswith("AIC ")}
        )
        self.kin1 = [
            c for c in self.columns if c.startswith("Apparenté") and c.endswith(FIRST)
        ]
        self.kin2 = [
            c for c in self.columns if c.startswith("Apparenté") and c.endswith(SECOND)
        ]

    # ------------------------------------------------------------ plumbing

    def chosen(self, error: str, n: int) -> np.ndarray:
        return self.rng.random(n) < self.rates[error]

    def free(self, i: int, *cols: str) -> bool:
        return all(
            (i, c) not in self.touched and (i, c) not in self.evidence for c in cols
        )

    def put(self, i: int, col: str, value: str, error: str) -> None:
        self.log.append(
            {
                "index": i,
                "PATIENT": self.clean.at[i, "PATIENT"]
                if i in self.clean.index
                else None,
                "column": col,
                "error": error,
                "clean_value": self.clean.at[i, col]
                if i in self.clean.index
                else self.df.at[i, col],
                "raw_value": value,
            }
        )
        self.df.at[i, col] = value
        self.touched.add((i, col))

    def keep(self, i: int, *cols: str) -> None:
        """Protect the cells a fix relies on from any other error."""
        self.evidence.update((i, c) for c in cols)

    def cells(self, error: str, cols: list[str], ok=lambda i, c, v: True):
        """Free, non-empty cells drawn for this error."""
        for col in cols:
            values = self.df[col]
            for i in values.index[self.chosen(error, len(values))]:
                if values[i] != "" and self.free(i, col) and ok(i, col, values[i]):
                    yield i, col, values[i]

    def pick(self, options: list[str], avoid: str = "") -> str:
        options = [o for o in options if o != avoid]
        return options[self.rng.integers(len(options))]

    # ------------------------------------------------------------ across columns

    def weight_height_swap(self) -> None:
        w, h = self.df["poids (kg)"].astype(int), self.df["taille (cm)"].astype(int)
        for i in w.index[self.chosen("weight_height_swap", len(w)) & ((h - w) >= 30)]:
            self.put(
                i, "poids (kg)", self.clean.at[i, "taille (cm)"], "weight_height_swap"
            )
            self.put(
                i, "taille (cm)", self.clean.at[i, "poids (kg)"], "weight_height_swap"
            )

    def swap_dates(self, error: str, first: str, second: str) -> None:
        a, b = self.df[first], self.df[second]
        for i in a.index[self.chosen(error, len(a))]:
            if (
                a[i]
                and b[i]
                and parse(a[i]) < parse(b[i])
                and self.free(i, first, second)
            ):
                self.put(i, first, b[i], error)
                self.put(i, second, a[i], error)
                # the other dates of the row tell which order is right
                self.keep(i, *(d for d in self.dates if d not in (first, second)))

    def treatment_flag_contradiction(self) -> None:
        for x in self.blocks:
            traite, ttt, when = (
                f"AIC {x} Traité",
                f"AIC {x} TTT 1 (Oui/Non)",
                f"AIC {x} date de TTT",
            )
            col = self.df[traite]
            for i in col.index[self.chosen("treatment_flag_contradiction", len(col))]:
                if col[i] and self.free(i, traite, ttt, when):
                    target = traite if self.rng.random() < 0.5 else ttt
                    flipped = "Non" if self.df.at[i, target] == "Oui" else "Oui"
                    self.put(i, target, flipped, "treatment_flag_contradiction")
                    self.keep(i, traite, ttt, when)

    def aneurysm_count_too_low(self) -> None:
        col = self.df["nb d anevrismes"]
        for i in col.index[self.chosen("aneurysm_count_too_low", len(col))]:
            n = int(col[i])
            if n >= 2 and self.free(i, "nb d anevrismes"):
                self.put(
                    i,
                    "nb d anevrismes",
                    str(self.rng.integers(1, n)),
                    "aneurysm_count_too_low",
                )
                self.keep(i, *(f"AIC {x} Localisation" for x in self.blocks))

    def relative_count_too_low(self) -> None:
        for degree, labels in ((FIRST, self.kin1), (SECOND, self.kin2)):
            count = f"Nb apparentés atteints {degree}"
            if count not in self.df:  # second degree: only with --all-relatives
                continue
            col = self.df[count]
            for i in col.index[self.chosen("relative_count_too_low", len(col))]:
                n = int(col[i])
                # n > len(labels): the true count could not be recovered
                if 1 <= n <= len(labels) and self.free(i, count):
                    self.put(
                        i, count, str(self.rng.integers(0, n)), "relative_count_too_low"
                    )
                    self.keep(i, *labels)

    def relative_wrong_degree(self) -> None:
        """Move one relative to the end of the other degree's columns."""
        if not self.kin2:  # generated without --all-relatives
            return
        n = len(self.df)
        for i in self.df.index[self.chosen("relative_wrong_degree", n)]:
            source, target = (
                (self.kin2, self.kin1)
                if self.rng.random() < 0.7
                else (self.kin1, self.kin2)
            )
            filled = [self.df.at[i, c] for c in source if self.df.at[i, c]]
            room = [c for c in target if not self.df.at[i, c]]
            if not filled or not room or not self.free(i, *source, *target):
                continue
            moved = filled.pop(self.rng.integers(len(filled)))
            after = filled + [""] * (len(source) - len(filled))
            for c, v in zip(source, after):
                if v != self.df.at[i, c]:
                    self.put(i, c, v, "relative_wrong_degree")
            self.put(i, room[0], moved, "relative_wrong_degree")
            self.keep(i, *source, *target)

    def sporadic_flag_contradiction(self) -> None:
        """Flip the flag. Without the second-degree columns, a "non" can come from a
        relative that is not shown, so only a contradicted "oui" can be planted."""
        col = self.df["cas sporadique"]
        count = "Nb apparentés atteints " + FIRST
        family = self.df.groupby("N°propositus")["PATIENT"].transform("size")
        visible = (self.df[count].astype(int) > 0) | (family > 1)
        for i in col.index[self.chosen("sporadic_flag_contradiction", len(col))]:
            if not self.kin2 and not (col[i] == "non" and visible[i]):
                continue
            if self.free(i, "cas sporadique"):
                self.put(
                    i,
                    "cas sporadique",
                    "non" if col[i] == "oui" else "oui",
                    "sporadic_flag_contradiction",
                )
                self.keep(i, count, *self.kin1, *self.kin2, "N°propositus")

    def proband_chain(self) -> None:
        """A relative points to another relative, who points to the proband."""
        families = self.df.groupby("N°propositus").groups
        for proband, members in families.items():
            relatives = [i for i in members if self.df.at[i, "PATIENT"] != proband]
            if len(relatives) < 2 or self.rng.random() >= self.rates["proband_chain"]:
                continue
            i, j = self.rng.choice(relatives, size=2, replace=False)
            if self.free(i, "N°propositus") and self.free(j, "N°propositus", "PATIENT"):
                self.put(i, "N°propositus", self.df.at[j, "PATIENT"], "proband_chain")
                self.keep(j, "N°propositus", "PATIENT")

    def pack_years(self) -> None:
        trio = ["nb de paquets/jour", "duree en annees", "nb de paquets/an"]
        packs = self.df["nb de paquets/jour"].astype(float)
        smokers = packs.index[packs >= 0.5]
        for error in ("pack_years_inconsistent", "packs_as_cigarettes"):
            for i in smokers[self.chosen(error, len(smokers))]:
                if not self.free(i, *trio):
                    continue
                p, y = float(self.df.at[i, trio[0]]), int(self.df.at[i, trio[1]])
                if error == "packs_as_cigarettes":
                    self.put(i, trio[0], str(round(p * 20)), error)
                else:  # cigarettes x years, the classic slip
                    self.put(i, trio[2], f"{p * 20 * y:g}", error)
                self.keep(i, *trio)

    # ------------------------------------------------------------ within a column

    def units(self) -> None:
        for i, c, v in self.cells("height_in_metres", ["taille (cm)"]):
            self.put(i, c, f"{int(v) / 100:.2f}", "height_in_metres")
        for i, c, v in self.cells("weight_in_pounds", ["poids (kg)"]):
            self.put(i, c, f"{int(v) * 2.20462:.1f} lbs", "weight_in_pounds")

    def plausible(self, i: int, col: str, d: date) -> bool:
        """Whether a date fits the clean dates of the rest of the row."""
        row = self.clean.loc[i]
        if col == "date de naissance":
            others = [parse(row[c]) for c in self.dates if c != col and row[c]]
            return EARLIEST_BIRTH <= d <= shift_years(EXTRACTION, -MIN_AGE) and all(
                shift_years(d, MIN_AGE) <= o for o in others
            )
        birth = parse(row["date de naissance"])
        diagnosis = row["date du 1er diagnostic"]
        after = (
            parse(diagnosis)
            if diagnosis and col != "date du 1er diagnostic"
            else shift_years(birth, MIN_AGE)
        )
        return after <= d <= EXTRACTION

    def two_digit_year(self) -> None:
        done: set[int] = set()

        def ok(i: int, col: str, v: str) -> bool:
            d = parse(v)
            other = (
                d.replace(year=d.year + (100 if d.year < 1924 else -100))
                if d.day != 29
                else None
            )
            return (
                i not in done
                and self.free(i, "date de naissance", "date du 1er diagnostic")
                and other is not None
                and not self.plausible(i, col, other)
            )

        for i, c, v in self.cells("two_digit_year", self.dates, ok):
            if i in done:
                continue
            done.add(i)
            self.put(i, c, v[:-4] + v[-2:], "two_digit_year")
            self.keep(i, *self.dates)

    def date_formats(self) -> None:
        for i, c, v in self.cells("date_separator", self.dates):
            self.put(i, c, v.replace("/", self.pick(["-", ".", " "])), "date_separator")
        for i, c, v in self.cells("date_iso", self.dates):
            self.put(i, c, parse(v).isoformat(), "date_iso")
        for i, c, v in self.cells("date_excel_serial", self.dates):
            self.put(i, c, str((parse(v) - EXCEL_EPOCH).days), "date_excel_serial")
        for i, c, v in self.cells("date_month_name", self.dates):
            d = parse(v)
            self.put(i, c, f"{d.day} {MONTHS[d.month - 1]} {d.year}", "date_month_name")
        for i, c, v in self.cells(
            "date_month_day_swap", self.dates, lambda i, c, v: int(v[:2]) > 12
        ):
            self.put(i, c, f"{v[3:5]}/{v[:2]}/{v[6:]}", "date_month_day_swap")

    def numbers(self) -> None:
        numeric = list(UNITS) + [f"AIC {x} Grand axe mm" for x in self.blocks]
        for i, c, v in self.cells("decimal_comma", numeric, lambda i, c, v: "." in v):
            self.put(i, c, v.replace(".", ","), "decimal_comma")
        for i, c, v in self.cells("number_unit", numeric):
            self.put(i, c, v + self.pick(UNITS.get(c, MM)), "number_unit")
        for i, c, v in self.cells("number_approx", ["poids (kg)", "taille (cm)"]):
            self.put(
                i, c, self.pick(["~", "env. ", "environ ", "~ "]) + v, "number_approx"
            )

    def spellings(self) -> None:
        yes_no = ["cas sporadique"] + [
            f"AIC {x} {name}"
            for x in self.blocks
            for name in (
                "Rompu",
                "Traité",
                "TTT 1 (Oui/Non)",
                "TTT 2 (Oui/Non)",
                "TTT 3 (Oui/Non)",
            )
        ]
        for i, c, v in self.cells("yes_no_variant", yes_no):
            self.put(i, c, self.pick(YES_NO[v.lower()], avoid=v), "yes_no_variant")
        for i, c, v in self.cells("sex_variant", ["sexe"]):
            self.put(i, c, self.pick(SEX[v]), "sex_variant")
        for i, c, v in self.cells("hta_variant", ["hypertension arterielle"]):
            self.put(i, c, self.pick(HTA[v]), "hta_variant")
        for i, c, v in self.cells(
            "location_synonym", [f"AIC {x} Localisation" for x in self.blocks]
        ):
            self.put(i, c, self.pick(LOCATIONS[v]), "location_synonym")
        for i, c, v in self.cells("kinship_variant", self.kin1 + self.kin2):
            self.put(i, c, self.kinship_variant(v), "kinship_variant")

    def kinship_variant(self, v: str) -> str:
        variants = [
            strip_accents(v),
            v.upper(),
            v.capitalize(),
            strip_accents(v).upper(),
        ]
        if "-" in v:
            variants.append(v.replace("-", " "))
        if v.startswith("grand-"):
            variants.append("gd-" + v[len("grand-") :])
        words = v.split()
        if words[-1] in SIDES:
            variants.append(" ".join(words[:-1] + [SIDES[words[-1]]]))
        return self.pick(variants, avoid=v)

    def identifiers(self) -> None:
        for col in ("PATIENT", "N°propositus"):
            for i, c, v in self.cells(
                "id_leading_zero", [col], lambda i, c, v: v.startswith("0")
            ):
                self.put(i, c, v.lstrip("0"), "id_leading_zero")
            for i, c, v in self.cells(
                "id_lookalike", [col], lambda i, c, v: any(d in LOOKALIKE for d in v)
            ):
                k = self.rng.choice([k for k, d in enumerate(v) if d in LOOKALIKE])
                self.put(
                    i,
                    c,
                    v[:k] + self.pick(list(LOOKALIKE[v[k]])) + v[k + 1 :],
                    "id_lookalike",
                )

    def whitespace(self) -> None:
        def pad(v: str) -> str:
            options = [" " + v, v + " ", v + "  ", " " + v, v + " "]
            if " " in v:
                options.append(v.replace(" ", "  ", 1))
            return self.pick(options)

        for i, c, v in self.cells("whitespace", self.columns):
            self.put(i, c, pad(v), "whitespace")

    # ------------------------------------------------------------ duplicates

    def duplicates(self) -> None:
        n = len(self.df)
        copies = []
        for error in ("duplicate_exact", "duplicate_reformatted"):
            for i in self.df.index[self.chosen(error, n)]:
                copies.append((i, error))
        new = n
        for i, error in copies:
            self.df.loc[new] = self.df.loc[i]
            self.log.append(
                {
                    "index": new,
                    "PATIENT": self.clean.at[i, "PATIENT"],
                    "column": "",
                    "error": error,
                    "clean_value": f"copy of row of PATIENT {self.clean.at[i, 'PATIENT']}",
                    "raw_value": "",
                }
            )
            if error == "duplicate_reformatted":
                self.reformat(new, i)
            new += 1

    def reformat(self, new: int, original: int) -> None:
        """Change the format, never the content, of one or two cells of a copy."""
        candidates = [
            c
            for c in self.dates + ["poids (kg)", "taille (cm)", "sexe"]
            if self.df.at[new, c]
        ]
        for c in self.rng.choice(
            candidates, size=min(2, len(candidates)), replace=False
        ):
            v = self.clean.at[original, c]
            if (original, c) in self.touched:
                continue  # already corrupted in the original: leave the copy alike
            if c in self.dates:
                value = parse(v).isoformat()
            elif c == "sexe":
                value = self.pick(SEX[v])
            else:
                value = v + self.pick(UNITS[c])
            self.log.append(
                {
                    "index": new,
                    "PATIENT": self.clean.at[original, "PATIENT"],
                    "column": c,
                    "error": "duplicate_reformatted",
                    "clean_value": v,
                    "raw_value": value,
                }
            )
            self.df.at[new, c] = value

    # ------------------------------------------------------------ run

    def run(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        # across columns first: their evidence is then protected from later errors
        self.weight_height_swap()
        self.swap_dates(
            "birth_diagnosis_swap", "date de naissance", "date du 1er diagnostic"
        )
        self.swap_dates(
            "diagnosis_treatment_swap", "date du 1er diagnostic", "AIC 1 date de TTT"
        )
        self.treatment_flag_contradiction()
        self.aneurysm_count_too_low()
        self.relative_count_too_low()
        self.relative_wrong_degree()
        self.sporadic_flag_contradiction()
        self.proband_chain()
        self.pack_years()
        self.units()
        self.two_digit_year()
        # then formats and spellings, on whatever is left untouched
        self.date_formats()
        self.numbers()
        self.spellings()
        self.identifiers()
        self.whitespace()
        self.duplicates()

        # duplicates land anywhere in the file
        order = self.rng.permutation(len(self.df))
        raw = self.df.iloc[order].reset_index(drop=True)
        position = {old: new for new, old in enumerate(self.df.index[order])}
        log = pd.DataFrame(self.log)
        log.insert(0, "row", log.pop("index").map(position))
        log.insert(1, "line", log["row"] + 2)  # header is line 1
        log["fix"] = log["error"].map(lambda e: ERRORS[e][1])
        return raw, log.sort_values(["row", "column"], kind="stable").reset_index(
            drop=True
        )


def build(data: Path) -> None:
    clean = pd.read_csv(data / "cohort_clean.csv", dtype=str, keep_default_na=False)
    for level, errors in LEVELS.items():
        rng = np.random.default_rng(20261020)
        raw, log = Corruptor(clean, rng, errors).run()
        raw.to_csv(data / f"cohort_raw_{level}.csv", index=False)
        log.to_csv(data / f"corruption_log_{level}.csv", index=False)

        counts = log.drop_duplicates(["row", "error"])["error"].value_counts()
        print(
            f"{level}: {len(clean)} clean rows -> {len(raw)} raw rows, "
            f"{log['row'].nunique()} rows touched"
        )
        for error in ERRORS:
            if errors is None or error in errors:
                print(f"  {error:<30} {counts.get(error, 0):>5}")
        print(
            f"{data}: cohort_raw_{level}.csv {raw.shape}, "
            f"corruption_log_{level}.csv {log.shape}"
        )


def main() -> None:
    build(Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "data"))


if __name__ == "__main__":
    main()
