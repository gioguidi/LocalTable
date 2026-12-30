# Do printed lines improve placement?

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The new automatic reader and the [previous experiment](https://github.com/gioguidi/LocalTable/tree/60d7ee5a7bde61b5c5723d8b4c39026950262625) produced identical results on all 96 fresh public images. The [frozen trial](https://github.com/gioguidi/LocalTable/tree/d3efb5fdca71beb0dee5cf4476643d7dea60d1ff) remains available for reproduction. We removed its extra layout rules and longer Vision allowance from the branch. We kept the manual preview and stronger checks on insertion and time budgets.

[Plan before scoring](PLAN-GEOMETRY.md) · [288 primary reads](ACCURACY-GEOMETRY.csv) · [36 repeat reads](../Tests/Architecture/repeat45.csv) · [Sources](../Tests/PublicFilings/README.md#collection-45) · [Reproduction](../Tests/Architecture/README.md#collection-45)

## What the tests measured

The same Mac ran each reader separately, rotating the order between groups. All three used the same Swift binary, local PP-OCRv5, Fin model, and Automatic conversion. Recognition saw only the image. A correct placement requires the right Excel row and column, signed numeric value, and percentage scale. A complete numeric table also needs the right shape and no extra numbers. It may still have incorrect text.

| Measure | 2.12.0 | Previous | Trial | Target |
| --- | ---: | ---: | ---: | ---: |
| Correct placements, 2,103 amounts | 803 (38.2%) | 969 (46.1%) | 969 (46.1%) | ≥50% |
| US filings, 315 | 71.4% | 77.8% | 77.8% | ≥85% |
| Classroom, 303 | 13.2% | 50.2% | 50.2% | ≥60% |
| Paper scans, 831 | 21.5% | 25.6% | 25.6% | ≥35% |
| Camera photos, 182 | 72.0% | 72.0% | 72.0% | ≥80% |
| International reports, 472 | 48.3% | 48.3% | 48.3% | ≥60% |
| Complete numeric tables | 31/96 | 34/96 | 34/96 | ≥39/96 |
| Correct placements flagged by OCR | 41.7% | 38.9% | 38.9% | ≤25% |
| Unflagged wrong or extra numbers per 1,000 targets | 182.6 | 161.2 | 161.2 | ≤100 |
| Median recognition | 2.12 s | 2.00 s | 2.07 s | ≤4 s |
| 95th percentile | 3.50 s | 3.54 s | 3.61 s | ≤8 s |

The trial needed a gain of at least two percentage points over the previous experiment. It gained zero. Comparing the trial directly with 2.12.0 gives +7.89 points (95% interval +2.62 to +14.32). That entire difference was present before this run. Seven tables improved, 88 tied, and one lost a correct placement. Excluding classroom material leaves +54/1,800. Excluding the strongest individual source leaves +136/2,044. The complete-table difference was +3.12 points (−1.19 to +8.33).

These intervals resample all cases from each of 59 source URLs together, 10,000 times with seed 220. The 16 photographs share one archive. Repeated layouts across publications, legibility selection, and different group sizes limit generalization. Government scans account for 605 amounts, of which the trial placed 104. Reserve Bank scans account for 226, of which it placed 109. Compare readers within this sample. The [previous 300 images](ACCURACY-ANCHORS.md) had a different mix.

## What changed and what stayed the same

In development we checked for repeated currency symbols in otherwise empty columns, a section name merged into the first amount row, and a wrapped label split across rows. We required matching printed lines and text observations, fresh crop verification, and layout review. Four earlier examples triggered a targeted check. They gained 55, 36, 21, and zero correct positions. Those 112 placements are exploratory. They are excluded from the new comparison.

In the fresh sample, the previous reader and the trial agreed on the saved recognition results and the Automatic and US conversions for every image. No reader failed or used fallback. All 36 preparation calls succeeded in 0.80–1.35 seconds. The recognition times above exclude preparation, recovery waits, conversion, and Excel interaction. The slowest trial read took 3.90 seconds. This run cannot show whether extending the Vision limit from 3.2 to 4 seconds would reduce intermittent failures.

The separate reverse-order check covered two preselected images per group, with 252 targets. The release repeated 58 correct positions and both experiments repeated 90. Recognition and both conversion records matched the primary reads exactly across all 36 repeats. No repeat replaced a primary result.

## Where the errors came from

| Evidence | 2.12.0 | Both research readers |
| --- | ---: | ---: |
| Right value somewhere in the numeric body | 1,596 | 1,621 |
| Best single row offset with the answer key | 1,440 | 1,465 |
| Best ordered row alignment with the answer key | 1,474 | 1,499 |
| Right value at the exact position | 803 | 969 |
| Right column and matching unique row label | 949 | 968 |
| Verified heading, label, section, and currency context | 184 | 243 |
| Complete grid including text and currency | 10 | 11 |
| Wrong or extra numbers | 814 | 675 |
| Wrong or extra with no OCR warning | 384 | 339 |
| Wrong or extra with neither OCR nor numeric warnings | 381 | 336 |
| Correct with either kind of warning | 337 | 379 |

The [displacement check](../Tests/PublicFilings/offsets.py) found 366 amounts one row away in the correct column. Each match was unique within its table. International reports contributed 161 of these matches and historical statistics contributed 137. Another 83 were farther away in the same column, 53 in another column, and 33 off on both axes. Repeated amounts left 117 ambiguous. The remaining 482 were absent as matching numbers from the scored body. A number can be missing there because of OCR, conversion, or layout. The answer-key limits cannot be used to pick a grid during recognition.

The context check can match a unique row label even after a shift. Of 257 covered targets in the trial, 243 were correct and 14 were wrong or missing. Another 1,846 targets lacked verified context. Only 1,736 of the 2,103 reference targets even have both a header and a label column. Use all 2,103 when reporting coverage.

Neither experiment added sign or period risks versus the release. Both had seven newly unflagged currency mismatches. Dollar signs were missing from four positions in [SmartFinancial](https://companiesmarketcap.com/annual-reports/1154.ar.en.2024.pdf#page=110) and three in [Atlanta’s 1964 report](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1964_frbatl_annualreport.pdf#page=3). The signed numbers matched. For Atlanta’s $42,568, the release had already omitted the dollar sign but flagged the cell. Both research readers omitted the warning as well. No reader attempted automatic insertion in either number mode. That leaves automatic write safety unmeasured on this sample.

## Can one manual shift help?

The [sidebar experiment](USAGE.md#fix-a-shifted-row-or-column) lets a user move the rest of a row left or a column up into a selected blank. It lists all changes, supports reset, and requires explicit confirmation. The source grid and totals remain at their original coordinates. The final write checks every converted cell against the preview, including cells outside the shift.

In the [simulated replay](../Tests/Architecture/README.md#optional-shift-audit) on the 96 trial outputs, 63 images offered 440 possible shifts. **62 improved placement, 116 made it worse, and 262 tied.** With the answer key, the best single shift or no change would improve eight tables by at most 50 positions, or 46 if no previously correct placement could be lost. In the 300 older development images, 119 of 1,462 choices helped and 514 hurt. These are diagnostic bounds. Human success, effort, and time saved are unknown. Manual actions earned no recognition credit.

## Final branch checks

The [retained build](https://github.com/gioguidi/LocalTable/tree/2cbc9c4e5214ad03a0971a944b6470effd99e4fd) uses the previous recognition code. A clean stage passed the integrity check and built the offline installer. Replaying all 96 saved results through the final sidebar reproduced the previous build’s conversion requests, typed payloads, OCR flags, review levels, and automatic write decisions in Automatic and US modes. This replay bypasses recognition and does not measure scan time.

The test run passed 18 Swift, 208 JavaScript, and 1,520 Python tests. The [live workbook check](../Tests/ExcelSmoke/README.md) on Excel for Mac 16.118.1 read back 5,500, ($42.50), and 12.5% after a confirmed left shift. Undo restored the original cells and number formats. Overwrite protection and preservation of later edits also passed. The test simulated the picture, conversion, and Office.js connection. It used the real pane handlers and Excel cells. It did not load the research ribbon button.

## Next experiment

Test whether a user can confirm the first numeric row for a whole table by comparing the picture and grid side by side. Measure complete tables, correct cells lost, time, and actions on fresh scans. A single misplaced row affects more numbers than an isolated bad digit. Keep the original grid and all warning thresholds until there is evidence that a replacement is safer.
