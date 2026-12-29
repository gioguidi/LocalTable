# LocalTable 3.0 architecture pilot

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The frozen pilot placed nine additional numbers correctly on a single bank statement in both runs. It lost 14 positions on one course table in the first run. Neither run improved the number of complete tables or the number of figures with verified context. The candidate missed the [minimum improvements](PLAN-3.0.md).

[Public inputs](../Tests/PublicFilings/README.md#collection-40) · [Per-image results](ACCURACY-3.0.csv) · [Frozen source](https://github.com/gioguidi/LocalTable/tree/ef723fc301e4674f086e2376d53ef090b66840d2) · [How to reproduce](../Tests/Architecture/README.md)

## What changed

The [frozen reader](https://github.com/gioguidi/LocalTable/blob/ef723fc301e4674f086e2376d53ef090b66840d2/Pane/source_layout.py) captures located words and cell spans before existing layout corrections run. It identifies repeated numeric rows by their right edges and tracks each observation by its original position. It compares the current layout with a ruled heading or omitted caption. It requires the same column order and one destination for each observed line. A new interpretation must retain the body and its crop boundaries, and requires review. The experiment keeps the existing OCR engines, Excel sidebar, and conversion logic. It handles a subset of single tables with at least three complete amount rows. It cannot yet rebuild missing body columns independently.

## Results on 39 new images

The 915 target amounts come from 30 documents, including 683 amounts from 23 paper scans. The second pass reverses which reader goes first. These are the same inputs in both passes. Recognition times are warm, excluding preparation and the simulated Excel conversion. Local build and test jobs overlapped parts of the runs, so small timing differences are inconclusive.

| Measure | 2.12.0 first | Pilot first | 2.12.0 repeat | Pilot repeat |
| --- | ---: | ---: | ---: | ---: |
| Correct typed amounts in place | 251 (27.4%) | 246 (26.9%) | 251 (27.4%) | 260 (28.4%) |
| Correct on paper | 99 (14.5%) | 108 (15.8%) | 99 (14.5%) | 108 (15.8%) |
| Correct with verified context | 87 | 87 | 87 | 87 |
| Correct dimensions | 16 | 16 | 16 | 17 |
| Complete numeric tables without extras | 10 | 10 | 10 | 10 |
| Whole tables including labels and headings | 1 | 1 | 1 | 1 |
| Wrong or extra numbers without individual warnings | 162 | 170 | 162 | 160 |
| Correct numbers marked for review | 38 (15.1%) | 43 (17.5%) | 38 (15.1%) | 43 (16.5%) |
| Images with complete secondary checks | 29 | 27 | 29 | 28 |
| Median recognition | 2.72 s | 2.53 s | 2.57 s | 2.71 s |
| 95th percentile | 4.40 s | 4.65 s | 4.31 s | 3.75 s |

Only 102 targets had identifiable context under the [conservative check](../Tests/PublicFilings/ASSOCIATION.md). Missing context remains in the denominator. The 87 confirmed matches do not establish how many of the remaining entries a person would accept. No scan failed or reported a service timeout, fallback, or optional reader warning. A skipped preprocessing step could still go unreported. Neither reader attempted an automatic insert in Automatic or US mode. This provides no evidence of unattended write accuracy or faster manual review.

| Source | 2.12.0 both runs | Pilot first | Pilot repeat |
| --- | ---: | ---: | ---: |
| Digital reports | 105/113 | 105/113 | 105/113 |
| Canadian paper reports | 47/161 | 47/161 | 47/161 |
| Reserve Bank scans | 47/161 | 56/161 | 56/161 |
| Census scans | 5/361 | 5/361 | 5/361 |
| Classroom tables | 47/119 | 33/119 | 47/119 |

The paired 95% intervals for the placement change were **−4.74 to +2.81 percentage points** on the first pass and **0 to +3.49** on the repeat. Both paper intervals were **0 to +4.69**. We resampled documents 10,000 times with seed 220. Without the Dallas report, the paper gain disappears and overall placement falls by 14 on the first pass and ties on the repeat. Removing the large St. Louis district table or the largest Canadian table leaves the nine-figure paper gain unchanged. Five classroom tables share a publisher. Removing those five removes the first-pass loss. None of these exclusions changes the decision.

## Why the scores moved

- In [Dallas 1950](../Tests/PublicFilings/banks40/README.md), the baseline missed three leading lines. The pilot restored them, moving nine correct figures into place. It put December 31 in the label column. The date actually spans the two year columns. The printed zero remained blank. This is a placement gain with incomplete context
- In [classroom case 006](../Tests/PublicFilings/textbooks40/README.md), the first pilot read produced one 23-row grid. Several amounts became part of the description. Both baseline passes and the pilot repeat produced two tables separated by a blank row. Forcing original resolution reproduced the 23-row transcription in both readers. Forcing threefold enlargement reproduced the two tables in both. The saved first run cannot establish why enlargement was absent. The risk screen picked up eight newly exposed scale risks. All eight amounts matched the signed values at their printed labels on inspection, but the context check could not establish the units. We retain the failed positions and all eight risk indicators in the data
- In the separate [boundary diagnostic](../Tests/Architecture/geometry/README.md), single-pass Tesseract got 72 of 149 physically matched figures right with detected crops, 91 after automatic trimming, and 126 with manual cuts. Trimming also lost one previously correct figure. Of 319 targets on twelve archived images, 170 lacked a unique physical match. This limited comparison cannot predict how much a complete reader would gain

## Changes after the comparison

We changed the [research reader](../Pane/source_layout.py) after seeing these results. It checks numbers before revising headings. Moving a row must preserve the same printed regions, readings, and warnings. Separate heading fragments cannot be combined into a single caption. When the [image preparation step](../Pane/server.py) fails, the reader can still show a preview but requires review. It now allows up to 0.75 seconds for that step within the original eight-second budget.

We replayed all 39 images twice during development. The first revision matched 2.12.0, including its omission of the Dallas heading. A wide gap between the label and the figures had distorted the estimated center of the two numeric columns. Measuring from the printed amounts instead put December 31 over the year columns. Only the Dallas preview changed from 2.12.0 in the final replay.

- Placement rose from 251 to 260 of 915 and verified matches from 87 to 96. The missing zero still prevented a complete table
- Unmarked errors fell from 162 to 160, but the number of correct figures flagged rose from 38 to 43. One fewer image had full secondary checks
- Median recognition was 2.57 seconds, with a 95th percentile of 3.69 seconds. All 39 previews required review

On two [older regression cases](ACCURACY-2.16.md), the revised reader retained the disputed 2,542,676 with a warning, still one row too high. It left the Census headings intact, forgoing the frozen pilot's 32 of 40 correctly positioned figures on that table. The revised reader had zero in position, as did 2.12.0.

These checks reused known examples. They do not replace the original results or establish that a new report would benefit.

## Implications

On the frozen baseline, 649 of 915 numeric values matched somewhere in the scored body when duplicates were limited to their actual frequency. The [answer-key diagnostic](../Tests/PublicFilings/alignment_limits.py) found 416 matches with the best single row shift per image and 456 with ordered row gaps. The remaining gap includes column errors and coincidental matches. On the Census scans, 213 of 361 values appeared somewhere, but only five were correctly placed. Even perfect ordered row alignment would reach just 72. Row corrections alone cannot recover the missing column relationships.

Prioritize **finding the body cells independently of the first grid**. Compare the inferred row and column boundaries directly with manually annotated public scans. Measure whether the amount still belongs to the correct period and unit, separately from fixed row placement. Keep the existing crop when checking a second crop. Use new reports for validation. No optional model replacement or new dependency is justified by this pilot.
