#!/usr/bin/env python3
"""Compare the statistics of a cohort file with those of the exercise text.

The reference numbers are the ones of texte_exercice_centralesupélec.pdf (copied
below), birth_year_counts.tsv and hta_numeric_stats.tsv. Run it on the clean file
to check the simulation, or on a student's cleaned file to check their work.

Two things differ on purpose between the PDF and a clean file:
- the PDF describes the real, uncleaned data: its minimums and maximums are often
  data errors (a 15 kg adult, 30 packs a day), and its counts include missing values;
- the PDF's tobacco statistics only cover the filled-in values, and the missing ones
  are mostly non-smokers; they are compared with the smokers of the clean file.
Shares are compared rather than counts, missing values excluded.

The report is written as a PDF next to the input file (<name>_stats.pdf), through
pandoc and xelatex.

Usage: stats_data_curation.py [cohort.csv]      (default: DataCuration/data/cohort_clean.csv)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

STATS = ["min", "Q1", "median", "Q3", "max", "mean", "variance", "sd"]
QUANTITATIVE = {  # from the PDF, in the order of STATS
    "poids (kg)": (15, 59, 68, 80, 173, 70.14, 247.30, 15.73),
    "taille (cm)": (90, 160, 165, 172, 200, 166.11, 79.21, 8.90),
    "quantite alcool par semaine (g)": (0, 0, 0, 84, 1764, 54.90, 15939.87, 126.25),
    "nb de paquets/jour": (0, 0.5, 1, 1, 30, 0.86, 0.71, 0.84),
    "duree en annees": (0, 15, 25, 34, 60, 25.00, 150.30, 12.26),
    "nb de paquets/an": (0, 9, 19, 30, 600, 22.28, 492.38, 22.19),
    "âge au 1er diagnostic": (0.05, 43.04, 52.00, 60.86, 86.92, 51.46, 169.57, 13.02),
}
TOBACCO = ["nb de paquets/jour", "duree en annees", "nb de paquets/an"]
COUNTS = {  # from the PDF, missing values left out
    "hypertension arterielle": {
        "HTA gravidique": 17,
        "HTA non traitée": 114,
        "HTA traitée": 1130,
        "Non": 2322,
    },
    "Nb apparentés atteints (1er degré)": {1: 417, 2: 116, 3: 29, 4: 3, 5: 3, 6: 1},
    "Nb apparentés atteints (2ème degré ou plus)": {1: 212, 2: 48, 3: 8, 4: 2, 7: 1},
    "nb d anevrismes": {0: 326, 1: 2232, 2: 637, 3: 242, 4: 103, 5: 29, 6: 19, "7+": 9},
    "AIC 1 Traité": {"Non": 929, "Oui": 2062},
}
TRIO = ["quantite alcool par semaine (g)", "nb de paquets/jour", "duree en annees"]
MATRICES = {  # alcohol, packs, years, on the 2187 rows having all three
    "covariance": [
        [20530.14, 11.28, 134.11],
        [11.28, 0.33, 0.98],
        [134.11, 0.98, 150.23],
    ],
    "pearson": [[1, 0.14, 0.08], [0.14, 1, 0.14], [0.08, 0.14, 1]],
    "spearman": [[1, 0.05, 0.03], [0.05, 1, 0.20], [0.03, 0.20, 1]],
}
PANDOC = [
    "--pdf-engine=xelatex",
    "--columns=200",  # otherwise wide tables are stretched to the page width
    "--variable=mainfont:DejaVu Sans",
    "--variable=geometry:margin=1.6cm",
    "--variable=fontsize:10pt",
    "--variable=header-includes:\\usepackage{needspace}",
]
HTA_VARIABLES = {
    "alcool": "quantite alcool par semaine (g)",
    "annees_tabac": "duree en annees",
    "paquets_jour": "nb de paquets/jour",
}


def num(x: float) -> str:
    if isinstance(x, str):
        return x
    if 0 < abs(x) < 0.1:
        return f"{x:.2g}"  # small shares and correlations keep two significant digits
    return f"{x:.2f}".removesuffix(".00")


def table(headers: list[str], rows: list[list], labels: int = 1) -> str:
    """Markdown table; the first `labels` columns are text, the others numbers."""
    rows = [
        [num(c) if isinstance(c, (int, float, np.number)) else str(c) for c in r]
        for r in rows
    ]
    align = [":---"] * labels + ["---:"] * (len(headers) - labels)
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(align) + "|"]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows])


def subtitle(text: str) -> str:
    """A bold title that never ends a page away from its table."""
    return f"\n\\needspace{{12\\baselineskip}}\n**{text}**\n\n"


def describe(s: pd.Series) -> list[float]:
    s = s.dropna()
    return [
        s.min(),
        s.quantile(0.25),
        s.median(),
        s.quantile(0.75),
        s.max(),
        s.mean(),
        s.var(),
        s.std(),
    ]


def shares(counts: dict) -> dict:
    total = sum(counts.values())
    return {k: v / total for k, v in counts.items()}


def load(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"PATIENT": str, "N°propositus": str})
    birth = pd.to_datetime(df["date de naissance"], format="%d/%m/%Y")
    diagnosis = pd.to_datetime(df["date du 1er diagnostic"], format="%d/%m/%Y")
    df["âge au 1er diagnostic"] = (diagnosis - birth).dt.days / 365.25
    df["année de naissance"] = birth.dt.year
    return df


def report(df: pd.DataFrame) -> str:
    smokers = df["nb de paquets/jour"] > 0
    out = [
        f"# Clean cohort vs exercise text\n\n{len(df)} patients, {smokers.sum()} smokers.\n"
    ]

    out.append("## Quantitative variables\n")
    out.append(
        "Tobacco variables: smokers only. Min and max of the PDF include data errors.\n"
    )
    for col, pdf in QUANTITATIVE.items():
        got = describe(df.loc[smokers, col] if col in TOBACCO else df[col])
        rows = [
            ["PDF", *pdf],
            ["file", *got],
            ["difference", *(g - p for g, p in zip(got, pdf))],
        ]
        title = f"{col} (smokers)" if col in TOBACCO else col
        out.append(subtitle(title) + table(["", *STATS], rows))

    out.append("\n## Shares\n")
    rows = [
        ["non sporadic", 1 / 3, (df["cas sporadique"] == "non").mean()],
        ["alcohol = 0 g", 0.63, (df["quantite alcool par semaine (g)"] == 0).mean()],
        ["paquets/jour = 0, among filled-in values", 0.001, 0],
    ]
    out.append(table(["quantity", "PDF", "file"], rows))
    out.append(
        "\nIn the clean file non-smokers have 0 packs a day, they are not missing.\n"
    )

    out.append("\n## Distributions\n")
    out.append(
        "Relatives: among patients with at least one. Missing values left out.\n"
    )
    for col, counts in COUNTS.items():
        if col not in df:  # second degree: only with --all-relatives
            continue
        s = df[col].dropna()
        if col.startswith("Nb apparentés"):
            s = s[s > 0]
        if col == "nb d anevrismes":
            s = s.map(lambda n: "7+" if n >= 7 else int(n))
        got = s.value_counts(normalize=True)
        want = shares(counts)
        keys = list(want) + [k for k in got.index if k not in want]
        rows = [[k, want.get(k, 0), got.get(k, 0)] for k in keys]
        out.append(subtitle(col) + table(["value", "PDF share", "file share"], rows))

    out.append("\n## Birth years, by decade\n")
    counts = pd.read_csv(HERE / "birth_year_counts.tsv", sep="\t")
    want = counts.groupby(counts["year"] // 10 * 10)["count"].sum()
    got = (df["année de naissance"] // 10 * 10).value_counts()
    rows = [[f"{d}s", v / want.sum(), got.get(d, 0) / len(df)] for d, v in want.items()]
    out.append(table(["decade", "TSV share", "file share"], rows))
    years = np.repeat(counts["year"], counts["count"])
    out.append(
        "\n"
        + table(
            ["birth year", "TSV", "file"],
            [
                ["mean", years.mean(), df["année de naissance"].mean()],
                ["median", years.median(), df["année de naissance"].median()],
                ["min", years.min(), df["année de naissance"].min()],
                ["max", years.max(), df["année de naissance"].max()],
            ],
        )
    )

    out.append("\n## Alcohol, packs a day, years of smoking\n")
    trio = df.loc[smokers, TRIO]
    out.append(f"PDF: 2187 rows with the three values. File: {len(trio)} smokers.\n")
    names = ["alcool", "paquets", "années"]
    for kind, pdf in MATRICES.items():
        got = trio.cov() if kind == "covariance" else trio.corr(kind)
        rows = []
        for a in range(3):
            for b in range(a, 3):
                rows.append([f"{names[a]} / {names[b]}", pdf[a][b], got.iat[a, b]])
        out.append(subtitle(kind) + table(["pair", "PDF", "file"], rows))

    out.append("\n## By HTA status (hta_numeric_stats.tsv)\n")
    out.append(
        "Tobacco: smokers only. The 'Manquant' group has no counterpart in a clean file.\n"
    )
    stats = pd.read_csv(HERE / "hta_numeric_stats.tsv", sep="\t")
    stats = stats[stats["hta"] != "Manquant"]
    measures = {"mean": "moyenne", "sd": "ecart_type", "median": "mediane", "Q3": "Q3"}
    for variable, col in HTA_VARIABLES.items():
        alcohol = variable == "alcool"
        names = list(measures) + (["% zero"] if alcohol else [])
        rows = []
        for _, ref in stats[stats["variable"] == variable].iterrows():
            mask = df["hypertension arterielle"] == ref["hta"]
            s = df.loc[mask if alcohol else mask & smokers, col]
            got = [s.mean(), s.std(), s.median(), s.quantile(0.75)]
            want = [ref[k] for k in measures.values()]
            if alcohol:
                got.append(100 * (s == 0).mean())
                want.append(ref["pct_zero"])
            rows += [[ref["hta"], "TSV", *want], ["", "file", *got]]
        title = col if alcohol else f"{col} (smokers)"
        out.append(subtitle(title) + table(["HTA", "", *names], rows, labels=2))
    return "\n".join(out) + "\n"


def main() -> None:
    path = Path(
        sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "data" / "cohort_clean.csv"
    )
    pdf = path.parent / f"{path.stem}_stats.pdf"
    subprocess.run(
        ["pandoc", "-o", str(pdf), *PANDOC],
        input=report(load(path)),
        text=True,
        check=True,
    )
    print(pdf)


if __name__ == "__main__":
    main()
