# pdf-raised-numbers

Stop pypdf from gluing footnote numbers and fractions to the number in front of them.

A PDF has no "superscript" flag, only small text placed a little higher. When it directly follows a digit, plain text
extraction joins the two:

| On the page | `page.extract_text()` | With this module |
|---|---|---|
| 1 ½ % written as 1<sup>1/2</sup>% | `11/2%` | `1 1/2%` |
| 30<sup>2</sup> days (footnote 2) | `302 days` | `30 2 days` |
| 10<sup>6</sup> units | `106 units` | `10 6 units` |

In contracts and invoices that changes the meaning of the text, and nothing warns you.

## Use it

Copy [`pdf_raised_numbers.py`](pdf_raised_numbers.py) into your project. It needs pypdf and nothing else.

```python
from pypdf import PdfReader
from pdf_raised_numbers import extract_text, find_joins

page = PdfReader("contract.pdf").pages[0]
print(extract_text(page))              # a space between the number and the raised number
print(extract_text(page, mark="^"))    # 10^6, 30^2: clearer for a language model
for place in find_joins(page):         # only list the risky places
    print(place)
```

Command line: `python pdf_raised_numbers.py contract.pdf`

## What it does not do
- It can't tell a footnote from a power. It only shows that a raised number starts there.
- Only a digit after a digit is separated. `m²` and `H₂O` stay as they are.
- Lowered numbers (`12₁₀`) are not separated.
- Checked on generated PDFs and on a page printed from Edge. Text raised with the PDF operator `Ts` (text rise) is not
  tested.
- Scanned pages have no text, so there is nothing to fix.

## Tests
`python -m unittest discover -s tests` (9 tests, checked with pypdf 7.4.2 on Python 3.12, plus a PDF printed from Edge)

## More Python tools
Free: [python-file-tools](https://github.com/chaboss-work/python-file-tools), a folder organizer and a bulk renamer.
Paid ($9): [Python Automation Starter Pack](https://3d-room.exz.info/p/python-automation-pack) with a CSV cleaner,
an Excel report builder, a duplicate finder and a site monitor.

## License
MIT
