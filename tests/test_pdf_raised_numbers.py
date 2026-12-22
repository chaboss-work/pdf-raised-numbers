import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pdf_raised_numbers as prn  # noqa: E402

WIDTH = 0.556     # width of a Helvetica digit, in em


def pdf(*streams):
    writer = PdfWriter()
    for stream in streams:
        page = writer.add_blank_page(612, 792)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
        content = DecodedStreamObject()
        content.set_data(stream.encode())
        page[NameObject("/Contents")] = writer._add_object(content)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def line(*pieces):
    """pieces: (text, size, rise). Each piece starts exactly where the one before it ends (digits only)."""
    x, parts = 72.0, []
    for text, size, rise in pieces:
        parts.append(f"BT /F1 {size} Tf 1 0 0 1 {x:.2f} {700 + rise} Tm ({text}) Tj ET")
        x += len(text) * WIDTH * size
    return "\n".join(parts)


def first_page(stream):
    return PdfReader(io.BytesIO(pdf(stream))).pages[0]


# From py-pdf/pypdf#4632: letter-spaced text, then a raised 1/2 where the last glyph ends.
X = 72 + 11 * 12.285 + 30 * 0.11
CONTRACT = (f"BT /F1 11 Tf .11 Tc 1 0 0 1 72 700 Tm (bear interest at the rate of 1) Tj ET\n"
            f"BT /F1 7 Tf 0 Tc 1 0 0 1 {X:.2f} 704 Tm (1/2) Tj ET\n"
            f"BT /F1 11 Tf .11 Tc 1 0 0 1 {X + 9.73:.2f} 700 Tm (% per month) Tj ET\n")


class RaisedNumbersTest(unittest.TestCase):
    def test_pypdf_still_glues_them(self):
        """If pypdf fixes the issue, this test tells us the tool is no longer needed."""
        self.assertIn("11/2%", first_page(CONTRACT).extract_text())

    def test_fraction(self):
        self.assertEqual(prn.extract_text(first_page(CONTRACT)), "bear interest at the rate of 1 1/2% per month")

    def test_footnote_mark(self):
        page = first_page(line(("30", 11, 0), ("2", 6.5, 4)))
        self.assertEqual(page.extract_text(), "302")
        self.assertEqual(prn.extract_text(page), "30 2")

    def test_power_with_a_custom_mark(self):
        page = first_page(line(("10", 11, 0), ("6", 7, 4)))
        self.assertEqual(prn.extract_text(page, mark="^"), "10^6")

    def test_scaled_matrix(self):
        """Many PDF writers use font size 1 and put the real size into the matrix."""
        stream = ("BT /F1 1 Tf 11 0 0 11 72 700 Tm (30) Tj ET\n"
                  f"BT /F1 1 Tf 6.5 0 0 6.5 {72 + 2 * WIDTH * 11:.2f} 704 Tm (2) Tj ET")
        self.assertEqual(prn.extract_text(first_page(stream)), "30 2")

    def test_normal_text_is_unchanged(self):
        for pieces in ([("12", 11, 0), ("34", 11, 0)],        # one number in two pieces
                       [("12", 11, 0), ("34", 7, 0)],         # small caps style, same baseline
                       [("30", 11, 0), ("2", 6.5, -3)]):      # lowered, as in chemistry
            page = first_page(line(*pieces))
            self.assertEqual(prn.extract_text(page), page.extract_text())
            self.assertEqual(prn.find_joins(page), [])

    def test_letters_are_not_touched(self):
        stream = ("BT /F1 11 Tf 1 0 0 1 72 700 Tm (m) Tj ET\nBT /F1 7 Tf 1 0 0 1 81.2 704 Tm (2) Tj ET")
        page = first_page(stream)
        self.assertEqual(prn.extract_text(page), page.extract_text())

    def test_only_the_mark_is_added(self):
        page = first_page(CONTRACT)
        self.assertEqual(prn.extract_text(page, mark=""), page.extract_text())
        join, = prn.find_joins(page)
        self.assertEqual((join.raised, page.extract_text()[join.position:][:3]), ("1/2", "1/2"))

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.pdf"
            path.write_bytes(pdf(line(("7", 11, 0)), CONTRACT))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(prn.main([str(path)]), 1)
            self.assertIn("page 2: ...interest at the rate of 1|1/2", out.getvalue())
            path.write_bytes(b"not a pdf")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(prn.main([str(path)]), 2)


if __name__ == "__main__":
    unittest.main()
