#!/usr/bin/env python3
"""Render the plots of the solutions decks (project_solutions.md and
project_solutions_fr.md): how each error shows, in English then in French.

- logical errors: one plot each, drawn from cohort_raw_hard_logic.csv, which has
  every logical error and no format error, so it parses as is; the rows listed in
  corruption_log_hard_logic.csv are drawn in red;
- format errors: the values in another unit, the proband chains and the duplicates,
  drawn from cohort_raw_hard.csv.

Usage: make_solution_figures.py [outdir]   (default: img/ next to this script)
The French figures end in _fr.png.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))  # slidefig, shared with the other deck

from slidefig import AMBER, BLUE, GREY, INK, RED, WIDE, arrow, blank, box, plt, save

# slidefig turns math text off, but the log axes write their ticks with it
plt.rcParams["text.parse_math"] = True
DATA = HERE.parent / "data"
SQUARE = (5.2, 4.4)  # one column of a two-column slide
BLOCKS = range(1, 10)

# the figures are drawn in English, then in French for project_solutions_fr.md
LANG = "en"
SUFFIX = {"en": "", "fr": "_fr"}
FR = {
    "valid": "valide",
    "error": "erreur",
    "weight = height": "poids = taille",
    "year of birth": "année de naissance",
    "age at diagnosis (years)": "âge au diagnostic (ans)",
    "treatment − diagnosis, AIC 1 (days)": "traitement − diagnostic, AIC 1 (jours)",
    "patients": "patients",
    "date": "date",
    "no date": "sans date",
    "aneurysms (log scale)": "anévrismes (échelle log)",
    "AIC blocks described": "blocs AIC décrits",
    "relatives listed": "apparentés listés",
    "familial evidence": "signes familiaux",
    "none": "aucun",
    "oui, but familial: error": "oui, mais familial : erreur",
    "in metres": "en mètres",
    "in pounds": "en livres",
    "in cigarettes": "en cigarettes",
    "weight ↔ height": "poids ↔ taille",
    "rows (log scale)": "lignes (échelle log)",
    "relative": "apparenté",
    "index case": "cas index",
    "in the file": "dans le fichier",
    "after the fix": "après correction",
    "N°propositus = itself": "N°propositus = lui-même",
    "arrow: N°propositus": "flèche : N°propositus",
    "exact copy: drop_duplicates finds it": "copie exacte : drop_duplicates la trouve",
    "reformatted copy: identical once the formats are fixed": (
        "copie reformatée : identique une fois les formats corrigés"
    ),
    "line": "ligne",
}


def tr(text: str) -> str:
    return FR[text] if LANG == "fr" else text


def read(level: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(
        DATA / f"cohort_raw_{level}.csv", dtype=str, keep_default_na=False
    )
    log = pd.read_csv(
        DATA / f"corruption_log_{level}.csv", dtype=str, keep_default_na=False
    )
    log["row"] = log["row"].astype(int)
    return raw, log


def wrong(log: pd.DataFrame, error: str, index: pd.Index) -> pd.Series:
    """True on the rows where error was injected."""
    return pd.Series(index.isin(log.loc[log["error"] == error, "row"]), index=index)


def number(s: pd.Series) -> pd.Series:
    """The first number of each cell, comma or point decimal."""
    s = s.str.replace(",", ".", regex=False).str.extract(r"(\d+(?:\.\d+)?)")[0]
    return pd.to_numeric(s)


def date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")


def legend_scatter(ax, x, y, bad):
    labels = tr("valid"), tr("error")
    ax.scatter(x[~bad], y[~bad], s=5, color=GREY, alpha=0.5, lw=0, label=labels[0])
    ax.scatter(x[bad], y[bad], s=14, color=RED, lw=0, label=labels[1])
    ax.legend(frameon=False, loc="upper left", markerscale=2)


def draw(out: Path, plots: dict) -> None:
    """Save each plot of plots (name -> function of an axis) in one slide column."""
    for name, fn in plots.items():
        fig, ax = plt.subplots(figsize=SQUARE)
        fn(ax)
        fig.savefig(out / f"{name}{SUFFIX[LANG]}.png")
        plt.close(fig)


def logic_figures(out: Path) -> None:
    df, log = read("hard_logic")
    idx = df.index
    plots = {}

    def plot(name):
        def register(fn):
            plots[name] = fn
            return fn

        return register

    @plot("sol_weight_height")
    def weight_height(ax):
        h, w = number(df["taille (cm)"]), number(df["poids (kg)"])
        legend_scatter(ax, h, w, wrong(log, "weight_height_swap", idx))
        ax.plot([30, 200], [30, 200], color=INK, lw=1, ls="--")
        ax.text(60, 70, tr("weight = height"), rotation=38, fontsize=10)
        ax.set_xlabel("taille (cm)")
        ax.set_ylabel("poids (kg)")

    @plot("sol_birth_diagnosis")
    def birth_diagnosis(ax):
        birth, diag = date(df["date de naissance"]), date(df["date du 1er diagnostic"])
        age = (diag - birth).dt.days / 365.25
        legend_scatter(ax, birth.dt.year, age, wrong(log, "birth_diagnosis_swap", idx))
        ax.axhline(0, color=INK, lw=1, ls="--")
        ax.set_xlabel(tr("year of birth"))
        ax.set_ylabel(tr("age at diagnosis (years)"))

    @plot("sol_diagnosis_treatment")
    def diagnosis_treatment(ax):
        delay = (
            date(df["AIC 1 date de TTT"]) - date(df["date du 1er diagnostic"])
        ).dt.days
        bad = wrong(log, "diagnosis_treatment_swap", idx)
        bins = np.linspace(-400, 400, 81)
        ax.hist(delay[~bad].clip(-400, 400), bins=bins, color=GREY, label=tr("valid"))
        ax.hist(delay[bad].clip(-400, 400), bins=bins, color=RED, label=tr("error"))
        ax.axvline(0, color=INK, lw=1, ls="--")
        ax.set_yscale("log")
        ax.set_xlabel(tr("treatment − diagnosis, AIC 1 (days)"))
        ax.set_ylabel(tr("patients"))
        ax.legend(frameon=False)

    @plot("sol_treatment_flags")
    def treatment_flags(ax):
        rows = []
        for x in BLOCKS:
            t, f, d = (
                df[f"AIC {x} Traité"],
                df[f"AIC {x} TTT 1 (Oui/Non)"],
                df[f"AIC {x} date de TTT"],
            )
            used = t.ne("") | f.ne("")
            dated = np.where(d.ne(""), "date", "no date")
            rows.append(pd.DataFrame({"t": t, "f": f, "d": dated})[used])
        combos = pd.concat(rows).value_counts()
        labels = [f"{t} · {f} · {tr(d)}" for t, f, d in combos.index]
        ok = [
            (t == f == "Oui" and d == "date") or (t == f == "Non" and d == "no date")
            for t, f, d in combos.index
        ]
        y = np.arange(len(combos))
        ax.barh(y, combos.values, color=[GREY if o else RED for o in ok])
        ax.set_yticks(y, labels, fontsize=10)
        ax.invert_yaxis()
        ax.set_xscale("log")
        ax.set_xlabel(tr("aneurysms (log scale)"))
        ax.set_title("Traité · TTT 1 · date de TTT", fontsize=11)

    def bubbles(ax, listed, count, bad, xlabel, ylabel):
        table = pd.DataFrame({"x": listed, "y": count, "bad": bad})
        for (x, y), g in table.groupby(["x", "y"]):
            color = RED if g["bad"].any() else GREY
            ax.scatter(x, y, s=30 * np.sqrt(len(g)), color=color, alpha=0.7, lw=0)
            ax.annotate(
                str(len(g)),
                (x, y),
                xytext=(7, 4),
                textcoords="offset points",
                fontsize=8,
                color=color,
            )
        top = max(table["x"].max(), table["y"].max())
        ax.plot([0, top], [0, top], color=INK, lw=1, ls="--")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)

    @plot("sol_aneurysm_count")
    def aneurysm_count(ax):
        blocks = sum(df[f"AIC {x} Localisation"].ne("").astype(int) for x in BLOCKS)
        bubbles(
            ax,
            blocks,
            number(df["nb d anevrismes"]),
            wrong(log, "aneurysm_count_too_low", idx),
            tr("AIC blocks described"),
            "nb d anevrismes",
        )

    @plot("sol_relative_count")
    def relative_count(ax):
        kin = [c for c in df.columns if c.startswith("Apparenté atteint")]
        listed = sum(df[c].ne("").astype(int) for c in kin)
        bubbles(
            ax,
            listed,
            number(df["Nb apparentés atteints (1er degré)"]),
            wrong(log, "relative_count_too_low", idx),
            tr("relatives listed"),
            "Nb apparentés atteints (1er degré)",
        )

    @plot("sol_sporadic")
    def sporadic(ax):
        family = df.groupby("N°propositus")["PATIENT"].transform("size")
        evidence = (number(df["Nb apparentés atteints (1er degré)"]) > 0) | (family > 1)
        table = pd.crosstab(
            evidence.map({True: "familial evidence", False: "none"}),
            df["cas sporadique"],
        )
        x = np.arange(len(table.index))
        for k, flag in enumerate(table.columns):
            # "non" without visible evidence is valid: the relative may not be listed
            colors = [
                (RED if e == "familial evidence" else BLUE) if flag == "oui" else GREY
                for e in table.index
            ]
            ax.bar(x + (k - 0.5) * 0.4, table[flag], width=0.38, color=colors)
            for xi, v in zip(x, table[flag], strict=True):
                ax.text(
                    xi + (k - 0.5) * 0.4,
                    v,
                    str(v),
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )
        ax.set_xticks(x, [tr(e) for e in table.index])
        ax.set_ylabel(tr("patients"))
        ax.legend(
            handles=[
                Patch(color=GREY, label="cas sporadique = non"),
                Patch(color=BLUE, label="cas sporadique = oui"),
                Patch(color=RED, label=tr("oui, but familial: error")),
            ],
            frameon=False,
        )

    @plot("sol_pack_years")
    def pack_years(ax):
        packs, years = number(df["nb de paquets/jour"]), number(df["duree en annees"])
        py = number(df["nb de paquets/an"])
        smokers = packs > 0
        bad = wrong(log, "pack_years_inconsistent", idx)[smokers]
        legend_scatter(ax, (packs * years)[smokers], py[smokers], bad)
        top = 200
        ax.plot([0.1, top], [0.1, top], color=INK, lw=1, ls="--")
        ax.plot([0.1, top], [2, 20 * top], color=RED, lw=1, ls=":")
        ax.text(1.2, 60, "× 20", color=RED, fontsize=10)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("paquets/jour × années")
        ax.set_ylabel("nb de paquets/an")

    draw(out, plots)


def format_figures(out: Path) -> None:
    """The unit errors: a histogram per column, the values in another unit in red."""
    df, log = read("hard")
    swap = wrong(log, "weight_height_swap", df.index)
    plots = {}
    for name, col, error, label in (
        ("sol_height_metres", "taille (cm)", "height_in_metres", tr("in metres")),
        ("sol_weight_pounds", "poids (kg)", "weight_in_pounds", tr("in pounds")),
        (
            "sol_packs_cigarettes",
            "nb de paquets/jour",
            "packs_as_cigarettes",
            tr("in cigarettes"),
        ),
    ):

        def histogram(ax, col=col, error=error, label=label):
            values = number(df[col])
            bad = wrong(log, error, df.index)
            other = swap & ~bad if col != "nb de paquets/jour" else swap & False
            bins = np.histogram_bin_edges(values.dropna(), bins=60)
            ax.hist(
                values[~bad & ~other].dropna(), bins=bins, color=GREY, label=tr("valid")
            )
            if other.any():
                ax.hist(
                    values[other].dropna(),
                    bins=bins,
                    color=AMBER,
                    label=tr("weight ↔ height"),
                )
            ax.hist(values[bad].dropna(), bins=bins, color=RED, label=label)
            ax.set_yscale("log")
            ax.set_xlabel(col)
            ax.set_ylabel(tr("rows (log scale)"))
            ax.legend(frameon=False)

        plots[name] = histogram
    draw(out, plots)


def node(ax, xy, patient, role, color):
    box(ax, xy, 0.24, 0.2, f"{patient}\n{tr(role)}", ec=color, fs=11)


def fig_proband_chain(out: Path) -> None:
    """05846 points to 14604, a relative, instead of the index case 59149."""
    fig, axes = plt.subplots(1, 2, figsize=WIDE)
    for ax, title, targets in (
        (axes[0], tr("in the file"), {"05846": "14604", "14604": "59149"}),
        (axes[1], tr("after the fix"), {"05846": "59149", "14604": "59149"}),
    ):
        blank(ax)
        ax.set_title(title, fontsize=13, color=INK)
        where = {"05846": (0.18, 0.7), "14604": (0.18, 0.25), "59149": (0.75, 0.47)}
        node(ax, where["05846"], "05846", "relative", GREY)
        node(ax, where["14604"], "14604", "relative", GREY)
        node(ax, where["59149"], "59149", "index case", BLUE)
        for source, target in targets.items():
            wrong_link = source == "05846" and target == "14604"
            (x0, y0), (x1, y1) = where[source], where[target]
            start = (x0 + 0.125, y0) if x1 > x0 else (x0, y0 - 0.1)
            end = (x1 - 0.125, y1) if x1 > x0 else (x1, y1 + 0.1)
            arrow(ax, start, end, color=RED if wrong_link else INK, lw=2.2)
        ax.text(
            0.75,
            0.29,
            tr("N°propositus = itself"),
            ha="center",
            fontsize=10,
            color=BLUE,
        )
    fig.text(0.5, 0.04, tr("arrow: N°propositus"), ha="center", fontsize=11, color=GREY)
    save(fig, out, "sol_proband_chain" + SUFFIX[LANG])


def fig_duplicates(out: Path) -> None:
    """The two copies of a patient, exact and reformatted, the differences in red."""
    df, _ = read("hard")
    cols = [
        "PATIENT",
        "sexe",
        "date de naissance",
        "poids (kg)",
        "taille (cm)",
        "AIC 1 date de TTT",
    ]
    fig, axes = plt.subplots(2, 1, figsize=WIDE, gridspec_kw={"hspace": 0.45})
    for ax, title, lines in (
        (axes[0], tr("exact copy: drop_duplicates finds it"), (150, 1309)),
        (
            axes[1],
            tr("reformatted copy: identical once the formats are fixed"),
            (340, 3857),
        ),
    ):
        rows = df.iloc[[line - 2 for line in lines]][cols]
        cells = [
            [f"{tr('line')} {line}", *row]
            for line, row in zip(lines, rows.values.tolist(), strict=True)
        ]
        table = ax.table(
            cellText=cells, colLabels=["", *cols], loc="center", cellLoc="center"
        )
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1, 1.8)
        for k, col in enumerate(cols, start=1):
            table[0, k].set_facecolor("#e8eaed")
            if rows[col].iloc[0] != rows[col].iloc[1]:
                for r in (1, 2):
                    table[r, k].set_facecolor("#f6d5d5")
                    table[r, k].get_text().set_color(RED)
        ax.axis("off")
        ax.set_title(title, fontsize=12, color=INK)
    save(fig, out, "sol_duplicates" + SUFFIX[LANG])


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "img"
    out.mkdir(parents=True, exist_ok=True)
    global LANG
    for lang in SUFFIX:
        LANG = lang
        logic_figures(out)
        format_figures(out)
        fig_proband_chain(out)
        fig_duplicates(out)
    print(*sorted(p.name for p in out.glob("sol_*.png")), sep="\n")


if __name__ == "__main__":
    main()
