#!/usr/bin/env python3
"""Render the illustrations of the DataCuration introductory slides.

- generation: how the fake cohort is made, from the real statistics of the exercise
  text to the clean file, then to the three corrupted files the students clean;
- family: how a family tree is grown and its relatives named;
- correlation: how the variables are tied together (weight from height, tobacco and
  alcohol by rank), drawn from the clean file itself.

Each figure is written in English (name.png) and in French (name_fr.png).

Usage: make_figures.py [outdir]   (default: img/ next to this script)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))  # slidefig, shared with the other deck

from slidefig import (
    AMBER,
    BLUE,
    GREY,
    INK,
    MONO,
    RED,
    WIDE,
    arrow,
    blank,
    box,
    plt,
    save,
)

# the figures are drawn in English, then in French for project_presentation_fr.md
LANG = "en"
SUFFIX = {"en": "", "fr": "_fr"}
FR = {
    "1. Real\nstatistics": "1. Statistiques\nréelles",
    "averages,\ndistributions,\ncorrelations\nof a real cohort": "moyennes,\ndistributions,\ncorrélations\nd'une cohorte\nréelle",
    "2. Simulate a\nclean cohort": "2. Simuler une\ncohorte propre",
    "3. Inject errors:\nfour files": "3. Injecter des erreurs :\nquatre fichiers",
    "family trees": "généalogies",
    "birth dates": "dates de naissance",
    "weight, height": "poids, taille",
    "risk factors": "facteurs de risque",
    "aneurysms": "anévrismes",
    "fake patients,\nevery value valid": "patients fictifs,\naucune erreur",
    "logical only": "logiques seules",
    "logical + parsing": "logiques + parsing",
    "{n} kinds of logical error": "{n} types d'erreurs logiques",
    "{n} logical + {p} parsing": "{n} logiques + {p} de parsing",
    "all errors: {n} kinds": "toutes : {n} types d'erreurs",
    "index case": "cas index",
    "1 up": "1 ↑",
    "2 up": "2 ↑",
    "1 down": "1 ↓",
    "2 down": "2 ↓",
    "Grow the tree": "Construire l'arbre",
    "3 generations up, their other children,\nand descendants of the index case": "3 générations au-dessus, leurs autres enfants,\net les descendants du cas index",
    "Choose who is affected": "Choisir qui est atteint",
    "so the numbers of affected relatives\nmatch those of the real cohort": "pour que le nombre d'apparentés atteints\ncorresponde à la cohorte réelle",
    "Name every relative": "Nommer chaque apparenté",
    "from the path to the common ancestor:\n2 up and 2 down is a cousin germain": "par le chemin jusqu'à l'ancêtre commun :\n2 ↑ puis 2 ↓, c'est un cousin germain",
    "Enrol some of them": "En inclure certains",
    "with the index case as their proband;\na few healthy ones come for screening": "avec le cas index comme propositus ;\nquelques sains viennent pour un dépistage",
    "aneurysm": "anévrisme",
    "in the cohort": "dans la cohorte",
    "height (cm)": "taille (cm)",
    "weight (kg)": "poids (kg)",
    "Weight from height\nweight = BMI × height²": "Poids déduit de la taille\npoids = IMC × taille²",
    "1. Correlated bell curves": "1. Gaussiennes corrélées",
    "2. Same ranks, real distributions": "2. Mêmes rangs, vraies distributions",
    "years of smoking": "années de tabagisme",
    "alcohol (g/week)": "alcool (g/semaine)",
}


def tr(text: str) -> str:
    return FR[text] if LANG == "fr" else text


def panel(ax, x, y, w, h, ec, fc="white"):
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.008,rounding_size=0.015",
            facecolor=fc,
            edgecolor=ec,
            linewidth=1.8,
        )
    )


def header(ax, x, y, text, color, mono=False):
    ax.text(
        x,
        y,
        text,
        ha="center",
        va="center",
        fontsize=12,
        color=color,
        weight="bold",
        family=MONO if mono else None,
    )


def kinds(level: str) -> int:
    """Number of kinds of error injected in cohort_raw_<level>.csv, from its log."""
    log = pd.read_csv(HERE.parent / "data" / f"corruption_log_{level}.csv")
    return log["error"].nunique()


def fig_generation(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    header(ax, 0.09, 0.91, tr("1. Real\nstatistics"), AMBER)
    header(ax, 0.29, 0.91, tr("2. Simulate a\nclean cohort"), BLUE)
    header(ax, 0.7075, 0.91, tr("3. Inject errors:\nfour files"), RED)

    # 1. what is known about the real cohort
    box(
        ax,
        (0.09, 0.42),
        0.15,
        0.42,
        tr("averages,\ndistributions,\ncorrelations\nof a real cohort"),
        ec=AMBER,
        fs=11,
    )

    # 2. fake patients that follow these statistics
    panel(ax, 0.29, 0.42, 0.19, 0.68, BLUE)
    steps = [
        "family trees",
        "birth dates",
        "weight, height",
        "risk factors",
        "aneurysms",
    ]
    for k, step in enumerate(steps):
        ax.text(
            0.21, 0.67 - k * 0.09, f"•  {tr(step)}", ha="left", va="center", fontsize=11
        )
    ax.text(
        0.29,
        0.15,
        tr("fake patients,\nevery value valid"),
        ha="center",
        va="center",
        fontsize=10.5,
        color=BLUE,
        style="italic",
    )

    # 3. corrupted copies: easy or hard, with or without parsing errors
    easy, hard = kinds("easy_logic"), kinds("hard_logic")
    columns = (0.575, 0.84)
    rows = (0.56, 0.22)
    header(ax, columns[0], 0.77, tr("logical only"), INK)
    header(ax, columns[1], 0.77, tr("logical + parsing"), INK)
    cells = (
        (0, 0, "easy_logic", tr("{n} kinds of logical error").format(n=easy)),
        (
            0,
            1,
            "easy",
            tr("{n} logical + {p} parsing").format(n=easy, p=kinds("easy") - easy),
        ),
        (1, 0, "hard_logic", tr("{n} kinds of logical error").format(n=hard)),
        (1, 1, "hard", tr("all errors: {n} kinds").format(n=kinds("hard"))),
    )
    for row, col, name, count in cells:
        x, y = columns[col], rows[row]
        panel(ax, x, y, 0.25, 0.26, RED)
        ax.text(
            x,
            y + 0.04,
            name,
            ha="center",
            va="center",
            fontsize=13,
            color=RED,
            weight="bold",
        )
        ax.text(x, y - 0.05, count, ha="center", va="center", fontsize=11.5)

    arrow(ax, (0.39, 0.42), (0.443, rows[0]), lw=2.5)
    arrow(ax, (0.39, 0.42), (0.443, rows[1]), lw=2.5)

    save(fig, out, "generation" + SUFFIX[LANG])


def person(ax, x, y, sex, label, affected=False, enrolled=False, index=False):
    """Pedigree convention: square for a man, circle for a woman, filled if affected."""
    face = RED if affected else "white"
    edge = INK if enrolled or index else GREY
    lw = 3.2 if enrolled or index else 1.6
    r = 0.35
    if sex == "M":
        ax.add_patch(Rectangle((x - r, y - r), 2 * r, 2 * r, fc=face, ec=edge, lw=lw))
    else:
        ax.add_patch(Circle((x, y), r, fc=face, ec=edge, lw=lw))
    if label:
        ax.text(
            x,
            y - 0.55,
            label,
            ha="center",
            va="top",
            fontsize=10.5,
            weight="bold" if index else None,
            color=RED if index else INK,
            linespacing=1.1,
        )


def fig_family(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax, xlim=(0, 24.3), ylim=(0, 10))
    ax.set_aspect("equal")
    line = {"color": GREY, "lw": 1.6, "zorder": 0}

    def children(x, y, kids, below_label=False):
        """A drop from (x, y) to a bar, and a tick down to each child."""
        bar = y - 1.8
        ax.plot([x, x], [y - (1.5 if below_label else 0), bar], **line)
        ax.plot([min(kids + [x]), max(kids + [x])], [bar, bar], **line)
        for k in kids:
            ax.plot([k, k], [bar, y - 2.7 + 0.35], **line)

    def couple(a, b, y, kids):
        ax.plot([a, b], [y, y], **line)
        children((a + b) / 2, y, kids)

    g = [9.0, 6.3, 3.6, 0.9]
    couple(1.8, 4.2, g[0], [1.2, 4.8])
    couple(8.4, 10.8, g[0], [7.8, 11.4])
    couple(4.8, 7.8, g[1], [5.4, 7.6])
    children(1.2, g[1], [1.2], below_label=True)
    children(5.4, g[2], [5.4], below_label=True)

    person(ax, 1.8, g[0], "M", "grand-père\npaternel")
    person(ax, 4.2, g[0], "F", "grand-mère\npaternelle")
    person(ax, 8.4, g[0], "M", "grand-père\nmaternel")
    person(ax, 10.8, g[0], "F", "grand-mère\nmaternelle")
    person(ax, 1.2, g[1], "M", "oncle\npaternel")
    person(ax, 4.8, g[1], "M", "père")
    person(ax, 7.8, g[1], "F", "mère", affected=True, enrolled=True)
    person(ax, 11.4, g[1], "F", "tante\nmaternelle")
    person(ax, 1.2, g[2], "F", "cousine germaine\npaternelle", affected=True)
    person(ax, 5.4, g[2], "F", tr("index case"), affected=True, index=True)
    person(ax, 7.6, g[2], "M", "frère", enrolled=True)
    person(ax, 5.4, g[3], "M", "fils")

    # the path that names the cousin: up to the common ancestors, then down
    for x, y, text in (
        (4.8, g[1], tr("1 up")),
        (2.0, g[0] + 0.05, tr("2 up")),
        (1.2, g[1], tr("1 down")),
        (1.2, g[2], tr("2 down")),
    ):
        ax.text(x + 0.5, y + 0.45, text, fontsize=10.5, color=AMBER, weight="bold")

    steps = [
        (
            tr("Grow the tree"),
            tr(
                "3 generations up, their other children,\nand descendants of the index case"
            ),
        ),
        (
            tr("Choose who is affected"),
            tr("so the numbers of affected relatives\nmatch those of the real cohort"),
        ),
        (
            tr("Name every relative"),
            tr(
                "from the path to the common ancestor:\n2 up and 2 down is a cousin germain"
            ),
        ),
        (
            tr("Enrol some of them"),
            tr(
                "with the index case as their proband;\na few healthy ones come for screening"
            ),
        ),
    ]
    for k, (title, text) in enumerate(steps):
        y = 9.2 - k * 2.05
        ax.text(
            14.2,
            y,
            f"{k + 1}  {title}",
            ha="left",
            va="center",
            fontsize=12.5,
            weight="bold",
            color=BLUE,
        )
        ax.text(
            14.75, y - 0.8, text, ha="left", va="center", fontsize=11, linespacing=1.2
        )

    person(ax, 14.6, 0.6, "F", "", affected=True)
    ax.text(15.2, 0.6, tr("aneurysm"), va="center", fontsize=10.5)
    person(ax, 17.9, 0.6, "F", "", enrolled=True)
    ax.text(18.5, 0.6, tr("in the cohort"), va="center", fontsize=10.5)
    save(fig, out, "family" + SUFFIX[LANG])


def fig_correlation(out: Path) -> None:
    clean = pd.read_csv(HERE.parent / "data" / "cohort_clean.csv")
    fig, axes = plt.subplots(
        1, 3, figsize=WIDE, gridspec_kw={"width_ratios": [1, 1, 1], "wspace": 0.35}
    )

    ax = axes[0]
    ax.scatter(
        clean["taille (cm)"], clean["poids (kg)"], s=3, color=BLUE, alpha=0.35, lw=0
    )
    ax.set_xlabel(tr("height (cm)"))
    ax.set_ylabel(tr("weight (kg)"))
    ax.set_title(tr("Weight from height\nweight = BMI × height²"), color=BLUE)

    # tobacco and alcohol: each drawn from its own real distribution, then paired by rank
    smokers = clean[clean["nb de paquets/jour"] > 0]
    years = smokers["duree en annees"].to_numpy()
    alcohol = smokers["quantite alcool par semaine (g)"].to_numpy()
    rng = np.random.default_rng(1)
    rho = 0.6  # stronger than the real ones (0.03 to 0.20), to be visible
    z = rng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], len(years))

    ax = axes[1]
    ax.scatter(z[:, 0], z[:, 1], s=3, color=GREY, alpha=0.5, lw=0)
    ax.set_xlabel("score 1")
    ax.set_ylabel("score 2")
    ax.set_title(tr("1. Correlated bell curves"), color=AMBER)

    def by_rank(latent, values):
        out = np.empty_like(values)
        out[np.argsort(latent)] = np.sort(values)
        return out

    ax = axes[2]
    ax.scatter(
        by_rank(z[:, 0], years),
        by_rank(z[:, 1], alcohol),
        s=3,
        color=AMBER,
        alpha=0.5,
        lw=0,
    )
    ax.set_xlabel(tr("years of smoking"))
    ax.set_ylabel(tr("alcohol (g/week)"))
    ax.set_title(tr("2. Same ranks, real distributions"), color=AMBER)
    save(fig, out, "correlation" + SUFFIX[LANG])


FIGURES = (fig_generation, fig_family, fig_correlation)


def main() -> None:
    global LANG
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "img"
    out.mkdir(parents=True, exist_ok=True)
    for lang, suffix in SUFFIX.items():
        LANG = lang
        for fn in FIGURES:
            fn(out)
            name = fn.__name__.removeprefix("fig_") + suffix
            print(out / f"{name}.png")


if __name__ == "__main__":
    main()
