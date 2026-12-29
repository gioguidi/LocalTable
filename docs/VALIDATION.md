# LocalTable 2.6.1 validation

For later tests on different public documents, see the [2.12 release evaluation](ACCURACY-2.12.md), [2.13 comparison](ACCURACY-2.13.md), [2.14 development results](ACCURACY-2.14.md), [2.15 layout tests](ACCURACY-2.15.md), and [2.16 numeric row checks](ACCURACY-2.16.md).

**Check the headings and years before trusting the digits.** In the second paired run, both versions put 2,947 of 4,747 numbers in the correct Excel cell. Only 45 of 370 tables matched completely. Keep Auto-insert off for financial statements.

We aimed for a larger 2.7 release. The candidate missed the accuracy goals, and one proposed shortcut hid a wrong amount on a scan. We removed that rule. Version 2.6.1 keeps the column review workflow, stricter checks for conflicting figures, and limited layout and number repairs. The new tests do not establish an overall accuracy gain.

## Results and targets

We selected 500 public table images. We used 130 for development and kept the other 370 out of development until the code, inputs, and scoring rules were fixed. We ran those 370 through each version twice. After the safety changes, we ran the final build once more on the same images. That last run is a regression check. See the [original comparison](#original-blind-comparison) for both runs, including failures.

| Measure | 2.6.0 repeat | 2.6.1 rescan | Goal |
| --- | ---: | ---: | ---: |
| Amounts in the correct cell | 62.1% | 62.1% | ≥86% |
| Amounts anywhere in the body | 75.5% | 75.5% | ≥92% |
| Exact grid dimensions | 72.7% | 72.7% | ≥92% |
| Exact grid and all amounts | 35.9% | 35.9% | ≥70% |
| Entire table correct | 12.2% | 12.2% | ≥40% |
| Negative amounts in the correct cell | 78.7% | 78.7% | ≥92% |
| Correct numbers flagged | 29.5% | 29.9% | ≤17% |
| Unmarked precision | 83.3% | 83.4% | ≥98% |
| Correct and unmarked coverage | 43.8% | 43.5% | Increase |
| Unmarked wrong values per 1,000 targets | 59.6 | 58.4 | ≤15 |
| Exact simulated automatic inserts | 3 / 370 | 3 / 370 | Increase |
| Incorrect simulated automatic inserts | 0 | 0 | 0 |
| Median | 1.66 s | 1.88 s | ≤2.5 s |
| 95th percentile | 2.88 s | 3.47 s | ≤5 s |
| Slowest warmed scan | 3.61 s | 6.83 s | ≤9 s |

An unmarked number can still be wrong. Precision counts the correct numbers among **all** unmarked numbers in the body, including extra output. Coverage measures how many expected numbers were both correct and unmarked. Marking every cell could improve precision while making the tool harder to use. Our aim is to improve both measures.

## Where the final build worked

| Source | Tables | Correctly placed numbers | All amounts and grid | Entire table |
| --- | ---: | ---: | ---: | ---: |
| Digital annual reports | 90 | 1,141 / 1,391 (82.0%) | 48 | 10 |
| Paper scans | 120 | 701 / 1,248 (56.2%) | 49 | 9 |
| Photographed grids | 50 | 468 / 934 (50.1%) | 10 | 6 |
| Receipt photos | 50 | 68 / 396 (17.2%) | 1 | 1 |
| Textbook exercises | 60 | 569 / 778 (73.1%) | 25 | 19 |

On the rescan, 2,947 amounts landed in the right cell. Another 636 could be matched elsewhere in the table body. Of the 277 unmarked wrong figures at expected positions, **239 appeared in tables with the wrong dimensions**. This is why a quick check of column and row alignment matters even when several readers agree.

Of 4,747 target positions, 462 contained a different number, 723 contained text, and 615 were blank or missing. There were also 251 extra numbers, including 135 without a mark. Unmarked precision was 2,066 / 2,478. 370 of 370 reads returned a table.

**Why a correct number can still fail.** On one annual report (`levi-p127`), the reader separated the table at a section heading. Stacking the two parts added an empty row. The amounts matched their labels but moved below their original coordinates. The final run used the primary reader where the earlier run had used a fallback. Three shifted figures lost individual marks. The sidebar still showed a layout warning and blocked automatic insertion. We counted all three as unmarked errors.

## Original blind comparison

We ran 2.6.0 first on filings and photographs, and the candidate first on scans and textbooks. The repeat reversed this order within every group. Both builds used Automatic number conversion and the same optional local models. We counted all timeouts and failed reads. The repeat uses the same documents, so it adds no independent observations.

| Measure | First 2.6.0 | First candidate | Repeat 2.6.0 | Repeat candidate |
| --- | ---: | ---: | ---: | ---: |
| Correct position, out of 4,747 | 2,940 | 2,932 | 2,947 | 2,947 |
| Correct anywhere in the body | 3,581 | 3,578 | 3,584 | 3,582 |
| Correct negatives, out of 534 | 420 | 416 | 420 | 420 |
| Exact grid dimensions, out of 370 | 268 | 267 | 269 | 269 |
| Exact grid and all amounts | 133 | 131 | 133 | 133 |
| Entire table correct | 45 | 45 | 45 | 45 |
| Wrong numbers at expected positions | 468 | 473 | 464 | 462 |
| Of those, unmarked | 286 | 286 | 283 | 277 |
| Correct numbers flagged | 861 | 870 | 870 | 872 |
| Extra numbers | 251 | 250 | 251 | 251 |
| Unmarked precision | 83.3% | 83.1% | 83.3% | 83.5% |
| Correct and unmarked coverage | 43.8% | 43.4% | 43.8% | 43.7% |
| Exact simulated automatic inserts | 3 | 3 | 3 | 3 |
| Failed reads | 0 | 2 | 0 | 0 |
| Median seconds | 1.68 | 1.69 | 1.66 | 1.64 |
| 95th percentile seconds | 3.16 | 3.28 | 2.88 | 2.93 |
| Slowest seconds | 7.71 | 7.85 | 3.61 | 4.12 |

Our goal was a six percentage point improvement in placement. We required at least four points and gains across sources for a broad accuracy claim. The first run changed placement by **−0.17 percentage points**. A paired 95% bootstrap interval was −1.01 to +0.45 points across 10,000 resamples of 197 document or image groups. Leaving out the largest positive contributor gave −0.34 points. On repeat, no printed position gained or lost a correct number. Scoring only the faster or more successful run would conceal the instability.

## Which changes survived testing

- **Warning policy.** The candidate cleared nine warnings on correct numbers in the repeat. It also cleared a warning on an incorrect amount. We removed the entire shortcut. We kept warnings when earlier readings disagreed about the digits, even when later crops agreed
- **Currency and scale.** A separate code review found that an alternate reading could suggest dollars despite another currency in the original row. We now check both readings. We also preserve fee proposals beside counts and reject a horizontal total inferred from consecutive years. Proposed separators still need confirmation. A rounded total can support a check but cannot establish a missing amount
- **Layout.** We retained narrow repairs for wrapped labels, split periods, and section headings. A learned model for combining rows lost ten previously correct positions in development. It added eleven on an earlier 275-image sample but introduced two unmarked errors. We left it out
- **Extra recognition.** A broader single-character retry helped too few earlier cases to justify its complexity. The release keeps targeted checks for currency marks and table borders within the existing time budget

We replayed both Automatic and US conversions for 1,830 saved results (960 older, 130 development, and two runs of 370). The new pane restored marks without changing the saved conversions or allowing any additional automatic writes. With the second candidate readings held fixed, the final pane left 276 wrong figures unmarked, down from 283 for 2.6.0, and marked 881 correct numbers, up from 870. No correct position was lost. On first-run readings, five positions newly had unmarked errors, including two that lost a warning while remaining wrong. Some tables used different fallback paths in that run. Those differences disappeared in the repeat. A successful replay cannot guarantee identical results on another scan.

## Earlier examples and development

These checks guided implementation. They cannot establish accuracy on unseen sources.

| Check | 2.6.0 | After changes | What it measures |
| --- | ---: | ---: | --- |
| 960 earlier tables | 10,864 / 14,411 | 11,006 / 14,411 | Conversion and warnings on the same saved OCR |
| Eight selected layout repairs | 9 / 108 | 103 / 108 | Fresh reads of the cases whose proposed grid changed |
| 130 development images | 1,246 / 1,772 | 1,248 / 1,772 | Full reader comparison with five failures per build |

The converter recovered 142 numbers on earlier data. It flagged 80 of those and 60 previously correct numbers. One more wrong figure received a warning. The same 25 simulated writes occurred in each build. One had a label error in both versions, even though its 29 amounts were correct. All eight selected layout repairs required manual insertion. These sets overlap. Adding their gains would double count some improvements.

In development, unmarked wrong figures fell from 79 to 65, but four new ones and two extra numbers appeared on one split table. It required review. The development 95th percentile rose from 2.99 to 5.80 seconds. Performance can fall outside the targets.

## How to reproduce and interpret the results

- Use the [public inputs and comparison scripts](../Tests/PublicFilings/README.md#version-27). Rebuild images from source documents, verify their checksums, and pass only pixels to the reader. No personal screenshots or generated images contributed to these accuracy figures
- The 90 digital filings cover 33 issuers. The 120 paper scans come from 60 McGill reports, and 103 have only two amount columns. The 50 photographed grids come from TabRecSet and the 50 receipts from CORD. The 60 textbook examples cover four books. One supplies 56 of 65 textbook negatives. Images may share layouts even across different documents
- The examples are selected crops with reviewed references. Complex layouts, ambiguous punctuation, and other languages can behave differently. All 500 image checksums were distinct from the 2,540 previously checked images. Similar templates can still occur. The [previous benchmark](VALIDATION-2.6.md) used different inputs, so its percentages are not directly comparable
- A correct amount must be a number in the printed row and column with the expected sign and percentage scale. A number returned as text misses the target. Matching anywhere counts repeated values only as often as printed. A complete table also needs matching dimensions, labels, headings, printed dollar signs, and other cells under the [scoring rules](../Tests/PublicFilings/independent.py)
- Flags count red and orange OCR marks. Separate number-format and table warnings can still prevent an automatic write. Simulated writes exercise the actual pane logic with a mock workbook. Three successful attempts give little evidence about unattended use
- Timings cover recognition on one Apple silicon Mac after a sample warm-up. They exclude installation, Excel interaction, and workbook writes. Under heavy load, one preliminary sample took 49 seconds to warm up. The eight-second per-page budget cannot guarantee startup speed
- A separate Excel for Mac 16.118.1 check used a disposable workbook and the Apple Events adapter. It verified insertion, numeric types and formats, text safety, protection against overwrites, Undo, and a refusal to undo edited cells. It did not exercise the entire ribbon and Office.js path
