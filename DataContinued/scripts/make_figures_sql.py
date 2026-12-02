#!/usr/bin/env python3
"""Render the illustration figures of the SQL slides.

The examples are the hospital data warehouse of the exercises (the seven SQLite
files of sql/data): which software each file comes from, how each one names the
patient and writes a date, how the tables of the patient administration file are
linked, in what order a query runs, and what a join and a GROUP BY do to rows.

Usage: make_figures_sql.py [outdir]   (default: ../sql/img from this script)
"""

from __future__ import annotations

import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch
from slidefig import (
    AMBER,
    BLUE,
    FAINT,
    GREEN,
    GREY,
    INK,
    MONO,
    PURPLE,
    RED,
    WIDE,
    arrow,
    blank,
    box,
    plt,
    save,
)

HERE = Path(__file__).resolve().parent
HEADER = "#33373d"


def _cell(ax, x, y, w, h, text, fc="white", tc=INK, fs=10.5, mono=True, ec=FAINT):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="square,pad=0", facecolor=fc, edgecolor=ec, lw=1.2
        )
    )
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fs,
        color=tc,
        family=(MONO if mono else None),
    )


def _table(ax, x, y, widths, h, header, rows, fills=None, fs=10.5):
    """A small table: dark header row, then the rows (fills: one colour per row)."""
    cx = x
    for w, name in zip(widths, header, strict=True):
        _cell(ax, cx, y, w, h, name, fc=HEADER, tc="white", fs=fs, ec="white")
        cx += w
    for r, row in enumerate(rows):
        cx = x
        fc = fills[r] if fills else "white"
        for w, value in zip(widths, row, strict=True):
            tc = RED if value == "NULL" else INK
            _cell(ax, cx, y - (r + 1) * h, w, h, value, fc=fc, tc=tc, fs=fs)
            cx += w


# ======================================================== 1. the warehouse
def fig_sources(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    header = ("file", "software", "patient", "stay", "a date, as stored")
    rows = [
        ("gam.sqlite", "admissions", "PAT_ID", "SEJ_NUM", "01/01/2019 16:22"),
        ("pmsi.sqlite", "coding (PMSI)", "nip", "no_admin", "2019-01-01 16:22:00"),
        ("bio.sqlite", "laboratory", "PATIENT_IDENTIFIANT", "NUMERO_VENUE", "1546551420"),
        ("pharma.sqlite", "pharmacy", "patient", "episode", "2019-01-06T11:18:00"),
        ("imagerie.sqlite", "radiology", "patient_id", "admission_id", "20190103192000"),
        ("documents.sqlite", "documents", "NUM_PATIENT", "NUM_SEJOUR", "02-01-2019 11:05"),
        ("anapath.sqlite", "pathology", "NO_PATIENT", "NO_VENUE", "201901031437"),
    ]  # fmt: skip
    _table(ax, 0.01, 0.86, (0.17, 0.15, 0.22, 0.17, 0.27), 0.1, header, rows, fs=11)
    ax.text(
        0.5,
        0.02,
        "one hospital, seven programs: the same patient is '00002244' everywhere,"
        " under seven column names",
        ha="center",
        fontsize=12,
    )
    save(fig, out, "sources")


# ================================================= why several tables
_PATIENTS = {
    "00002244": ("MARTIN", "12/03/1957"),
    "00002842": ("PETIT", "04/11/1990"),
}
_UNITS = {"2020": "Cardiologie", "1000": "Urgences", "2050": "Neurologie"}
_STAYS = [
    ("000000001", "00002244", "1000", "02/01/2019"),
    ("000000004", "00002244", "2020", "17/03/2019"),
    ("000000007", "00002842", "2050", "30/04/2019"),
    ("000000009", "00002244", "2020", "05/09/2020"),
    ("000000012", "00002842", "2020", "11/12/2021"),
]
REPEAT = "#fbf1e0"  # a value written again
WRONG = "#f9d9d9"  # a copy that no longer agrees


def fig_flat_table(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    header = (
        "SEJ_NUM",
        "PAT_ID",
        "PAT_NOM",
        "PAT_DNAISS",
        "UF_CODE",
        "UF_LIB",
        "entry",
    )
    widths = (0.13, 0.12, 0.12, 0.15, 0.1, 0.16, 0.15)
    x0, y0, h = 0.035, 0.86, 0.085
    cx = x0
    for w, name in zip(widths, header, strict=True):
        _cell(ax, cx, y0, w, h, name, fc=HEADER, tc="white", ec="white")
        cx += w
    seen_patient, seen_unit = set(), set()
    for r, (sej, pat, uf, entry) in enumerate(_STAYS):
        name, birth = _PATIENTS[pat]
        if r == 3:
            birth = "12/03/1975"  # typed again, and typed wrong
        again_p, again_u = pat in seen_patient, uf in seen_unit
        seen_patient.add(pat)
        seen_unit.add(uf)
        row = (sej, pat, name, birth, uf, _UNITS[uf], entry)
        fills = (
            "white",
            "white",
            REPEAT if again_p else "white",
            WRONG if r == 3 else (REPEAT if again_p else "white"),
            "white",
            REPEAT if again_u else "white",
            "white",
        )
        cx = x0
        for w, value, fc in zip(widths, row, fills, strict=True):
            tc = RED if fc == WRONG else INK
            _cell(ax, cx, y0 - (r + 1) * h, w, h, value, fc=fc, tc=tc)
            cx += w
    ax.add_patch(plt.Rectangle((0.05, 0.2), 0.025, 0.04, fc=REPEAT, ec=FAINT))
    ax.text(0.085, 0.22, "written again: the name and birth date of the patient on each"
            " stay, the name of the unit on each row", va="center", fontsize=11.5)  # fmt: skip
    ax.add_patch(plt.Rectangle((0.05, 0.1), 0.025, 0.04, fc=WRONG, ec=FAINT))
    ax.text(0.085, 0.12, "one copy typed wrong: which birth date of MARTIN is true?",
            va="center", fontsize=11.5, color=RED)  # fmt: skip
    save(fig, out, "flat_table")


def fig_split_tables(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    h, top = 0.075, 0.78
    _table(
        ax, 0.01, top, (0.09, 0.08, 0.11), h, ("PAT_ID", "PAT_NOM", "PAT_DNAISS"),
        [(pat, *values) for pat, values in _PATIENTS.items()], fs=10,
    )  # fmt: skip
    _table(
        ax, 0.4, top, (0.1, 0.09, 0.075, 0.1), h,
        ("SEJ_NUM", "PAT_ID", "UF_CODE", "entry"), _STAYS, fs=10,
    )  # fmt: skip
    _table(
        ax, 0.825, top, (0.065, 0.11), h, ("UF_CODE", "UF_LIB"), list(_UNITS.items()),
        fs=10,
    )  # fmt: skip
    for x, name in ((0.15, "T_PATIENT"), (0.5825, "T_SEJOUR"), (0.9125, "T_UF")):
        ax.text(x, 0.9, name, ha="center", fontsize=14, family=MONO, color=BLUE)
    y = top - h / 2
    arrow(ax, (0.395, y), (0.295, y), color=GREEN, lw=2)
    arrow(ax, (0.77, y), (0.82, y), color=GREEN, lw=2)
    ax.text(
        0.345, y + 0.03, "PAT_ID", ha="center", fontsize=9.5, color=GREEN, family=MONO
    )
    ax.text(
        0.795, y + 0.03, "UF_CODE", ha="center", fontsize=9, color=GREEN, family=MONO
    )
    ax.text(
        0.5,
        0.12,
        "each fact is written once: a stay keeps only the key of its patient and of its unit\n"
        "correct a birth date in one row, and every stay sees the correction",
        ha="center",
        fontsize=12.5,
        linespacing=1.7,
    )
    save(fig, out, "split_tables")


def fig_keys(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    h = 0.085
    _table(
        ax, 0.01, 0.8, (0.1, 0.1), h, ("PAT_ID", "PAT_SEXE"),
        [("00002244", "F"), ("00002842", "M"), ("00000001", "NULL")],
    )  # fmt: skip
    _table(
        ax, 0.3, 0.8, (0.11, 0.1), h, ("SEJ_NUM", "PAT_ID"),
        [("000000001", "00002244"), ("000000007", "00002842"), ("000000009", "00002244")],
    )  # fmt: skip
    _table(
        ax, 0.62, 0.8, (0.08, 0.11, 0.08), h, ("MVT_ID", "SEJ_NUM", "UF_CODE"),
        [("1", "000000001", "1000"), ("2", "000000001", "3020"), ("3", "000000007", "2010")],
    )  # fmt: skip
    for x, name in ((0.11, "T_PATIENT"), (0.405, "T_SEJOUR"), (0.755, "T_MOUVEMENT")):
        ax.text(x, 0.93, name, ha="center", fontsize=14, family=MONO, color=BLUE)
    arrow(ax, (0.21, 0.6), (0.3, 0.6), color=GREEN, lw=2.2)
    arrow(ax, (0.51, 0.6), (0.62, 0.6), color=GREEN, lw=2.2)
    ax.text(0.255, 0.64, "1 → n", ha="center", fontsize=11, color=GREEN)
    ax.text(0.565, 0.64, "1 → n", ha="center", fontsize=11, color=GREEN)
    ax.text(
        0.5,
        0.2,
        "primary key: identifies one row (PAT_ID in T_PATIENT, SEJ_NUM in T_SEJOUR)\n"
        "foreign key: points to a row of another table (PAT_ID in T_SEJOUR)",
        ha="center",
        fontsize=12.5,
        linespacing=1.7,
    )
    save(fig, out, "keys")


# ====================================================== 2. the query itself
def fig_query_order(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    written = ["SELECT", "FROM", "WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT"]
    run = ["FROM", "WHERE", "GROUP BY", "HAVING", "SELECT", "ORDER BY", "LIMIT"]
    what = {
        "FROM": "which table(s)",
        "WHERE": "keep some rows",
        "GROUP BY": "make groups",
        "HAVING": "keep some groups",
        "SELECT": "choose / compute columns",
        "ORDER BY": "sort",
        "LIMIT": "keep the first n",
    }
    colour = {
        "FROM": BLUE, "WHERE": BLUE, "GROUP BY": PURPLE, "HAVING": PURPLE,
        "SELECT": GREEN, "ORDER BY": AMBER, "LIMIT": AMBER,
    }  # fmt: skip
    ax.text(0.15, 0.95, "you write", ha="center", fontsize=14)
    ax.text(0.6, 0.95, "the database runs", ha="center", fontsize=14)
    for n, (w, r) in enumerate(zip(written, run, strict=True)):
        y = 0.84 - n * 0.105
        box(ax, (0.15, y), 0.17, 0.075, w, ec=colour[w], fs=12, mono=True)
        box(ax, (0.6, y), 0.17, 0.075, f"{n + 1}. {r}", ec=colour[r], fs=12, mono=True)
        ax.text(0.71, y, what[r], va="center", fontsize=12)
    ax.text(
        0.42,
        0.03,
        "so WHERE cannot use an alias defined in SELECT, and WHERE cannot filter on"
        " count(*): that is HAVING",
        ha="center",
        fontsize=11.5,
        color=GREY,
    )
    save(fig, out, "query_order")


NO_STAY = "#fbf1e0"  # a patient with no stay
NO_PATIENT = "#ece4f6"  # a stay whose patient is missing from T_PATIENT
_JOIN_PATS = [("00002244", "F"), ("00002842", "M"), ("00000001", "F")]
_JOIN_STAYS = [
    ("000000001", "00002244"),
    ("000000007", "00002842"),
    ("000000009", "00002244"),
    ("000000012", "00009999"),
]
_JOIN_INNER = [
    ("00002244", "F", "000000001"),
    ("00002244", "F", "000000009"),
    ("00002842", "M", "000000007"),
]
_ONLY_PAT = ("00000001", "F", "NULL")
_ONLY_STAY = ("NULL", "NULL", "000000012")


def _joins(
    out: Path, name: str, kinds: tuple[str, str], colours: tuple[str, str]
) -> None:
    """The two input tables on the left, two kinds of join of them on the right."""
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    h = 0.075
    _table(ax, 0.01, 0.82, (0.1, 0.07), h, ("PAT_ID", "SEXE"), _JOIN_PATS,
           fills=["white", "white", NO_STAY])  # fmt: skip
    _table(ax, 0.01, 0.36, (0.1, 0.1), h, ("SEJ_NUM", "PAT_ID"), _JOIN_STAYS,
           fills=["white", "white", "white", NO_PATIENT])  # fmt: skip
    ax.text(0.095, 0.92, "patients p", ha="center", fontsize=13, color=BLUE)
    ax.text(0.11, 0.46, "stays s", ha="center", fontsize=13, color=BLUE)
    rows = {
        "INNER JOIN": _JOIN_INNER,
        "LEFT JOIN": [*_JOIN_INNER, _ONLY_PAT],
        "RIGHT JOIN": [*_JOIN_INNER, _ONLY_STAY],
        "FULL OUTER JOIN": [*_JOIN_INNER, _ONLY_PAT, _ONLY_STAY],
    }
    fill = {_ONLY_PAT: NO_STAY, _ONLY_STAY: NO_PATIENT}
    hd = ("p.PAT_ID", "SEXE", "SEJ_NUM")
    for x, kind, colour in zip((0.3, 0.66), kinds, colours, strict=True):
        result = rows[kind]
        _table(ax, x, 0.82, (0.1, 0.06, 0.1), h, hd, result,
               fills=[fill.get(r, "white") for r in result])  # fmt: skip
        ax.text(x + 0.13, 0.92, f"{kind}: {len(result)} rows", ha="center",
                fontsize=13, color=colour)  # fmt: skip
        ax.text(x + 0.13, 0.33, f"FROM patients p\n{kind} stays s\n  ON s.PAT_ID = p.PAT_ID",
                ha="center", va="top", fontsize=11.5, family=MONO)  # fmt: skip
    # the two strays, explained in the order their rows appear from left to right
    legend = [
        ("00000001: a patient with no stay", NO_STAY),
        ("000000012: a stay of an unknown patient", NO_PATIENT),
    ]
    if kinds[0] == "RIGHT JOIN":
        legend.reverse()
    for x, (text, colour) in zip((0.3, 0.66), legend, strict=True):
        ax.text(x + 0.13, 0.07, text, ha="center", fontsize=12, color=INK,
                bbox={"facecolor": colour, "edgecolor": "none"})  # fmt: skip
    save(fig, out, name)


def fig_joins_inner_full(out: Path) -> None:
    _joins(out, "joins_inner_full", ("INNER JOIN", "FULL OUTER JOIN"), (GREEN, RED))


def fig_joins_right_left(out: Path) -> None:
    _joins(out, "joins_right_left", ("RIGHT JOIN", "LEFT JOIN"), (PURPLE, AMBER))


def fig_group_by(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    h = 0.085
    tint = {"1000": "#eaf1f8", "2010": "#e6f6e8", "3020": "#fbf1e0"}
    rows = [
        ("1", "1000"), ("2", "3020"), ("3", "2010"), ("4", "1000"),
        ("5", "1000"), ("6", "2010"), ("7", "3020"),
    ]  # fmt: skip
    _table(
        ax, 0.05, 0.86, (0.09, 0.11), h, ("MVT_ID", "UF_CODE"), rows,
        fills=[tint[r[1]] for r in rows],
    )  # fmt: skip
    grouped = [("1000", "3"), ("2010", "2"), ("3020", "2")]
    _table(
        ax, 0.64, 0.7, (0.11, 0.11), h, ("UF_CODE", "n"), grouped,
        fills=[tint[g[0]] for g in grouped],
    )  # fmt: skip
    arrow(ax, (0.3, 0.55), (0.6, 0.55), color=INK, lw=2.2)
    ax.text(
        0.45, 0.62,
        "SELECT UF_CODE, count(*) AS n\nFROM T_MOUVEMENT\nGROUP BY UF_CODE",
        ha="center", va="bottom", fontsize=11.5, family=MONO,
    )  # fmt: skip
    ax.text(
        0.75,
        0.2,
        "one row per group;\nthe other columns must be aggregated\n"
        "(count, sum, avg, min, max)",
        ha="center",
        fontsize=12,
    )
    save(fig, out, "group_by")


FIGURES = [
    fig_sources,
    fig_flat_table,
    fig_split_tables,
    fig_keys,
    fig_query_order,
    fig_joins_inner_full,
    fig_joins_right_left,
    fig_group_by,
]


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "sql" / "img"
    out.mkdir(parents=True, exist_ok=True)
    for fn in FIGURES:
        fn(out)
        print(out / f"{fn.__name__.removeprefix('fig_')}.png")


if __name__ == "__main__":
    main()
