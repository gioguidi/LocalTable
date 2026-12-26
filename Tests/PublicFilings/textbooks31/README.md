# Business and quantitative textbooks, collection 31

This [test set](textbook.json) contains **40 public table excerpts with 671 numeric targets**, including 66 percentages and 21 negative values. Seven textbooks supply five tables each. Two agricultural business teaching guides supply the other five. The sample covers accounting, business decisions, household finance, statistics, and economics.

| Source PDF | Tables | Numeric targets | Negative | Percentages |
| --- | ---: | ---: | ---: | ---: |
| [Economics for Life: Real-World Financial Literacy](https://storage.downloads.libretexts.org/pdf/biz-142017/Full.pdf) (`lit.pdf`) | 5 | 35 | 0 | 24 |
| [Financial Accounting 1e](https://storage.downloads.libretexts.org/pdf/biz-26147/Full.pdf) (`lum.pdf`) | 5 | 41 | 0 | 0 |
| [Managerial Accounting](https://storage.downloads.libretexts.org/pdf/biz-26010/Full.pdf) (`mlum.pdf`) | 5 | 98 | 5 | 0 |
| [Modern Management of Small Businesses](https://2012books.lardbucket.org/pdfs/modern-management-of-small-businesses.pdf) (`management.pdf`) | 5 | 128 | 4 | 0 |
| [Finance for Managers](https://2012books.lardbucket.org/pdfs/finance-for-managers.pdf) (`manfin.pdf`) | 5 | 81 | 3 | 42 |
| [Beginning Statistics](https://2012books.lardbucket.org/pdfs/beginning-statistics.pdf) (`stats.pdf`) | 5 | 76 | 0 | 0 |
| [Theory and Applications of Microeconomics](https://2012books.lardbucket.org/pdfs/theory-and-applications-of-microeconomics.pdf) (`theory.pdf`) | 5 | 76 | 0 | 0 |
| [Farm-direct Marketing #6: Financial Management](https://extension.oregonstate.edu/sites/extd8/files/documents/pnw206.pdf) (`oregon.pdf`) | 3 | 84 | 4 | 0 |
| [Farm Business School, South Asia handbook](https://www.fao.org/4/i2137e/i2137e00.pdf) (`farmer.pdf`) | 2 | 52 | 5 | 0 |

## How we selected the pages

We chose titles for subject coverage, availability, and usable PDF text. For each title we screened pages for clusters of at least two lines with multiple spaced fields, each line containing at least one numeric field, with four or more numeric fields across the cluster. We allowed up to two intervening lines. This produced 765 candidate pages across the nine titles, including some equations and numbered lists.

We shuffled each title's sorted candidate pages separately using Python 3.13 and `random.Random(31).shuffle`. We took the first eligible excerpts in that order, one per page. The manifest records the candidate lists and reasons for skipping 17 pages in the reviewed prefixes. We required at least four numeric targets in an identifiable table or contiguous excerpt. We excluded ambiguous number grouping, formulas in place of tables, and repeated versions of the same exercise. We discarded two other candidate books after detecting duplicated examples from earlier collections.

The [tests](test_textbooks31.py) replay selection from those lists. Title choice, table boundaries, and eligibility involved judgment. No product output informed those decisions. Keep the reader and [scorer](../independent.py) fixed for the initial evaluation. After using results to tune a reader, treat this collection as regression data.

## Reference conventions

- We used the printed cells, preserving blanks, signs, original precision, and printed discrepancies. Case `textbook31-020` retains a one-unit difference in each printed gross profit. Case `textbook31-033` includes blanks from an exercise
- We joined lines within a cell, kept distinct ruled header tiers separate, and placed spanning labels in the first column of their span. We retained section rows and omitted empty spacer lines. Indentation within a description does not create a column. Isolated accounting symbols stay with the amount
- We exclude leading header rows and identifier columns from numeric scoring. These include line numbers, household IDs, and years used as row keys. Prices, quantities, percentages, and both rows of numeric frequency pairs remain eligible. The second row of date and tenor headings within case `textbook31-001` stays in the grid as text
- The scorer treats dashes, numbers with literal footnote markers, and phrases containing units as text. It reads percentages only when printed on the value. Case `textbook31-017` shows the percent sign in the headers. Its body retains the printed decimal numbers
- The sample contains 304 logical rows. Nine grids include joined physical lines, seven have multiple header tiers, five have section labels, and five have no leading header. The widest table has 14 columns

## Verification and limits

We checked all 40 crops visually. Poppler and macOS PDFKit agreed on all 1,193 populated cells after normalizing whitespace and typography. We checked word coverage and whole-crop character counts, including grids with 222 blank positions. Both libraries use the same PDF text layer. A rendered symbol can differ from its text encoding, especially the mean symbol in `textbook31-026`.

The tests compare source hashes and URLs with 40 earlier PDF files, and image hashes and keys with 1,420 previous photo and textbook cases. With the full local archive they also compare against 4,050 historical image hash entries and 3,539 structured references through the primary and replication sets for 2.8. We check exact numeric sequences, [overlapping numeric rows](../photo_checks.py), and repeated pairs of labeled amounts. We found no matches under those rules. Revisions that change labels and numbers can evade detection.

The sample deliberately mixes layouts and uses a cap per book. Four books share the 2012books archive's typography. Some cases share scenarios or repeat values within a table. Only six tables contain negative targets. Report book and table counts alongside cell-level results. These clean PDF crops include illustrative transactions and cannot estimate performance on arbitrary photos, physical scans, or student submissions.

## Rebuild locally

Save the nine linked PDFs with the specified filenames in `dist/textbooks31-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. The first command checks the manifest, selection order, geometry, and lock using Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks31/test_textbooks31.py
work=dist/textbook31-test
python3.13 -IBS Tests/PublicFilings/textbooks31/rebuild.py textbook-test \
  --sources dist/textbooks31-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks31/test_textbooks31.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive. Without it, numeric overlap checks use 1,200 earlier grids available in repository manifests.

Use a new output directory. The [builder](rebuild.py) checks all PDF hashes and uses the [existing extraction and line joining routines](../textbooks29/rebuild.py). Publisher updates and Poppler version changes can prevent byte-for-byte reproduction. Poppler can print `no word list` for blank or image-only pages in the source files. Check the final lock.

PDF pages start at one. Crop coordinates give x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list gives physical lines to append to the preceding row. The `sections` list gives logical section rows after joining. Both lists use zero-based indexes.

## Credits and terms

The repository stores only metadata, hashes, and code. Keep the crops and transcriptions local. Consult source-specific terms and page-level credits before reuse.

- `lit.pdf` by Donald T. Wargo, Temple University via LibreTexts. [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)
- `lum.pdf` and `mlum.pdf` by Lumen Learning via LibreTexts. The compilations list [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), respectively, with individual page credits
- `management.pdf`, `manfin.pdf`, `stats.pdf`, and `theory.pdf` from the [2012books archive](https://2012books.lardbucket.org/), preserved by Andy Schmitz. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). The archived editions omit the original author and publisher credits by request
- `oregon.pdf` by Timothy Delbridge, Pacific Northwest Extension, PNW 206. Revised May 2016, Oregon State University, Washington State University, and University of Idaho
- `farmer.pdf` by the Food and Agriculture Organization of the United Nations, *Training of Farmers Programme, South Asia, Handbook*, Bangkok, 2011. RAP publication 2011/06B
