# Federal Reserve Bank scans, collection 40

The [eight excerpts](banks-test.json) contain **161 numeric targets from four new reports**. Earlier tests used the same districts. Interpret this as a small check on new scans in a familiar series. Keep both pages together per report. The St. Louis district table alone accounts for 80 figures and all 11 negatives, so check the result without that table too.

## Sources and interpretation

Page numbers start at the first page of the linked PDF. The original paper scans are from the Federal Reserve Bank of St. Louis archive. We normalize spaces and remove dot leaders, keep explicit zeros and empty positions, combine wrapped labels in a cell, and put spanning headings in their leftmost cell. Values stay at the printed scale.

| FRASER report | PDF page | Column headings and units |
|---|---:|---|
| [Dallas 1950](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1950_frb_dallas.pdf) | 22 | December 31 spans 1950 and 1949. Both asset columns show dollars, including an explicit zero for discounts and advances |
| Dallas 1950 | 23 | Earnings and expenses in dollars for 1950 and 1949. The reimbursement label wraps across two lines |
| [St. Louis 1964](https://fraser.stlouisfed.org/files/docs/historical/frbsl_history/annualreports/1964_frbstl_annualreport_review.pdf) | 11 | December 31, 1964 and December 31, 1963. Both asset columns show thousands of dollars |
| St. Louis 1964 | 10 | Bank counts by state on December 31. State Member, National, Nonmember Par, Nonmember Nonpar, and Total each span a 1964 count and the signed change from 1963 to 1964. The last row is an unlabeled total |
| [Kansas City 1949](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1949_frb_kansascity.pdf) | 33 | Pieces handled in 1949 and 1948. The Checks heading covers the next two rows. The Collection items row returns to the preceding indentation |
| Kansas City 1949 | 36 | Current earnings in dollars for 1949 and 1948. The last row is an unlabeled total |
| [Atlanta 1928](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1928_frbatl_annualreport.pdf) | 3 | Both dollar columns refer to December 31, 1928. The first seven figures appear in the inner column and the remaining two in the outer column |
| Atlanta 1928 | 4 | Dollars for the year ending December 31, 1928. The printed 6% belongs to the dividend label. The opening net earnings line precedes the distribution section |

Two independent transcriptions agreed on all 161 numeric targets. We resolved one additional punctuation difference by enlarging the original scan. The first Atlanta earnings figure reads `$1,693.984.79` with two decimal points. The bottom total reads `$1,693,984.79`. We keep both exactly as printed. The [fixed scorer](../independent.py) treats the first as text, so a numeric interpretation there counts as an extra number.

The [manifest](banks-test.json) records horizontal heading spans as Excel ranges. As in the digital report collection, `yearRow`, `periodCell`, `unitCell`, and body `sectionRows` use zero-based row and column indices. A null value means there is no separate heading of that kind. The locked scorer reads the original cell grid without this extra metadata.

## Sampling and checks

We took the [unused candidates](order.txt) from collection 39 in order under the [sampling rules](selection.md). Cleveland used multiple image layers. The Minneapolis URL returned HTTP 404. The Kansas City statement of condition also used multiple layers, so we used the operating volume schedule instead. Both St. Louis financial statements appear on one page. We used the asset block and a separate district schedule on the preceding page.

Two independent builds yielded identical files. The [tests](test_banks40.py) verify the hashes, native page sizes, and 40 arithmetic relationships, including the district totals in both directions. Dallas has a trimmed PDF viewing area, so its native raster is checked against the full page dimensions. The embedded search text is only a supplementary digit check. It misreads Dallas’s `11,513,022.86` as `1l,513,022.86` and zero as a letter. No new OCR or LocalTable predictions informed selection or annotation.

The [overlap checks](../archival/check_scans.py) found no matching crop hashes among 5,330 earlier images and no reused source URLs among 4,819 earlier references. No prior grid shared two distinct rows of multiple nonzero magnitudes. No equal-length sequence matched over 80% of nonzero values in order. Similar layouts may remain.

## Rebuild on macOS

Use Python 3.13, Poppler 26.12.0, and sips 316. From the repository root, run the offline tests first. The optional download fetches about 10 MB. Omit `--download` for previously saved reports. Choose a new output directory.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks40/test_banks40.py
  python3.13 -IBS Tests/PublicFilings/banks40/test_banks40.py \
    --sources dist/banks40-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks40-test --sources dist/banks40-reports --work dist/banks40-test
  (cd dist/banks40-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier benchmark inputs available, add `--prior dist/benchmarks` to the test command. The expected SHA-256 digest of `LOCK.sha256` is `3e5aeef9e47e6fa79401cf94ab9c003316d545b102a415633cee62933e572207`.
