#!/usr/bin/env python3
"""Write the synthetic clinical notes used by the regular expression exercises.

Each note is a few French sentences, as a ward would type them: dates written
three ways, doses with or without a space before the unit, weights in kg or in
pounds, blood pressures, ICD-10 codes, phone numbers in four layouts, e-mail
addresses and French social security numbers (NIR), some of which have a wrong
key. Every value is random and seeded, so `make data` gives the same file
anywhere, and no note describes a real person.

Usage: make_regex_data.py [outdir]   (default: ../regex/data from this script)
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N_NOTES = 300
SEED = 2026

FIRST = {
    1: ["Lucas", "Hugo", "Louis", "Jules", "Arthur", "Gabriel", "Paul", "Nathan"],
    2: ["Camille", "Léa", "Manon", "Chloé", "Inès", "Jeanne", "Louise", "Alice"],
}
LAST = [
    "Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard", "Petit",
    "Durand", "Leroy", "Moreau", "Simon", "Laurent", "Lefebvre", "Michel",
    "Garcia", "David", "Bertrand", "Roux", "Vincent", "Fournier",
]  # fmt: skip
DOCTORS = ["Dr Morel", "Dr Girard", "Dr Andre", "Dr Mercier", "Dr Blanc"]
MONTHS = [
    "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
    "août", "septembre", "octobre", "novembre", "décembre",
]  # fmt: skip
# (ICD-10 code, wording used in the note)
DIAGNOSES = [
    ("I67.1", "anévrisme cérébral"),
    ("I10", "hypertension artérielle"),
    ("E11.9", "diabète de type 2"),
    ("J10.1", "grippe"),
    ("N10", "pyélonéphrite aiguë"),
    ("S72.0", "fracture du col du fémur"),
    ("I48", "fibrillation atriale"),
    ("J45.9", "asthme"),
    ("E66.9", "obésité"),
]
# (drug, unit, typical doses)
DRUGS = [
    ("paracétamol", "g", ["1", "0,5"]),
    ("paracétamol", "mg", ["500", "1000"]),
    ("amoxicilline", "g", ["1", "2"]),
    ("énoxaparine", "UI", ["4000", "6000"]),
    ("furosémide", "mg", ["20", "40"]),
    ("nimodipine", "mg", ["60", "30"]),
    ("insuline", "UI", ["8", "12"]),
    ("sérum physiologique", "mL", ["500", "1000"]),
]
DEPARTMENTS = ["75", "92", "93", "94", "69", "13", "33", "59", "2A", "2B", "67"]


def nir_key(nir13: str) -> int:
    """The two digit key of a NIR: 97 minus the 13 digit number modulo 97.

    Corsica writes its department 2A or 2B; for the key they count as 19 and 18.
    """
    digits = nir13.replace("2A", "19").replace("2B", "18")
    return 97 - int(digits) % 97


def make_nir(rng, sex: int, year: int, month: int, valid: bool) -> str:
    dept = str(rng.choice(DEPARTMENTS))
    commune = f"{rng.integers(1, 990):03d}"
    order = f"{rng.integers(1, 999):03d}"
    body = f"{sex}{year % 100:02d}{month:02d}{dept}{commune}{order}"
    key = nir_key(body)
    if not valid:
        key = (key + int(rng.integers(1, 96))) % 97 or 1
    # written with the usual spaces: 1 84 12 75 123 456 78
    return f"{body[0]} {body[1:3]} {body[3:5]} {body[5:7]} {body[7:10]} {body[10:13]} {key:02d}"


def make_phone(rng) -> str:
    d = [f"{rng.integers(0, 100):02d}" for _ in range(4)]
    first = str(rng.choice(["1", "4", "6", "7"]))
    match int(rng.integers(0, 4)):
        case 0:
            return f"0{first} {' '.join(d)}"
        case 1:
            return f"0{first}.{'.'.join(d)}"
        case 2:
            return f"0{first}{''.join(d)}"
        case _:
            return f"+33 {first} {' '.join(d)}"


def make_date(rng, day: int, month: int, year: int) -> str:
    match int(rng.integers(0, 3)):
        case 0:
            return f"{day:02d}/{month:02d}/{year}"
        case 1:
            return f"{year}-{month:02d}-{day:02d}"
        case _:
            return f"{day} {MONTHS[month - 1]} {year}"


def make_weight(rng) -> str:
    kg = float(rng.normal(74, 15))
    match int(rng.integers(0, 3)):
        case 0:
            return f"poids {kg:.0f} kg"
        case 1:
            return f"poids : {kg:.1f} kg".replace(".", ",")
        case _:
            return f"poids {kg / 0.45359237:.0f} lbs"


def make_note(rng, note_id: int) -> dict:
    sex = int(rng.integers(1, 3))
    first, last = str(rng.choice(FIRST[sex])), str(rng.choice(LAST))
    title, admitted = ("M.", "admis") if sex == 1 else ("Mme", "admise")
    birth_year = int(rng.integers(1935, 2004))
    birth_month = int(rng.integers(1, 13))
    year = int(rng.integers(2022, 2026))
    day, month = int(rng.integers(1, 29)), int(rng.integers(1, 13))
    code, wording = DIAGNOSES[int(rng.integers(0, len(DIAGNOSES)))]
    drug, unit, doses = DRUGS[int(rng.integers(0, len(DRUGS)))]
    dose = str(rng.choice(doses))
    space = " " if rng.random() < 0.7 else ""
    sys_bp, dia_bp = int(rng.normal(135, 18)), int(rng.normal(80, 10))

    sentences = [
        (
            f"{title} {first} {last.upper()}, {admitted} le"
            f" {make_date(rng, day, month, year)} pour {wording} ({code})."
        ),
        f"TA {sys_bp}/{dia_bp} mmHg, {make_weight(rng)}.",
        f"Traitement : {drug} {dose}{space}{unit} x{rng.integers(1, 4)}/j.",
    ]
    if rng.random() < 0.45:
        code2, wording2 = DIAGNOSES[int(rng.integers(0, len(DIAGNOSES)))]
        if code2 != code:
            sentences.append(f"Antécédent de {wording2} ({code2}).")
    if rng.random() < 0.5:
        sentences.append(f"Contact famille : {make_phone(rng)}.")
    if rng.random() < 0.35:
        mail = f"{first.lower()}.{last.lower()}@exemple.fr".replace("é", "e")
        sentences.append(f"Mail du patient : {mail}.")
    if rng.random() < 0.6:
        valid = rng.random() < 0.85
        nir = make_nir(rng, sex, birth_year, birth_month, valid)
        sentences.append(f"NIR {nir}.")
    if rng.random() < 0.4:
        sentences.append(
            f"Revu par le {rng.choice(DOCTORS)} le"
            f" {make_date(rng, min(day + 2, 28), month, year)}."
        )
    if rng.random() < 0.08:
        # a typo the bonus exercise looks for: a word typed twice
        sentences.append("Sortie prévue prévue en fin de semaine.")
    return {
        "note_id": f"N{note_id:04d}",
        "patient_id": f"P{rng.integers(1, 200):04d}",
        "text": " ".join(sentences),
    }


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "regex" / "data"
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    notes = [make_note(rng, i + 1) for i in range(N_NOTES)]
    path = out / "notes.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["note_id", "patient_id", "text"])
        writer.writeheader()
        writer.writerows(notes)
    print(path)


if __name__ == "__main__":
    main()
