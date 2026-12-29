# Did repairing headings help?

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The candidate placed 53.1% of numbers correctly across 300 new public images. That is 5.27 percentage points above the release and 0.90 points above the preceding experiment. The smaller gain was sensitive to reader failures and to the mix of sources. Only 106 tables met the complete numeric criterion. The [release gates](PLAN-ANCHORS.md) remain unmet.

[Scores for all 900 reads](ACCURACY-ANCHORS.csv) · [Sources](../Tests/PublicFilings/README.md#collection-44) · [Reproduction](../Tests/Architecture/README.md#collection-44) · [Candidate](https://github.com/gioguidi/LocalTable/tree/be6369bc44b3745e2b59f261f2c5f85282d00585) · [Previous experiment](https://github.com/gioguidi/LocalTable/tree/44ff1576353f07c21566219ac651ac2168097da5)

## Results against the targets

We scored the typed Excel preview in Automatic mode. Placement requires the correct row, column, signed value, and percentage scale. A complete numeric table must have the right shape and every number in place with no extra numbers. All failures and fallback reads count. Times measure warmed recognition, excluding model preparation, recovery waits, conversion, and Excel interaction.

| Measure | 2.12.0 | Previous | Candidate | Gate |
| --- | ---: | ---: | ---: | ---: |
| Correct placements | 47.9% | 52.2% | 53.1% | ≥50% |
| Digital US filings, 1,033 targets | 80.8% | 80.1% | 80.2% | ≥85% |
| Classroom, 1,268 | 31.7% | 42.5% | 45.1% | ≥60% |
| Paper, 2,121 | 31.9% | 34.9% | 33.9% | ≥35% |
| Camera photos, 550 | 63.1% | 65.1% | 62.9% | ≥80% |
| International digital, 702 | 65.0% | 71.1% | 78.3% | ≥60% |
| Complete numeric tables | 97/300 | 102/300 | 106/300 | ≥120 |
| Correct placements flagged by OCR | 35.6% | 34.8% | 34.5% | ≤25% |
| Wrong or extra numbers without OCR flags per 1,000 targets | 120.5 | 108.7 | 102.6 | ≤100 |
| Median recognition | 2.02 s | 2.00 s | 2.03 s | ≤4 s |
| 95th percentile | 3.88 s | 3.88 s | 3.83 s | ≤8 s |

The paper group combines Canadian financial reports (311/590 in the candidate), Reserve Bank reports (206/497), and historical statistics (202/1,034). Excluding bank reports with recurring comparative years leaves 131/325 in the candidate, 153/325 previously, and 152/325 for the release. On 35 photographed tables the candidate achieved 344/530, compared with 356 and 345. All three builds recovered just 2/20 positions on five receipts.

## What changed in this iteration

A missing caption or split title can displace an entire table. The [new rule](../Pane/row_anchors.py) checks for recurring numeric columns on at least three printed rows. It can restore a caption or scale above the grid, or join a wrapped phrase. It keeps existing amount readings, transfers checks and warnings, and requires layout review. A competing edit, an unmatched mark, a mask, or a disputed title can veto the change.

On the 160 previously studied [development images](ACCURACY-SELECTION.md), the prototype gained 119 placements across five tables and lost 23 on one fallback, moving from 1,241 to 1,337 of 2,956 (+3.25 points). The 23 placements returned on a separate retry. They stay lost in the development count. Final safeguards restrict off-column headings, reject multiple continuations, and offer the original title where possible. These data motivated the experiment and are excluded from the new comparison.

In the fresh test, the candidate improved 23 tables over 2.12.0, tied 272, and worsened five. Compared with the previous experiment it improved seven, tied 290, and worsened three. Of 5,674 targets, 89 became correct and 38 previously correct positions were lost.

| Paired difference | Candidate vs 2.12.0 | Candidate vs previous |
| --- | ---: | ---: |
| Placement, percentage points | +5.27 [1.27, 10.12] | +0.90 [−0.82, 3.00] |
| Strict context, percentage points | +0.65 [−0.81, 2.15] | +0.51 [−0.23, 1.51] |
| Unflagged wrong or extra per 1,000 | −17.98 [−38.45, −0.55] | −6.17 [−21.38, 6.18] |
| Complete numeric tables, percentage points | +3.00 [0.32, 6.43] | +1.33 [−0.30, 3.56] |
| Net placements excluding strongest group | +129/4,406 | 0/4,972 |
| Net placements excluding strongest source | +225/5,542 | +18/5,550 |

Brackets are 95% intervals from 10,000 paired resamples of whole source URLs with seed 220. The 137 URLs include two shared photo archives. Multiple reports can share templates, authors, or comparative figures. A purposive sample cannot establish accuracy for an individual user.

### Reader interruptions and repeats

The release had three fallback reads and one failure. The previous experiment had five fallback reads and no failures. The candidate had four fallback reads and two failures. The three failures reported that Vision was still preparing. The slowest candidate call took 6.34 seconds. Preparation succeeded on all 21 warm-up calls. Sequential testing reduced competition between the tested readers but could not prevent intermittent fallback.

The [reverse-order check](../Tests/Architecture/repeat44.csv) used the two lowest image hashes in each group, 14 images and 275 targets. Both the release and the candidate placed 197 numbers on each pass. Neither had any per-image count changes. The preceding experiment moved from 193 to 197 when a 1957 Dallas earnings table ran without fallback. Equal counts cannot establish identical cell contents. This limited check leaves the primary 900 readings intact.

As a secondary check, exclude the same 15 images from all three builds whenever any reader failed or used fallback. The remaining 285 images yielded 2,593, 2,836, and 2,869 correct positions out of 5,388. **All 33 additional placements came from two tables in one [NYU chapter](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch9.pdf)**. Restoring captions in Tables 9.4 and 9.6 recovered 20 and 13 positions. The second also gained 11 strict context matches. No other placement changed on this subset. This concentration is a reason to stop adding heading rules.

## What the numbers mean

| Evidence | 2.12.0 | Previous | Candidate |
| --- | ---: | ---: | ---: |
| Right value anywhere in numeric body | 4,138 | 4,180 | 4,184 |
| Best single row shift using the answer key | 3,721 | 3,752 | 3,750 |
| Best ordered row alignment using the answer key | 3,877 | 3,908 | 3,906 |
| Right Excel cell | 2,716 | 2,964 | 3,015 |
| Right column and matching unique row label | 2,607 | 2,563 | 2,611 |
| Verified heading, label, section, and currency context | 900 | 908 | 937 |
| Full grid with text and retained dollar signs | 40 | 42 | 41 |
| Wrong or extra numbers | 1,504 | 1,304 | 1,248 |
| Of those, without an OCR cell flag | 684 | 617 | 582 |
| Without either an OCR or numeric marker | 683 | 615 | 579 |
| Correct placements with OCR flags | 967 | 1,032 | 1,040 |
| Correct placements with either marker | 975 | 1,048 | 1,056 |

The anywhere score counts repeated values only up to the number of copies observed. It does not check the location. The answer-key alignments keep columns fixed and are diagnostic upper bounds for those specific moves. They are never used to place data. The context checks are separate from physical placement and can credit a shift if labels establish the match. Only 4,622 targets have both reference axes. All 550 camera targets lack at least one, so even perfect OCR cannot earn strict context credit for them. The candidate verified 937/4,622 (20.3%) in this subset and 937/5,674 (16.5%) overall.

## Safety and review

All three builds made six simulated automatic insertion attempts each, with no table errors on those six. This gives little evidence about unattended use. Reconstructed grids remained blocked. The candidate introduced one possible sign risk, 44 scale risks, and 33 period risks against the release. Against the preceding build it introduced zero, 24, and 40, respectively. All new scale and period risks relative to that build occurred on images affected by a fallback or failure. Risk counts can overlap. They screen unflagged cells even when a table has a review warning.

In the [Vishay Precision Group example](https://companiesmarketcap.com/annual-reports/2920.ar.en.2024.pdf#page=49), both experimental builds placed −144 for deferred financing costs where 32,000 of revolving debt belonged. The whole table required review, but that cell had no OCR flag. This is a row assignment failure with a sign consequence. It illustrates the risk of clearing warnings based only on agreement about digits.

The [development confidence audit](../Tests/Architecture/confidence44.csv) found identical readings on 409 of 447 unmarked numeric errors. Even a repeat crop and another check matching the proposed number would have cleared 74 correct flags and 50 incorrect ones after excluding numeric warnings, conflicts, and retries. In a separate [crop test](../Tests/Architecture/crops44.py) on 606 marked crops, the single-line mode at confidence 90 or higher potentially gained 17 positions and lost two. It also produced 61 other wrong or out-of-target proposals. Single-word mode had no gains at that cutoff. These are US-format comparisons before Excel conversion. No additional pass or relaxed threshold shipped.

The [sidebar replay](../Tests/Architecture/review44.csv) counted 3,817 unresolved choices across 279 images. A narrower pattern filter was available for 667 choices on 128 images. The Keep button was offered for 2,579 choices. The simulation navigated these choices without accepting them or writing to Excel. It cannot measure time saved. The separate count of 4,575 distinct marked cells includes numeric cautions that may have no competing OCR reading.

The [live Excel test](../Tests/ExcelSmoke/README.md) passed on Excel for Mac 16.118.1. It checked the type and format of 5,500, a negative accounting value, and a percentage. It also checked literal text, overwrite protection, Undo, and preservation of later edits. The adapter uses Apple Events for real cell values and simulates Office.js. It does not exercise the experimental ribbon or keyboard controls in a live pane.

An isolated build verified the runtime inventory and assembled the offline installer. The test run passed 18 Swift tests, 201 JavaScript tests, and 1,488 Python tests. Two of those Python checks require the reconstructed international dataset. They passed on a separate invocation with that directory. The research build is unsigned and has no Homebrew release.

## Next decision

Keep automatic insertion conservative. Test a way to confirm one whole table's row and column boundaries from the picture before asking the user to compare individual digits. First isolate Vision startup and repeatability on the same images. Evaluate the resulting workflow by measuring corrected tables, time, and actions on unseen scans with real users. Preserve an untouched comparison set and continue counting failures.
