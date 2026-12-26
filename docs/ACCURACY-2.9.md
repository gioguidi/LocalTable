# LocalTable 2.9 accuracy study

**The 2.9.0 candidate placed 2,009 of 3,015 numbers correctly on 200 new public tables.** That is 117 more than [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1) and 87 more than [revised 2.8](https://github.com/gioguidi/LocalTable/tree/034d816b6e2646de7f0188193e009421cb29f4aa). The improvement over 2.6.1 was 3.88 percentage points, below the eight required for release. Homebrew remains on 2.6.1.

Use the preview for financial work. The candidate made fewer unmarked mistakes, but only 38 of the 200 tables also matched the text and headings. A lower error count on these images does not establish that automatic imports are safe.

[Scores for each table](ACCURACY-2.9.csv) · [Sources and reconstruction](../Tests/PublicFilings/README.md#collection-31) · [Reader design](DEVELOPMENT.md) · [Previous study](ACCURACY-2.8.md)

## Primary comparison

Each column covers the same 200 tables. We counted a number only if the preview would write an Excel number with the correct value, sign, and percentage scale. A correctly spelled number stored as text earns no credit.

| Measure | 2.6.1 | Revised 2.8 | 2.9 | Target |
| --- | ---: | ---: | ---: | ---: |
| Correct number in the printed position | 62.8% | 63.7% | **66.6%** | ≥75% |
| Correct number anywhere in the body | 81.9% | 82.6% | **83.2%** | ≥85% |
| Correct row and column counts | 68.5% | 69.5% | **73.0%** | ≥88% |
| Every number in place and dimensions correct | 35.5% | 38.0% | **41.0%** | ≥55% |
| Correct numbers marked for review | 32.2% | 32.4% | 33.0% | ≤18% |
| Unmarked mistakes per 1,000 numeric positions | 89.9 | 88.9 | **77.3** | ≤25 |
| Median scan time | 1.67 s | 1.65 s | 1.70 s | ≤3 s |
| 95th percentile | 3.12 s | 3.09 s | 3.14 s | ≤6 s |
| Slowest | 4.88 s | 4.55 s | 3.73 s | ≤9 s |

The 95% paired intervals for the gain in placement were **+1.72 to +6.54 points** over 2.6.1 and **+0.91 to +5.42 points** over 2.8. The gain held up when removing the single largest contributor to each comparison (+3.35 and +2.34 points). Excluding all paper scans reduced the gains to +2.46 and +0.78 points.

## Where it helped

| Printed numbers in the right cell | 2.6.1 | Revised 2.8 | 2.9 |
| --- | ---: | ---: | ---: |
| [40 digital annual reports](../Tests/PublicFilings/filings31/README.md) | 524/703 | 534/703 | 548/703 |
| [80 paper scans](../Tests/PublicFilings/scans31/README.md) | 633/1,225 | 633/1,225 | 706/1,225 |
| [30 photographed tables](../Tests/PublicFilings/photos31/README.md) | 241/359 | 248/359 | 248/359 |
| [10 photographed receipts](../Tests/PublicFilings/photos31/README.md) | 4/57 | 15/57 | 15/57 |
| [40 textbook tables](../Tests/PublicFilings/textbooks31/README.md) | 490/671 | 492/671 | 492/671 |
| All inputs | 1,892/3,015 | 1,922/3,015 | 2,009/3,015 |

Most of the gain came from putting recognized numbers under the right headings. Compared with 2.8, the candidate recovered just 17 additional amounts anywhere in the body. Seven tables accounted for all 87 additional placements. Six were scanned schedules. Placement on the scans increased from 51.7% to 57.6%. Across the whole sample, correct negative amounts rose from 119 to 136 of 191.

Compared with 2.6.1, 14 tables gained correct numbers. No previously correct numeric position was lost. One new wrong position was marked for review. There were no newly unmarked wrong positions. These are sample results, and two positions did regress in the earlier [development controls](#checks-before-the-comparison).

## Errors and warnings

| First pass | 2.6.1 | Revised 2.8 | 2.9 |
| --- | ---: | ---: | ---: |
| Correct numbers with a warning | 609 | 622 | 663 |
| Wrong numbers at expected positions | 418 | 410 | 364 |
| Of those, no cell warning | 271 | 268 | 233 |
| Text instead of a number | 309 | 295 | 291 |
| Missing or blank | 396 | 388 | 351 |
| Extra numbers outside expected positions | 236 | 226 | 202 |
| Share of unmarked output numbers correct, including extras | 75.8% | 76.5% | 79.6% |
| Every number and dimensions correct | 71 | 76 | 82 |
| Whole table correct, including text | 32 | 37 | 38 |
| Simulated automatic insertions | 1 | 1 | 1 |
| Incorrect simulated automatic insertions | 0 | 0 | 0 |

**The review burden grew.** Of the 117 additional correct placements over 2.6.1, 42 were marked. Among figures already correct, nine lost a warning and 21 gained one. The candidate showed 1,691 unmarked body numbers. Of those, 1,346 were correct, 233 were wrong, and 112 were extra. An unmarked number can still belong to a table that requires review.

**Row alignment is the next priority.** Of 233 unmarked errors at expected numeric positions, 224 were in the 54 tables with incorrect dimensions. Of those mistakes, 211 were in tables with too many or too few rows. The 146 tables with the right dimensions placed 1,922 of 2,219 numbers correctly. The remaining 54 placed 87 of 796. This breakdown uses the reference answer after scoring. It cannot tell the reader which layouts to trust during a scan.

We checked a possible shortcut after scoring. In 27 tables the width was right and the height differed by one row. We used the **known reference height** to shift every output row by one, aligning the bottom edges. This would recover 226 positions but break 71 previously correct ones. It would improve 17 tables and hurt five. We excluded this experiment from the product and all scores. A future repair needs evidence of where a row went missing or split, especially when it happens in the middle of a statement.

All three versions failed to read one photographed table (`photo31-001`). Its four amounts stayed in the denominator. The same one textbook example qualified for automatic insertion in each version. One successful simulation provides little evidence about risk.

## Reversed order check

We repeated all 200 inputs with each group’s reader order reversed. The 2.9 preview values, warnings, and simulated writes matched the first pass on every image. Revised 2.8 also reproduced its first pass. In 2.6.1 a fallback on one paper scan (`634450-assets`) changed the grid. On that scan the candidate gained six correct placements and lost two compared with the repeat of 2.6.1.

| Same 200 inputs | 2.6.1 | Revised 2.8 | 2.9 |
| --- | ---: | ---: | ---: |
| Correctly placed numbers | 1,888 | 1,922 | 2,009 |
| Unmarked errors at expected numeric positions | 273 | 268 | 233 |
| Correct numbers flagged | 607 | 622 | 663 |
| Median scan time | 1.84 s | 1.67 s | 1.68 s |
| 95th percentile | 3.60 s | 3.05 s | 3.11 s |
| Slowest | 4.96 s | 4.33 s | 4.18 s |

The repeat gain was 4.01 points over 2.6.1 and 2.89 points over revised 2.8. Both runs count the same single failed photo. The primary comparison above remains the estimate of improvement.

## What changed

One omitted title can move every amount by a row, even when OCR read each digit correctly. The main goal was to put the right number under the right heading. The reader now uses the positions of printed lines, repeated numeric edges, and the original cell crops to check a proposed repair.

- Restore missing titles above year columns and keep wrapped captions together
- Separate fused year columns, reunite detached currency signs, and combine fragments only when the printed figures support a common grid
- Check thin strips above photographed tables against the printed border and keep row-spanning cells intact
- Offer additional reviewed conversions for grouped amounts and spaced decimals. Calculations may support a proposal, but never supply missing digits
- Resolve some false warnings when the only difference is a measured vertical border, independently visible in another row in the same column

The checks use existing local readers. They require no new model, internet connection, or background task. Reconstructed layouts and uncertain number formats still require confirmation. Real redactions, ambiguous signs, and conflicting readings should be checked against the source.

## Evaluation plan

Before running the candidate, we set the minimum release gain at **eight percentage points over 2.6.1** on numbers placed correctly. We also required further improvement over revised 2.8, gains across sources, a substantial drop in unmarked errors, no new incorrect automatic writes on the comparison or older controls, acceptable speed, and no open critical security findings. The more ambitious targets are 90% correct placement, 95% recovered anywhere, 96% exact dimensions, 80% correct numeric grids, at most 8% of correct numbers flagged, and at most five unmarked mistakes per 1,000 figures.

We reserved [200 new public images](../Tests/PublicFilings/README.md#collection-31). Separate collectors selected and checked the examples without seeing LocalTable outputs. Reader changes used previously evaluated material and invented regression cases only. We checked image hashes against 4,050 previous images. Different images can still share publishers, layouts, and archive conventions.

The three readers use the same local models, image bytes, and scorer. We rotated the order for each source and reversed it for a repeat. A retry of the same image measures stability and adds no independent observations. We scored each input separately, including failures. We estimated differences with 10,000 paired resamples grouped by document or photograph. Results by source and sensitivity to large contributors matter because a single header can move dozens of figures together.

**Scoring.** The main measure counts an Excel number at its exact printed coordinates in Automatic mode with the correct sign and percentage scale. A string of correct digits gets no credit. The separate recovery measure counts occurrences in the body regardless of coordinates, matching repeated amounts only once each. A correct numeric grid also needs the right dimensions. Whole-table accuracy additionally scores labels and headings. A red or orange cell is marked. An unmarked wrong number can still be in a table whose layout warning prevents insertion. Automatic writes in the benchmark are simulated.

**Timing.** We timed the local recognition call on a warmed Apple M1 Pro. The timer stops before sidebar replay, Excel number conversion, and workbook insertion. The production deadline remains eight seconds. Large documents, cold starts, and different Macs can take longer.

## Limits and reproduction

The scans are legible, upright excerpts from one historical archive, two per issuer. They have no searchable text layer. The digital reports and teaching material were rendered from PDFs. The photo sample includes 32 crops without headers, 13 with only two rows, one negative amount, and no explicit percentages. Two photos contribute 126 of its 416 figures. The source mix, the absence of a second independent transcription for the scans, and recurring document styles limit generalization. New comparisons should reserve new sources.

Rebuild [collection 31](../Tests/PublicFilings/README.md#collection-31) with the pinned hashes. The local readers used the optional PP-OCRv5 files. See the [position scorer](../Tests/PublicFilings/independent.py), [paired comparison](../Tests/PublicFilings/compare.py), [recovery and flags](../Tests/PublicFilings/quality.py), and [unmarked output check](../Tests/PublicFilings/readiness.py).

The [first-pass CSV](ACCURACY-2.9.csv) has one row per image and build. Filter to one build before summing. Divide the sum of `placed` by the sum of `amounts` for placement and the sum of `markedCorrect` by the sum of `placed` for review burden. `unmarkedWrong` excludes `unmarkedExtra`. A `long` or `short` row count means too many or too few rows, respectively. Group by `cluster` to keep pages from a common document together. The CSV contains counts and timings only, with no source images or OCR text.

## Checks before the comparison

We rescanned 157 older public examples with revised 2.8 and the 2.9 candidate. These controls deliberately include likely beneficiaries and prior simulated writes. **They cannot estimate real-world accuracy.**

| Selected controls | Images | Revised 2.8 correct | 2.9 correct |
| --- | ---: | ---: | ---: |
| Headings, schedules, and photos | 46 | 76/646 | 515/646 |
| Other financial grids, number formats, and border warnings | 49 | 648/1,107 | 1,053/1,107 |
| Earlier automatic insertions | 62 | 792/801 | 792/801 |

On the 95 targeted examples, 846 positions improved and two regressed. Unmarked mistakes at numeric positions fell from 248 to 19. Of the positions already correct, 49 lost an unnecessary flag and 42 gained one. New correct positions sometimes need review. In an annual report example, Automatic preserved the ambiguous reading `583.411` as text. Forcing US conversion produced `583.411` instead of the printed `583,411`. The table required review in both modes.

The 62 controls produced the same 60 simulated automatic writes with both builds. Every written amount was correct. Both builds substituted the letter `x` for `×` in one label. A small sample of successful writes does not establish safety for unattended use.

A disposable workbook in Excel 16.118.1 verified numeric types, visible formats, literal text, overwrite prevention, Undo, and protection for edited cells. The test exercises the write path with known input. It does not drive the ribbon or certify the registered Office.js transport.

We built and checked both the standard package and the offline package with the optional models. Each configuration passed 852 Python, 176 JavaScript, and 18 Swift tests. The two configurations exercise the same tests.
