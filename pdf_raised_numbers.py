#!/usr/bin/env python3
"""pdf-raised-numbers: stop pypdf from gluing fractions and footnote marks to the number before them.

    python pdf_raised_numbers.py contract.pdf      list every place where two numbers are glued

    from pdf_raised_numbers import extract_text
    text = extract_text(page)                      "1 1/2%" instead of "11/2%"

A raised, smaller number (a fraction, a footnote mark, a power) often starts exactly where the number
before it ends, so page.extract_text() returns "1" + "1/2" as "11/2" and "30" + "2" as "302".
This module looks at the font size and the baseline of each piece and puts a separator between them.
Tested with pypdf 7.4. MIT license. https://github.com/chaboss-work/pdf-raised-numbers
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Any

__version__ = "0.1.0"
MAX_SIZE_RATIO = 0.85     # a raised mark is clearly smaller than the text it belongs to
MIN_RISE = 0.12           # and its baseline is higher, as a share of the bigger font size
MAX_RISE = 1.0            # more than one line up is another line, not a raised mark


@dataclass
class Join:
    """One place where a raised number touches the number before it."""
    before: str           # the last characters of the normal text
    raised: str           # the raised text
    position: int         # index in the text returned by extract_text(page, mark="")

    def __str__(self) -> str:
        return f"...{self.before}|{self.raised}"


def _size_and_baseline(cm: Any, tm: Any, font_size: float) -> tuple[float, float]:
    """Font size and height on the page, with the text matrix and the page matrix applied."""
    scale_tm = (tm[2] ** 2 + tm[3] ** 2) ** 0.5
    scale_cm = (cm[2] ** 2 + cm[3] ** 2) ** 0.5
    return abs(font_size) * scale_tm * scale_cm, tm[4] * cm[1] + tm[5] * cm[3] + cm[5]


def _read(page: Any, mark: str) -> tuple[str, list[Join]]:
    pieces: list[tuple[str, float, float]] = []

    def visitor(text: str, cm: Any, tm: Any, font: Any, font_size: float) -> None:
        if text:
            pieces.append((text, *_size_and_baseline(cm, tm, font_size)))

    page.extract_text(visitor_text=visitor)
    result, joins, length = "", [], 0
    previous: tuple[str, float, float] | None = None
    for text, size, baseline in pieces:
        if previous and previous[0][-1].isdigit() and text[0].isdigit():
            _, base_size, base_line = previous
            rise = baseline - base_line
            if size < base_size * MAX_SIZE_RATIO and base_size * MIN_RISE < rise < base_size * MAX_RISE:
                joins.append(Join(previous[0][-25:].replace("\n", " "), text.strip()[:25], length))
                result += mark
        result += text
        length += len(text)
        previous = (text, size, baseline)
    return result, joins


def extract_text(page: Any, mark: str = " ") -> str:
    """page.extract_text() with `mark` between a number and the raised number after it.

    Use mark="^" if your documents contain powers: 10^6 is safer to parse than 10 6.
    """
    return _read(page, mark)[0]


def find_joins(page: Any) -> list[Join]:
    """The places on this page where pypdf glues two numbers."""
    return _read(page, "")[1]


def main(argv: list[str] | None = None) -> int:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    parser = argparse.ArgumentParser(prog="pdf-raised-numbers", description=__doc__.split("\n", 1)[0])
    parser.add_argument("files", nargs="+")
    parser.add_argument("--version", action="version", version=__version__)
    code = 0
    for path in parser.parse_args(argv).files:
        try:
            pages = PdfReader(path).pages
            found = [(number, join) for number, page in enumerate(pages, 1) for join in find_joins(page)]
        except (OSError, PyPdfError) as error:
            print(f"{path}: cannot read: {error}")
            code = 2
            continue
        print(f"{path}: {len(pages)} pages, {len(found)} glued numbers")
        for number, join in found:
            print(f"  page {number}: {join}")
        if found:
            code = max(code, 1)
    return code


if __name__ == "__main__":
    sys.exit(main())
