#!/usr/bin/env python3
"""Mark each slide of a deck with the corrupted files its error appears in.

A slide's heading in the Markdown names its errors, which pandoc keeps out of the
slide: `## Format: ISO date {errors="date_iso"}`. The files an error appears in are
read from the corruption logs, and the slide gets one dot per file, top right, always
in the same place: green easy_logic, blue easy, orange hard_logic, red hard. A heading
with the class `.legend` gets the legend instead.

Pandoc writes one slide per `##` heading, in order, which is how headings and slides
are matched.

Usage: mark_files.py deck.md deck.pptx   (e.g. project_solutions.md)
"""

from __future__ import annotations

import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

HERE = Path(__file__).resolve().parent
FILES = {  # level -> colour of its dot, from easy to hard
    "easy_logic": "00AB0E",
    "easy": "2B6CB0",
    "hard_logic": "DD6B20",
    "hard": "C53030",
}
EMU = 914400  # per inch
DOT, GAP, MARGIN = int(0.16 * EMU), int(0.24 * EMU), int(0.25 * EMU)
HEADING = re.compile(r"^## (.*?)(?:\s*\{(.*)\})?\s*$", re.MULTILINE)


def files_of(errors: list[str]) -> set[str]:
    """The levels whose corruption log has at least one of errors."""
    found = set()
    for level in FILES:
        log = pd.read_csv(
            HERE.parent / "data" / f"corruption_log_{level}.csv", dtype=str
        )
        if log["error"].isin(errors).any():
            found.add(level)
    return found


def shape(
    uid: int,
    x: int,
    y: int,
    w: int,
    h: int,
    geometry: str,
    fill: str = "",
    text: str = "",
) -> str:
    fill_xml = (
        f'<a:solidFill><a:srgbClr val="{fill}" /></a:solidFill>'
        if fill
        else "<a:noFill />"
    )
    body = (
        '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr" />'
        '<a:lstStyle /><a:p><a:r><a:rPr lang="en-US" sz="1000" /><a:t>'
        f"{escape(text)}</a:t></a:r></a:p></p:txBody>"
        if text
        else ""
    )
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{uid}" name="files {uid}" /><p:cNvSpPr /><p:nvPr />'
        f'</p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}" /><a:ext cx="{w}" cy="{h}" />'
        f'</a:xfrm><a:prstGeom prst="{geometry}"><a:avLst /></a:prstGeom>{fill_xml}'
        f"<a:ln><a:noFill /></a:ln></p:spPr>{body}</p:sp>"
    )


def dots(width: int, levels: set[str]) -> str:
    """One dot per level, each in its own slot, so a colour is always in one place."""
    out = []
    for k, level in enumerate(FILES):
        if level in levels:
            x = width - MARGIN - DOT - (len(FILES) - 1 - k) * GAP
            out.append(shape(9000 + k, x, MARGIN, DOT, DOT, "ellipse", FILES[level]))
    return "".join(out)


def legend(width: int) -> str:
    """The four dots in a column, each with the name of its file."""
    out = []
    for k, (level, colour) in enumerate(FILES.items()):
        x, y = width - MARGIN - int(1.25 * EMU), MARGIN + k * GAP
        out.append(shape(9000 + 2 * k, x, y, DOT, DOT, "ellipse", colour))
        out.append(
            shape(
                9001 + 2 * k,
                x + DOT + int(0.08 * EMU),
                y,
                int(1 * EMU),
                DOT,
                "rect",
                text=level,
            )
        )
    return "".join(out)


def mark(md: Path, pptx: Path) -> int:
    headings = HEADING.findall(
        re.sub(r"<!--.*?-->", "", md.read_text(), flags=re.DOTALL)
    )
    tmp = pptx.with_suffix(".pptx.tmp")
    with (
        zipfile.ZipFile(pptx) as src,
        zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst,
    ):
        width = int(
            re.search(
                r'<p:sldSz cx="(\d+)"', src.read("ppt/presentation.xml").decode()
            )[1]
        )
        slides = sorted(
            (n for n in src.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
            key=lambda n: int(re.search(r"\d+", n)[0]),
        )
        if len(slides) != len(headings):
            sys.exit(f"{len(slides)} slides but {len(headings)} headings in {md}")
        marks = {}
        for name, (title, attributes) in zip(slides, headings, strict=True):
            errors = re.search(r'errors="([^"]*)"', attributes or "")
            if ".legend" in (attributes or ""):
                marks[name] = legend(width)
            elif errors:
                marks[name] = dots(width, files_of(errors[1].split()))
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename in marks:
                text = data.decode("utf-8").replace(
                    "</p:spTree>", marks[item.filename] + "</p:spTree>", 1
                )
                data = text.encode("utf-8")
            dst.writestr(item, data)
    shutil.move(tmp, pptx)
    return len(marks)


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    md, pptx = Path(sys.argv[1]), Path(sys.argv[2])
    print(f"{pptx}: files marked on {mark(md, pptx)} slides")


if __name__ == "__main__":
    main()
