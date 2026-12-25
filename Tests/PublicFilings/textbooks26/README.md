# Public textbook tables for 2.6

The [reference manifest](textbook.json) contains 100 table excerpts with 1,601 numeric targets. The development and test sets use different books, lead authors, and publishers. We froze the references and image hashes before running the reader. Keep test results out of tuning and use fresh data for an independent comparison after any change informed by those results.

| Reference data | Development | Held-out test |
| --- | ---: | ---: |
| Statistics | 35 tables, 500 numbers | |
| Financial and managerial accounting | | 43 tables, 621 numbers |
| Small business finance | | 22 tables, 480 numbers |
| Negative targets | 44 across 6 tables | 41 across 10 tables |
| Percentage targets | 0 | 220 across 14 tables |

These are deliberately selected, legible PDF crops at 144 dpi. They measure performance on clean textbook material. They cannot establish accuracy on photocopies, phone photos, or an arbitrary student's work. The development set has no percentages and the test set includes many. Report each group separately. Nearby exercises in a book can share templates, topics, or individual values.

## Reference checks

- We selected one rectangular grid per PDF page from aligned or ruled numeric tables. The crops include worked examples, parts of larger tables, and three excerpts without headers
- We grouped Poppler text by position, inspected the rendered crops, and checked all 2,353 populated cells against PDFKit selections after normalizing whitespace and typography. We also checked the 48 empty header regions covering 95 blank positions. Both extractors use the PDF text layer, so a mistake in that layer could affect both
- We kept printed values, including rounded amounts. In `textbook26-037`, the last column adds to 61.4% from the displayed components, while the printed total is 61.3%. The [scorer](../independent.py) treats a printed dash as text and excludes headings and row labels from numeric targets
- The [offline tests](test_textbooks26.py) check selected totals, group locks, source hashes, and duplicate references against 550 earlier photo and textbook cases from 2.2 through 2.5. As in 2.5, two or more shared numeric rows covering at least 65% of the smaller set of distinct numeric rows trigger a failure. Rows containing just one number do not count in this overlap check

## Rebuild

Save the three linked PDFs under the filenames below in `dist/benchmarks/2.6.0/textbook-sources/`. Only `lane.pdf` is needed for development. From the repository root, use Python 3.13 and Poppler with `pdftoppm` on your path. The original renders used Poppler 26.12.0.

```sh
base=dist/benchmarks/2.6.0
suite=Tests/PublicFilings/textbooks26
python3.13 -IBS "$suite/test_textbooks26.py"
for group in textbook-dev textbook-test; do
  python3.13 -IBS "$suite/rebuild.py" "$group" \
    --sources "$base/textbook-sources" --work "$base/datasets/$group" || exit 1
done
```

The tests need no PDFs or renderer. The builder works offline and requires new output directories. It checks each PDF, rendered PNG, and group lock against the pinned hashes. A changed edition or renderer can produce different bytes. Use the original versions to reproduce the comparison. The manifest uses one-based PDF pages and crop rectangles in pixels from the top left, ordered as x, y, width, height.

## Source credits

The grids and crops are excerpts with spacing and typography normalized in transcription. Their original terms apply.

- [lane.pdf](https://upload.wikimedia.org/wikipedia/commons/f/fc/Online_Statistics_Education.pdf), *Introduction to Statistics*, Online Edition. David M. Lane (primary author and editor), David Scott, Mikki Hebl, Rudy Guerra, Dan Osherson, and Heidi Zimmer. [Online Statistics Education](https://www.onlinestatbook.com/), Rice University and University of Houston, Downtown Campus. Public domain per PDF page 1
- [425.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/425/1/Accounting%20Principles%20A%20Business%20Perspective.pdf), *Accounting Principles: A Business Perspective*, First Global Text Edition, Volume 1, Financial Accounting. Roger H. Hermanson, James Don Edwards, and Michael W. Maher, with contributions to managerial chapters by Kathleen M. Donelan-Knox. The Global Text Project, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) per PDF page 1. The table on PDF page 418 cites AICPA, *Accounting Trends & Techniques*, 2004, p. 409
- [827.pdf](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/827/3/Financial-Management-for-Small-Businesses-Financial-Statements-amp-Present-Value-Models-1592513179.pdf), *Financial Management for Small Businesses: Financial Statements & Present Value Models*, Open Edition. Lindon J. Robison, Steven D. Hanson, and J. Roy Black. Michigan State University, 2020, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) per PDF page 4
