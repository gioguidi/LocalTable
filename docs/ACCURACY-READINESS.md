# Keep 2.12.0 as the stable release

The candidate placed **493 of 1,258 amounts (39.2%)** correctly. It met the timing targets. The entire improvement over the previous research build came from one table with a missing caption. The reader also left a wrong sign unmarked in a bank statement. These results rule out a stable 2.13 release.

[Plan fixed before scoring](PLAN-READINESS.md) · [144 primary scans](ACCURACY-READINESS.csv) · [36 repeats](../Tests/Architecture/repeat48.csv) · [Sources](../Tests/PublicFilings/README.md#collection-48) · [Reproduction](../Tests/Architecture/README.md#collection-48)

## What the three readers returned

Each reader processed the same 48 new public images. A correct placement requires the right Excel row and column, numeric type, sign, and percentage scale. A complete grid needs every amount, the right shape, and no extra numbers. It may still have text errors.

| Measure | 2.12.0 | Previous | Candidate | Target |
| --- | ---: | ---: | ---: | ---: |
| Correct placements | 389 | 470 | 493 | ≥755 |
| Overall | 30.9% | 37.4% | 39.2% | ≥60% |
| US digital reports, 149 | 63.1% | 63.1% | 63.1% | ≥85% |
| Classroom, 200 | 17.0% | 37.0% | 37.0% | ≥60% |
| Paper scans, 461 | 21.9% | 30.8% | 30.8% | ≥35% |
| Photos, 97 | 53.6% | 53.6% | 53.6% | ≥80% |
| International reports, 351 | 30.8% | 30.8% | 37.3% | ≥60% |
| Complete numeric grids | 11/48 | 13/48 | 13/48 | ≥20/48 |
| Correct placements flagged by OCR | 38.3% | 36.0% | 37.3% | <20% |
| Unmarked wrong or extra numbers per 1,000 targets | 277.4 | 244.8 | 237.7 | ≤100 |
| Warm median | 2.37 s | 2.44 s | 2.21 s | ≤4 s |
| Warm 95th percentile | 5.09 s | 4.60 s | 4.15 s | <5 s |

Each of the six groups has eight images. The paper row combines 16 scans. Relative to the release, the candidate improved from 24 to 81 correct placements on 143 Reserve Bank amounts but fell from 77 to 61 on 318 historical statistics. The previous reader matched the candidate on both. These selected examples cannot estimate typical user accuracy. For broader coverage see the [300-image study](ACCURACY-ANCHORS.md).

## Why the gain is fragile

Against 2.12.0 the change was +8.27 percentage points (95% interval +0.70 to +17.49). Against the previous reader it was +1.83 points (0.00 to +6.24), below the two-point minimum. Intervals use 10,000 resamples of the 37 source URLs. The eight photos share one URL. Related chapters can share layouts even with different URLs.

On the NOS balance sheet, the previous reader kept “Tabela 8.” and put a blank row below the headings. The candidate dropped the caption but kept the blank row. This put 23 of 24 figures in the expected positions. Twenty of them were already available elsewhere in the previous output. Neither build earned strict context credit on that table. Remove NOS and the two builds tie on all remaining images.

Excluding the strongest group against each control leaves a gain of 47 on 1,115 targets versus 2.12.0 without the banks, and zero on 907 targets versus the previous reader without the international reports.

The 470 correct placements shared by both research builds retained the same individual OCR markings. Of the 23 additional placements, 15 were flagged. The candidate left **299 wrong or extra numbers** without an OCR or conversion mark. No reader attempted an automatic write in the simulated workbook. The test offers no evidence that unattended insertion is safe.

## Did the result repeat?

The 12 prespecified images in reverse reader order contained 298 targets. The candidate reproduced all 12 placement counts (91/298), as did the release (62/298). The previous reader dropped from 91 to 86. Its fallback gained 10 on one filing, while a 7.79-second scan lost 15 on a textbook table. Retain the original results, including the slow scans.

NOS was outside the prespecified repeat. In a separate follow-up, we ran the previous reader and candidate twice each, reversing the order the second time. **All four runs scored 0/24** and kept the caption. The 23 placements in the first candidate pass did not reproduce. Neither the gain nor the observed timing difference establishes a general improvement.

## What to check in Excel

- **Signs.** In the [1959 San Francisco report](../Tests/PublicFilings/banks48/README.md), a row of dashes links “Gold certificates” to $2,455,365,575.35. Both local readings attached the last dash to the amount. The candidate produced a negative value with no individual mark. The previous reader made the same error. The release also read a minus but put the figure in a different column
- **Headers.** The risk screen identified 16 possible period errors in the 1956 Richmond assets table relative to 2.12.0. The dates matched on inspection. Capitalization of “December” differed, which made the strict heading comparison fail. The candidate and previous reader each earned strict context credit for 97 amounts overall, compared with 81 for the release
- **Units.** The screen also identified three new scale risks relative to the release. Two involved missing dollar symbols in bank reports. In a historical statistics table, the reader split the unit line and displaced rows. These screens found no new sign, period, or unit risks relative to the previous reader

## Where to focus next

Of the 765 missed placements, 259 lacked a matching typed value anywhere in the output body. Of the remaining 506, 279 were one row away, 109 were farther away in the same column, 24 had the right row but the wrong column, 28 had both axes wrong, and 66 involved repeated values with ambiguous origins. This comparison uses reference answers for diagnosis only.

Prioritize keeping captions and first data rows attached to the right headings, and detecting ambiguous dashes before an amount. Test both true negatives and separator dashes on fresh scans. Preserve the printed value and require review when sign evidence conflicts. The [previous spacing experiment](ACCURACY-GRID.md) shows why blindly shifting a whole table is risky.

## When Vision is still preparing

The routine benchmark waits for the preparation lock between scans. None of the 144 primary scans used fallback. To test contention, we separately held the lock over real recognition on six earlier images from collection 47. We selected the lowest image hash per group and ran both readers with a simulated 300 ms delay and with the lock held throughout.

| Scenario | Previous | Candidate |
| --- | ---: | ---: |
| Lock released at 300 ms, correct placements | 13/135 | 40/135 |
| Lock released at 300 ms, median | 0.83 s | 2.64 s |
| Lock held throughout, correct placements | 13/135 | 13/135 |
| Lock held throughout, median | 0.82 s | 1.42 s |

When preparation finished, the candidate used Vision on all six images. Seven additional placements came from the San Francisco earnings table and 20 from one photo. When preparation stayed busy, both readers returned five results and one failure. The candidate spent about 0.6 seconds longer waiting. No simulated insertions occurred. These [24 controlled requests](../Tests/Architecture/preparation48.csv) establish the tradeoff under forced contention. They cannot establish its frequency in everyday use.

## What stays on the branch

The [frozen candidate](https://github.com/gioguidi/LocalTable/tree/dd7853dd880be32dfc327fb36a585e68b4872999) protects unchecked figures on partial scans and joined PDFs. It also distinguishes a busy service from a missing installation and prevents a failed warmup from disabling Vision on subsequent requests.

We screened 492 archived outputs from collections 44–47 for digit-bearing cells missing a second reading on partially checked tables. All 12 affected images had a numbered caption above the amount block. In a separate [sidebar adjustment](https://github.com/gioguidi/LocalTable/commit/1db5c33e9633fe11bb16b00cd823e65ca28377ea), these captions keep a dotted line and mandatory layout review. Replaying all 12 against the previous and final sidebars reproduced the previous marks. The partial amount case is covered by controlled tests. This archive cannot establish how common it is.

Replaying the frozen OCR results for all 48 new images in Automatic and US modes changed only the two caption marks in `sr024acc-hematocrit` and `textbook48-003`. All values, conversion requests, confidence levels, and simulated write counts were unchanged. The primary CSV still represents the frozen build.

## Verification

The local build passed 18 Swift, 221 JavaScript, and 1,617 Python tests. The isolated runtime inventory and offline installer verified successfully.

The [live workbook test](../Tests/ExcelSmoke/README.md) passed on Excel for Mac 16.118.1. With worksheet highlights disabled, the simulated partial scan still required confirmation. Excel stored 5,500 as a number and changed an incompatible percentage format to General. Undo restored the original format. Overwrite protection and protection of subsequent edits also passed. This test uses real Excel cells through an adapter with simulated Office.js calls. It does not test the installed ribbon or worksheet highlight colors.

The installed 2.12.0 helper passed its registration, certificate, local HTTPS, recognition, and conversion checks. The research build was not installed.
