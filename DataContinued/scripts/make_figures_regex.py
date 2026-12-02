#!/usr/bin/env python3
"""Render the illustration figures of the regular expression slides.

The text is a note from regex/data/notes.csv, so the slide shows the kind of line
the students will search: what each piece of a pattern means, what it matches in
a real note, and the difference between a greedy and a lazy quantifier.

Usage: make_figures_regex.py [outdir]   (default: ../regex/img from this script)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from slidefig import (
    AMBER,
    BLUE,
    GREEN,
    GREY,
    INK,
    MONO,
    PURPLE,
    RED,
    WIDE,
    blank,
    plt,
    save,
)

HERE = Path(__file__).resolve().parent
NOTE = (
    "Traitement : paracétamol 1 g x3/j, puis furosémide 40mg x1/j, "
    "énoxaparine 4000 UI x1/j."
)


def _highlight(ax, x0, y, text, spans, colour, fs=13):
    """Write `text` in monospace, with the characters of `spans` on a coloured band.

    The width of one character is measured on the rendered text, so the bands
    sit exactly under the matched characters whatever the font size.
    """
    t = ax.text(x0, y, text, ha="left", va="center", fontsize=fs, family=MONO)
    fig = ax.figure
    # measure at the resolution the figure is saved at: hinting makes text a few
    # per cent wider or narrower from one resolution to the other
    fig.set_dpi(plt.rcParams["savefig.dpi"])
    fig.canvas.draw()
    box = t.get_window_extent().transformed(ax.transAxes.inverted())
    char_w = box.width / len(text)
    for a, b in spans:
        ax.add_patch(
            plt.Rectangle(
                (box.x0 + a * char_w, box.y0), (b - a) * char_w, box.height,
                facecolor=colour, alpha=0.25, edgecolor="none",
            )
        )  # fmt: skip


def fig_anatomy(out: Path) -> None:
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    pieces = [
        (r"(\d+(,\d+)?)", BLUE, "a number: digits,\nmaybe a decimal comma"),
        (r"\s?", GREY, "an optional\nspace"),
        (r"(mg|g|UI|mL)", PURPLE, "one of four units\n(| means or)"),
    ]
    for x, (text, colour, label) in zip((0.25, 0.53, 0.78), pieces, strict=True):
        ax.text(x, 0.8, text, ha="center", va="center", fontsize=24, family=MONO,
                color=colour)  # fmt: skip
        ax.text(x, 0.6, label, ha="center", va="center", fontsize=11, color=colour)
    pattern = "".join(text for text, _, _ in pieces)
    matches = list(re.finditer(pattern, NOTE))
    _highlight(ax, 0.02, 0.32, NOTE, [m.span() for m in matches], GREEN, fs=12.5)
    ax.text(
        0.5,
        0.12,
        f"the matches  →  {[m.group() for m in matches]}",
        ha="center",
        fontsize=12,
        family=MONO,
        color=INK,
    )
    save(fig, out, "anatomy")


def fig_greedy_lazy(out: Path) -> None:
    """Three ways to write "a dose in parentheses", one sentence, three answers."""
    fig, ax = plt.subplots(figsize=WIDE)
    blank(ax)
    text = "paracétamol (si douleur) puis furosémide (40 mg) et kétoprofène (100 mg) le soir."
    rows = [
        (r"\(.*mg\)", "greedy: the longest match", RED),
        (
            r"\(.*?mg\)",
            "lazy: the shortest match from each start, still crosses ')'",
            AMBER,
        ),
        (r"\([^)]*mg\)", "no ')' inside: cannot cross a parenthesis", BLUE),
    ]
    ax.text(
        0.02, 0.95, "goal: the doses written in parentheses", fontsize=14, color=INK
    )
    for n, (pattern, label, colour) in enumerate(rows):
        y = 0.75 - n * 0.3
        ax.text(0.02, y + 0.07, pattern, fontsize=16, family=MONO, color=colour)
        ax.text(0.22, y + 0.07, label, fontsize=12.5, color=colour, va="bottom")
        spans = [m.span() for m in re.finditer(pattern, text)]
        _highlight(ax, 0.02, y - 0.03, text, spans, colour, fs=12.5)
        found = [text[a:b] for a, b in spans]
        ax.text(0.02, y - 0.12, f"→ {found}", fontsize=11, family=MONO, color=colour)
    save(fig, out, "greedy_lazy")


FIGURES = [fig_anatomy, fig_greedy_lazy]


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "regex" / "img"
    out.mkdir(parents=True, exist_ok=True)
    for fn in FIGURES:
        fn(out)
        print(out / f"{fn.__name__.removeprefix('fig_')}.png")


if __name__ == "__main__":
    main()
