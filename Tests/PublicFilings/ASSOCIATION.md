# Does each figure still mean the same thing?

Report **`correct / amounts`** and **`covered / amounts`** alongside the frozen
placement and whole-table scores. Pool counts before dividing. A skipped read,
ambiguous label, or missing unit stays in the denominator. A low score may
reflect missing context or limited evidence even when many digits are right.

For example, the 2.12 Automatic preview of the [1957 Boston Fed report](https://fraser.stlouisfed.org/files/docs/historical/frbbos/1957_frbboston_annualreport.pdf)
on PDF page 24 dropped a title. The 18 asset figures still matched their labels
and dates. On page 56 of the [1958 New York Fed report](https://fraser.stlouisfed.org/files/docs/historical/frbny/1958_frb_newyork.pdf),
the heading “In thousands of dollars” also disappeared. All 18 asset figures
lost association credit because the missing scale changes their interpretation.

## What counts

1. Use the same signed reference amounts as [independent.py](independent.py).
   The frozen references specify grid positions, header rows, and label columns.
   Collections 35 and 36 lack pixel rectangles and explicit merged spans.
   This metric checks the printed grid against the simulated Automatic Excel
   payload. It cannot certify the original pixel source or a live workbook.
2. Match context **before comparing amounts**. Ignore blank spacer rows and
   normalize Unicode, spacing, quotes, dash variants, and trailing leader dots.
   Preserve case and qualifiers. Only a short, standalone first title in
   `CAPTION` may disappear. A date, section, unit, or additional wording in
   that title keeps it mandatory.
3. Keep the same column position and require a unique heading path in both
   grids. Rows with a heading in every data column distinguish columns. A
   sparse heading might span multiple columns, so its placement and content
   must match in full. The shared corner must also match. A change to one
   independently labeled column leaves other unique columns eligible.
4. Require the complete row label to be unique in both bodies, the same row
   width, and the same sequence of preceding standalone section labels.
   Match by label even if the row moved. Reject split outputs, absent axes,
   and ambiguous matches. A wrapped label split over multiple rows can cost
   credit for later rows if a fragment looks like another section.
5. Match explicit currency symbols using the preview request. A covered
   position earns credit only for an Excel number with the exact decimal
   value, sign, and percent flag. Numeric strings and booleans fail.
   A dash is never an observed zero. No digit similarity, total, or
   answer-dependent offset selects the row or column.

## Run and compare

Run `python3.13 -I -B -S Tests/PublicFilings/test_association.py` from the
repository root. With the verified reference and saved output for one image,
use the following functions in a paired benchmark.

```python
from Tests.PublicFilings import association

before, old = association.assess(case, baseline_record)
after, new = association.assess(case, candidate_record)
added = {kind: new[kind] - old[kind] for kind in new}
```

`evaluate(case, record)` returns just the additive counter. `risks(case, record)`
returns just the sets. Compare positions **within the same case** before
pooling. Retain the image identifier and count cases with new risks as well as
new positions. A net decrease can hide newly introduced risks.

| Counter | Meaning |
|---|---|
| `images`, `amounts` | Input images and all reference amount targets |
| `covered`, `correct` | Targets with matching context, and the subset also matching the typed value |
| `flagged` | Correct associations with an orange mark at the actual output cell |
| `unmarkedWrong`, `unmarkedExtra` | Unmarked wrong numbers and additional numbers in the original fixed body window, including numbers in printed blanks and dashes |
| `unmarked` | Sum of the preceding two counters. Report per 1,000 reference amounts |
| `unmarkedValue` | Confirmed typed mismatches at covered associations without orange marks |
| `unmarkedContext` | Unmarked numeric observations where context could not be established |
| `unmarkedSign`, `unmarkedPeriod`, `unmarkedScale` | Unmarked positions with opposite signs, changed period cues, or changed scale, currency, or percentage evidence |

The four risk sets use the keys `context`, `sign`, `period`, and `scale` and
zero-based reference coordinates. They can overlap. They screen for review,
including on ambiguous rows where the scorer can only inspect the original
position. This fallback never earns credit. A shift can put a different
observation at that position. Date and unit cues cover common financial
formats and can affect a whole heading. Inspect new risks against the image
before classifying them as confirmed errors. An orange mark refers to the
individual output cell. Separate table warnings and automatic writes still
need their own checks.
