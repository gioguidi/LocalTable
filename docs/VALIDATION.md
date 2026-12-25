# LocalTable 2.6 validation

**Version 2.6 helps identify risky figures. We could not reproduce a broad recognition gain.** On a repeat of all 275 new tables, both versions placed the same 3,276 of 4,169 amounts correctly. Version 2.6 flagged 16 additional wrong numbers and a net eight additional correct numbers. All 16 came from three photographs with the wrong grid dimensions.

Keep Auto-insert off for financial statements and check the row labels and years first. In the repeat, 111 of 121 unmarked wrong figures were on grids whose dimensions differed from the printed table. A whole table can require manual review even if individual cells have no marks.

## First run and repeat on the same 275 tables

We fixed the inputs, scoring rules, and both readers before testing. In the first run, 2.5 went first. Eight reads failed in a cluster of five photographs and three textbook examples. Several reported that Apple Vision was preparing. We retained the failures and repeated **every** image without tuning. In the repeat, 2.6 went first for filings and photos, and 2.5 went first for scans and textbooks. The repeat checks stability on the same sample.

| Measure | First 2.5 | First 2.6 | Repeat 2.5 | Repeat 2.6 |
| --- | ---: | ---: | ---: | ---: |
| Correct amount in the printed cell | 76.4% | 78.1% | 78.6% | 78.6% |
| Correct amount anywhere in the body | 84.0% | 86.0% | 86.0% | 86.0% |
| Negatives in position, out of 428 | 329 | 337 | 341 | 341 |
| Correct grid dimensions | 220 | 226 | 227 | 227 |
| Correct dimensions and all amounts | 151 | 152 | 153 | 153 |
| Entire table, including text and blanks | 59 | 57 | 58 | 58 |
| Wrong numbers in expected cells | 217 | 225 | 216 | 216 |
| Wrong numbers without a cell flag | 147 | 121 | 137 | 121 |
| Unmarked errors per 1,000 targets | 35.3 | 29.0 | 32.9 | 29.0 |
| Extra numbers outside target cells | 138 | 147 | 139 | 139 |
| Share of correct amounts flagged | 25.7% | 27.3% | 26.3% | 26.5% |
| Simulated automatic writes / erroneous | 8 / 0 | 8 / 0 | 8 / 0 | 8 / 0 |
| Failed reads | 8 | 0 | 0 | 0 |
| Warm median / 95th percentile / maximum (s) | 2.17 / 4.98 / 14.67 | 1.73 / 2.95 / 10.70 | 1.78 / 3.00 / 4.82 | 1.80 / 3.21 / 5.89 |

In the first run, 69 of the 71 extra correct positions came from the eight failed reads. The other two came from a table where 2.5 lacked a second reading. One position on that table became newly wrong without a flag. Automatic insertion was blocked. Two previously exact tables picked up label or heading errors. On repeat, both versions missed those same two tables, and neither introduced a new unmarked error relative to the other.

The first gain was 1.70 percentage points (95% interval +0.08 to +3.73 points, 10,000 paired resamples of 124 documents and photo files). Excluding the most influential book left +0.48 points. Grouping all photos as one source gave an interval of 0.00 to +3.78 points. These intervals describe variation between sources and cannot account for changes in machine load. The repeat gained zero positions and lost zero.

## Where it works

The same number of targets matched in both versions in each group on repeat. Figures below use the 2.6 repeat. All examples are public crops selected for testing. We used no personal screenshots or generated images for these measurements.

| Source | Tables | Correct numbers | Complete tables | Unmarked wrong numbers |
| --- | ---: | ---: | ---: | ---: |
| [Annual reports](../Tests/PublicFilings/filings26/README.md) | 75 | 1,197/1,372 (87.2%) | 11 | 38 |
| [Scanned paper](../Tests/PublicFilings/scans26/README.md) | 70 | 433/710 (61.0%) | 12 | 59 |
| [Camera photos](../Tests/PublicFilings/photos26/README.md) | 65 | 668/986 (67.7%) | 10 | 17 |
| [Textbook exercises](../Tests/PublicFilings/textbooks26/README.md) | 65 | 978/1,101 (88.8%) | 25 | 7 |

The scans come from one historical archive, and the exercises come from two books. The photographs use new files from the same public collection as earlier versions. Template overlap remains possible. We checked image hashes against 2,130 earlier examples. Short, readable crops cannot establish performance on whole pages or arbitrary phone photos.

## What the warnings mean

On repeat, ten previously correct figures gained warnings, and two lost them. No wrong number lost a warning. A missing second pass can now mark all the unverified figures in a table. This caught ten wrong numbers in a single photo and marked seven correct numbers in another.

Among flagged numeric results at known positions, **45 of 376 red** and **50 of 587 orange** were wrong. Red puts conflicts and unconfirmed figures first. Both colors matter. This comparison excludes other cells, including labels, missing amounts, and extra values. Only eight tables attempted an automatic write in each version. That gives little evidence about unattended use.

We aimed for a repeatable four-point gain across sources. We also targeted at least 75% placed correctly, 87% found anywhere, 85% correct dimensions, 55% with all amounts, and 20% exact tables. The repeat met the placement, all-amounts, and exact-table thresholds. Dimensions reached 82.5%. The rate of unmarked errors met the limit of 40 per 1,000 targets. Correct figures flagged exceeded the 20% goal. Both runs met the three-second median and five-second 95th percentile goals for 2.6. The first missed the nine-second maximum.

## Earlier examples and development

These examples informed the design. Keep them separate from the independent comparison.

| Measure | 550 earlier, 2.5 | 550 earlier, 2.6 | 135 development, 2.5 | 135 development, 2.6 |
| --- | ---: | ---: | ---: | ---: |
| Correct positions | 6,107/8,378 | 6,300/8,378 | 1,288/1,864 | 1,288/1,864 |
| Entire table correct | 83 | 89 | 26 | 26 |
| Wrong numbers without a cell flag | 452 | 310 | 115 | 99 |
| Correct numbers flagged | 1,639 | 1,704 | 359 | 359 |
| Simulated automatic writes / erroneous | 14 / 1 | 14 / 1 | 3 / 0 | 3 / 0 |

Of the 193 added correct placements on older tables, 126 were in textbooks. A previously observed erroneous automatic write remained. An early run also lost a cell warning when the second reader was unavailable. We added the single-reading safeguard and replayed all 685 earlier and development outputs in Automatic and US modes. Only the warning coordinates changed. We then locked the final code before either version processed the 275 unseen tables.

We tested two smaller layout models on 270 older tables. SLANet_plus matched 140 grid shapes and SLANet matched 124. The existing 2.5 preview matched 203, and its Fin model alone matched 189. These counts measure dimensions only. Neither alternative shipped.

## How to reproduce and interpret the results

- Follow the [public comparison instructions](../Tests/PublicFilings/README.md#version-26). Use Automatic number conversion. Each target must be an Excel number at the printed coordinates with its sign and percentage scale intact. A number returned as text misses the target
- Position-independent matching counts repeated values only as often as printed. An additional diagnostic requires unique row and column labels. Only 1,769 positions qualified on repeat, of which 1,657 matched in each version. Spanning headings limit coverage
- The benchmark sends only image pixels to the reader and simulates the Excel host. Recognition times on an Apple M1 Pro with macOS 27.3.1 exclude initial preparation, conversion, and workbook writes
- In Excel 16.118.1, a separate disposable workbook passed tests for numeric types, leading zeros, literal formula-like text, accounting and percentage formats, overwrite protection, Undo, and preservation of edits. We opened the fixture after Excel finished starting and ran the test in the background. The adapter simulates Office.js selection and does not verify the ribbon visually

The timed image runs used [the frozen candidate](https://github.com/gioguidi/LocalTable/commit/8de5c732608a978a55a0f469b5c1d6fd04059660). A subsequent CodeQL check prompted a change to how the payment-schedule parser skips whitespace before a rate. The release check compares both number modes on all saved candidate outputs, including the repeat. This checks conversion and review decisions separately from OCR timing.

See the [2.5 validation](VALIDATION-2.5.md) and [2.5 independent comparison](https://github.com/gioguidi/LocalTable/releases/tag/v2.5.0).
