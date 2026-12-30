# When a line of print is only part of a heading

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The new spacing check gained no correct placements and lost 17 against the previous research build. We removed it. A correct number and a clear gap above it still cannot tell us whether two lines of heading text belong in the same Excel row.

[Plan before recognition](PLAN-GRID.md) · [144 primary reads](ACCURACY-GRID.csv) · [36 repeats](../Tests/Architecture/repeat47.csv) · [Public sources](../Tests/PublicFilings/README.md#collection-47) · [Reproduction](../Tests/Architecture/README.md#collection-47)

## Results

A correct placement means the signed value, percentage scale, and Excel row and column all matched. A complete numeric grid also needs the right shape and no extra numbers. It may still have text errors. The test used Automatic conversion, with no user edits.

| Measure | 2.12.0 | Previous | Trial | Target |
| --- | ---: | ---: | ---: | ---: |
| Correct placements | 554/1,282 | 693/1,282 | 676/1,282 | ≥770 |
| Overall | 43.2% | 54.1% | 52.7% | ≥60% |
| Digital US filings, 120 | 86.7% | 86.7% | 86.7% | ≥85% |
| Classroom, 201 | 16.9% | 65.7% | 65.7% | ≥60% |
| Paper scans, 409 | 18.1% | 22.7% | 18.6% | ≥35% |
| Camera photos, 177 | 54.8% | 54.8% | 54.8% | ≥80% |
| International reports, 375 | 65.3% | 71.2% | 71.2% | ≥60% |
| Complete numeric grids | 11/48 | 13/48 | 12/48 | ≥20 |
| Correct placements flagged by OCR | 30.3% | 33.5% | 33.1% | <20% |
| Wrong or extra without an OCR mark per 1,000 | 159.1 | 143.5 | 150.5 | ≤100 |
| Warm median | 2.22 s | 2.24 s | 2.36 s | ≤4 s |
| 95th percentile | 3.62 s | 3.48 s | 4.89 s | <5 s |

The [frozen trial](https://github.com/gioguidi/LocalTable/tree/8133620cb36e67fc10d79798be21d14f4c410280) lost 1.33 percentage points against the [previous reader](https://github.com/gioguidi/LocalTable/tree/16872651ff77ec11957e726e824518d4ad6d8497). The minimum gain was two points. All 676 correct placements in the trial were already correct. On these retained positions the trial cleared zero flags and added one. The lower overall flag rate reflects the loss of previously correct positions.

## What went wrong

The trial found repeated right edges and bands of ink before grouping the words. It checked the proposed physical boundaries on up to six additional Tesseract crops, preserved the existing numeric strings and verification regions, and required manual review. Five deliberately selected earlier examples showed why this seemed promising. The test on new images showed what the approach missed.

On those five development images the prototype placed 194/194 after the previous reader placed 20/194. An informal rerun of the frozen trial without checking preparation between scans yielded only 26/194. It did not record fallback state, so the cause is unknown. A separate isolated rerun with the readiness check and no fallback reproduced 194/194. None of those five images enters the 48-image comparison, which checked readiness between scans.

Only three primary recognition records changed compared with the previous reader.

- In `sr019-ages`, “Number of women” wraps onto two lines inside a single ruled heading. The trial gave each line its own row. Placement dropped from 18/18 to 1/18
- In `manitou-p002`, division names wrap above the periods. The reference has two heading rows, the previous reader gave one, and the trial gave three. Both placed zero amounts correctly. The trial introduced 36 period and 36 unit warnings in the diagnostic screen, with overlap between categories
- In `ny1966-assets`, the trial used the fallback reader. It added three unit risks. Both readers missed the required positions. This single run cannot establish what caused fallback

The risk screen looks for possible mistakes without an individual OCR mark. If we also count conversion warnings as marks, 201 wrong or extra numbers remained unmarked in the release, 181 in the previous reader, and 190 in the trial. It can flag many positions under a single displaced header. Compared with 2.12.0, both research builds also introduced one period risk in a classroom table. No new sign risk appeared. None of the three builds attempted automatic insertion in the simulated workbook. This sample gives no evidence that automatic insertion is safe.

## How much is layout costing?

| Measure | 2.12.0 | Previous | Trial |
| --- | ---: | ---: | ---: |
| Matching numeric copies anywhere in the body | 1,110 | 1,122 | 1,126 |
| Best single row offset per table using answers | 965 | 999 | 997 |
| Best ordered row alignment using answers | 991 | 1,025 | 1,029 |
| Correct column and unique matching row label | 730 | 757 | 750 |
| Correct with strict label, heading, section, and currency context | 182 | 232 | 232 |
| Complete with normalized text and no omitted dollar signs | 0 | 1 | 1 |
| Wrong or extra numbers | 584 | 454 | 475 |
| Wrong or extra without an individual OCR warning | 204 | 184 | 193 |

The previous reader found 1,122 of the 1,282 values somewhere in the body. Of 429 displaced copies, 203 were exactly one row off, 57 were farther away in the same column, four changed columns only, 69 changed both axes, and 96 were ambiguous because of duplicates. The other 160 were absent as matching numbers from the scored body. The two rows using answers are diagnostic limits. Neither can choose a layout during real recognition.

The trial retained 1,118 available copies, gained eight, and lost four. Moving headings across the reference body boundary can change these counts. There is no evidence that the extra copies improved digit recognition.

## Repeatability and uncertainty

Three isolated checkouts shared the same Swift binary, Fin model, local PP-OCRv5, and Tesseract assets. They ran sequentially on the same Mac, rotating order across source groups. The 36 preparation calls succeeded in 0.84 to 2.74 seconds. Warm times exclude preparation, conversion, recovery waits, and Excel interaction. No primary read failed. One used fallback. Among the 47 images without fallback in any build, the trial still lost 17 placements. The slowest trial read took 6.26 seconds.

The reverse-order repeat used the two lowest image hashes in each group. All 36 recognition outputs and both associated conversion records matched their primary counterparts exactly. Of 332 positions, the release placed 124 and both research builds placed 163. The repeat did not include every changed image.

Resampling 36 source URLs with replacement 10,000 times using seed 220 gave a 95% interval of −4.66 to 0.00 percentage points against the prior reader. No source or group contributed a positive change. Excluding the single affected table leaves a tie.

Compared with the release, seven tables improved, 40 tied, and one got worse. The difference was +9.52 points (interval +1.52 to +20.54). Of 140 gained placements, 125 had a matching copy available elsewhere in the original body. There were 18 lost positions. Leaving out the classroom group leaves +24 placements on 1,081 targets. Leaving out the strongest single source leaves +84 on 1,244. The earlier reader had already achieved a larger lead over the release on these images.

These are deliberately chosen examples. Five chapters of one textbook, repeated report formats, and a single photo archive limit independence. The results cannot predict accuracy for a new user.

## Which boundary matters?

A separate [four-way test](../Tests/Architecture/geometry/README.md#collection-47) ran after the comparison. AI reviewers marked approximate gutters on the 48 public images using the reference grids without seeing the predictions. We compared four combinations of cuts. Wherever a grid could be formed, we used the same single-line Tesseract reader and Automatic number conversion. A missing grid earned zero placements. This isolated reader has no Vision or multi-reader reconciliation. Results are diagnostic and cannot be added to the product scores.

| Images and targets | Pixel cuts | Rows supplied | Columns supplied | Both supplied |
| --- | ---: | ---: | ---: | ---: |
| All 48 images, 1,282 targets | 217 | 314 | 377 | 722 |
| Both axes detected, 40 images, 1,072 targets | 217 | 314 | 352 | 608 |
| Missing at least one axis, 8 images, 210 targets | 0 | 0 | 25 | 114 |

Use the middle row for a direct comparison. The first projection could not detect columns in eight tables. Supplying only rows cannot earn credit on those eight. On the 40 tables with both axes, supplying rows gained 97 net positions, columns gained 135, and both gained 391. Even providing both lost one previously correct position. The effects interact. On seven historical scans with both axes, correcting either axis alone yielded just one correct placement out of 207. Correcting both yielded 93.

Of 1,282 reference positions, 939 had a unique predicted rectangle overlapping at least half the combined area. Only 592 of those boxes had the right column index and 381 had both indices right. Even a strong physical overlap is insufficient to identify the right Excel address. The [full breakdown](../Tests/Architecture/geometry/axes47.csv) includes all eight missing-axis cases.

## What to try next

Start with the intact amount rows already available to the stronger reader. Treat a multi-line header as a single region until a rule or shared alignment across the columns supports separate tiers. Match each body column to its heading and each numeric row to its label jointly. Compare the resulting addresses with the original while preserving every disputed amount and its crop. The isolated Tesseract reader still missed 560 positions with both axes supplied, so keep the stronger existing readings.

Develop against the published boundary annotations. Before scoring new tables, freeze the parser and choose examples containing both wrapped headings and true multi-tier periods. Require fewer lost correct placements as well as a positive net gain. Track heading accuracy, complete tables, signed amounts, and unflagged errors. Only consider relaxing a warning when the very same correctly placed cells need fewer checks without introducing silent errors.

## Branch checks

After primary scoring, we [removed the trial](https://github.com/gioguidi/LocalTable/commit/550c6117f5dfb6325841ef08822e3cd7cbdd7efd) and kept a separate [stacked-date safeguard](https://github.com/gioguidi/LocalTable/commit/c16a1290956287c308853084c3a1d21802815109). When a date is verified using two crops in the first row, the layout is frozen before later steps can reuse its masks or checks on a different row. This is a preventive change found by code review. It receives no accuracy credit in the comparison above.

The final branch code passed 18 Swift, 215 JavaScript, and 1,586 Python tests. An isolated build verified the runtime inventory and assembled the offline installer. The installed 2.12.0 helper passed its local registration, certificate, HTTPS, OCR, and conversion checks. The research build was not installed or tested in a live workbook.

A separate [post-fix regression run](../Tests/Architecture/guard47.csv) checked the code kept on the branch. Recognition and both conversions matched the previous reader on 47 images. On `sf1957-earnings` the fallback ran, splitting the table into two and placing 7/18 instead of 14/18. The first run stands at **686/1,282 (53.5%)**. It triggered no automatic writes. This is a regression check on already scored data.

On a targeted repeat of both bank images that encountered fallback, the previous reader, trial, and final branch all reproduced the previous reader's original outputs without fallback. All three placed 14/18 on `sf1957-earnings` and 0/20 on `ny1966-assets`. The latter still missed the opening title and units. These repeats support investigating intermittent fallback separately from layout errors. They do not replace any score above.
