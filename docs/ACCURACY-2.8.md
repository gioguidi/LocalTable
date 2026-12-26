# LocalTable 2.8 accuracy study

**Keep 2.6.1 as the public release.** After removing a date-row merge that displaced figures, we checked the revised build on 120 additional public tables. It placed five more numbers correctly than the release and seven fewer than the earlier research build. Neither difference shows a reliable gain. The revision is experimental.

[Follow-up inputs](../Tests/PublicFilings/README.md#collection-30) · [Original trial](#primary-comparison-on-240-reserved-tables) · [Scoring rules](#what-counts-as-an-improvement)

## Revised 2.8 on 120 separate tables

We selected new examples with multirow headings, ruled photos, and grouped numbers. We locked the readers and all 120 references before the follow-up. The images differed from all 3,930 earlier image hashes. Each reader saw each image once. We kept both earlier readers' failed cases in the denominators. We did not combine this sample with the primary study.

| Measure | 2.6.1 | 2.7 research | Revised 2.8 |
| --- | ---: | ---: | ---: |
| Correct number in the right cell | 1,104/2,002 | 1,116/2,002 | 1,109/2,002 |
| Placement rate | 55.1% | 55.7% | 55.4% |
| Correct number anywhere | 78.0% | 78.9% | 78.7% |
| Correct dimensions | 75/120 | 77/120 | 77/120 |
| Dimensions and all figures correct | 34/120 | 35/120 | 33/120 |
| Every cell including labels | 20/120 | 21/120 | 20/120 |
| Correct numbers marked | 36.8% | 37.3% | 37.8% |
| Unmarked mistakes at numeric positions | 200 | 197 | 197 |
| Correct share of unmarked numbers including extras | 68.6% | 69.1% | 68.8% |
| Median time | 2.80 s | 2.60 s | 2.11 s |
| 95th percentile | 4.66 s | 4.05 s | 4.31 s |
| Slowest warm read | 6.22 s | 5.51 s | 6.01 s |
| Failed reads | 1 | 1 | 0 |

The paired difference was **+0.25 percentage points** versus 2.6.1 (95% interval −2.61 to +2.94) and **−0.35 points** versus the 2.7 build (−2.91 to +1.48). Only five images changed their correct-number count versus the release. Removing the largest positive contributor changed the gain to a loss of 0.66 points. All three builds made the same five correct simulated automatic insertions. That sample is too small to establish safe unattended use.

| Source, 30 tables each | 2.6.1 | 2.7 research | Revised 2.8 |
| --- | ---: | ---: | ---: |
| Annual reports | 343/593 | 361/593 | 361/593 |
| Scanned annual schedules | 62/436 | 62/436 | 62/436 |
| Ruled photographs | 322/475 | 318/475 | 305/475 |
| Textbooks | 377/498 | 375/498 | 381/498 |

**The main limitation is row and column alignment.** Of 197 unmarked mistakes, 178 occurred on tables with incorrect dimensions. Only five of the 30 scanned schedules had the correct dimensions. One photograph fell back to six rows and two columns instead of eight rows and three columns, losing 19 amounts. The revised build produced 190 extra numbers across the 120 cases. It left 216 amounts as text and missed 375. The largest textbook contributed 210 of 498 textbook amounts. The paper scans came from one archive, and 22 of the photographs lacked headers.

## What changed in 2.8

- Use sloping printed rules to check an extra blank row or a fragmented photo. Require consistent text positions and stop the repair if a dark block could hide a value
- Restore supported statement headings and rejoin wrapped labels. Keep month, day, and year rows as printed in the revised build
- Separate a receipt quantity from the description only when the printed columns support it. Never fill in a missing quantity
- Check some disputed two-column amounts with the existing optional local reader. Keep disagreements marked
- Offer reviewed numeric conversions for additional grouped prices, quantities, cash flows, and spaced decimals. Preserve the digits and require a scale check

No new model, internet access, or setup step is required. The main trial below refers to the first build before the date-row change.

## Primary comparison on 240 reserved tables

The frozen 2.8 build placed **101 more numbers correctly than 2.6.1** (+2.49 percentage points, 95% paired interval +0.41 to +4.72). Removing the largest positive source reduced the gain to 1.77 points. Against the 2.7 research build it placed **17 fewer numbers correctly** (−0.42 points, interval −1.55 to +0.23). The gain over the published reader falls short of the eight-point requirement.

| Measure | 2.6.1 | 2.7 research | Frozen 2.8 | Goal |
| --- | ---: | ---: | ---: | ---: |
| Correct number in the right cell | 53.3% | 56.3% | 55.8% | ≥75% |
| Correct number anywhere | 76.1% | 78.3% | 78.2% | ≥85% |
| Correct dimensions | 142/240 | 147/240 | 147/240 | ≥88% |
| Dimensions and all figures correct | 70/240 | 80/240 | 80/240 | ≥55% |
| Every cell including labels | 25/240 | 31/240 | 32/240 | Increase |
| Correct numbers marked | 33.6% | 34.5% | 34.7% | ≤18% |
| Unmarked mistakes per 1,000 amounts | 101.7 | 95.7 | 99.7 | ≤25 |
| Correct share of unmarked numbers including extras | 70.2% | 72.1% | 71.2% | Increase |
| Median time | 2.46 s | 2.25 s | 2.73 s | ≤3 s |
| 95th percentile | 4.53 s | 3.82 s | 4.63 s | ≤6 s |
| Slowest warm read | 7.59 s | 4.87 s | 6.18 s | ≤9 s |

| Source | Tables | 2.6.1 | 2.7 research | Frozen 2.8 |
| --- | ---: | ---: | ---: | ---: |
| Annual reports | 50 | 590/976 | 620/976 | 601/976 |
| Paper scans | 100 | 633/1,513 | 651/1,513 | 651/1,513 |
| Photographed tables | 30 | 221/444 | 228/444 | 230/444 |
| Receipts | 20 | 11/141 | 34/141 | 34/141 |
| Textbooks | 40 | 707/979 | 747/979 | 747/979 |
| **Total** | **240** | **2,162/4,053** | **2,280/4,053** | **2,263/4,053** |

**Where it failed.** Of 404 unmarked errors in the frozen candidate, 390 occurred on the 93 tables with incorrect dimensions. One misplaced heading can displace an entire column. The candidate left 463 target amounts as text, missed 621, typed 706 incorrectly, and produced 296 extra numbers. It recovered 304 of 504 negative amounts in the correct positions.

**Review effort.** Compared with 2.6.1, the candidate gained 120 correctly placed numbers, of which 65 had a warning. It lost 19 correct numbers. Among positions correct in both versions, five warnings cleared and none were added. Each reader simulated just one automatic insertion, on the same correctly read statement. There is too little evidence to estimate the risk of enabling automatic inserts.

**Sample limits.** The 139 document or photograph groups include many related sources. The digital reports favor multirow headings, most historical tables have checkable arithmetic, the photos favor legible crops, and most textbook cases share a publishing format. Scoring includes all 240 inputs. Timing includes recognition and conversion on a warmed M1 Pro running macOS 27.3.1, excluding Excel writes. The earlier 650 cases have a different mix, so the percentages across studies are not a trend.

### Stability check

Reversing reader order on the same 240 images gave 2,179 correct placements for 2.6.1, 2,280 for the earlier research build, and 2,251 for the frozen candidate. Its gain over the release fell to **1.78 points** (95% interval −0.05 to +3.53). Two paper scans returned no grid in that run. Both received zero matches. The candidate's median was 2.63 seconds, its 95th percentile 4.82 seconds, and its slowest attempt 9.53 seconds. The processing budget is not a guaranteed wall-clock limit.

The date error repeated. The first candidate joined the month and day to the following year even though the printed grid had separate rows. This shifted 19 amounts and introduced 16 unmarked mistakes. The revised implementation removes that operation entirely. The [first candidate](https://github.com/gioguidi/LocalTable/tree/0efb100d9bea8d91469c1d9fcb85948b639b82d4) remains available to reproduce the original results.

### Regression check after removing the date merge

On the original 240 images, the revised build restored all 19 figures on the affected report. It placed 2,294 of 4,053 numbers correctly (56.6%), compared with 2,162 for 2.6.1 and 2,280 for the earlier research build. It matched every figure and the dimensions on 81 tables. It left 388 wrong figures unmarked, the same count as the prior research build. Six cases used a fallback layout. The median was 2.80 seconds and the 95th percentile was 5.16 seconds.

**This is a regression check.** We had already seen the failure and removed a rule in response. Reader timing and fallback choices also differed across runs, so the aggregate change cannot be attributed solely to the removed rule. Use the separate 120-image study above to judge the revised build.

## Development evidence

Before seeing collection 29, we tested seven known photo failures, restored statement captions, checked receipt quantities, and proposed conversions for additional printed amounts. We kept review mandatory for reconstructed grids and ambiguous separators. We rejected a warning relaxation that would have hidden eight incorrect positions in a development check.

The first candidate gained 467 correctly placed numbers on 117 deliberately selected controls compared with the earlier research build. These cases included the inputs expected to change and all 56 previous automatic insertion cases. The same 54 simulated writes went through with the same values. One had a known label error. One image returned no grid under load and succeeded when retested separately. The original failure stays in the diagnostic count. The large improvement on these selected controls did not generalize to the independent comparison.

Rerunning those 117 controls on the revision gave 402 additional correct placements against the earlier research build and the same 54 simulated writes. The revision left two new unmarked mistakes on a historical statement with displaced rows. A table-level warning stopped insertion. Keeping date rows separate protects some statements but does not restore all the original layouts.

## What to address next

Start with a check that each amount belongs to its row label and year. Keep multiple header tiers visible. Test full-table and fallback layouts against the same saved observations before measuring them on new documents. Track the number of tables with shifted values, incorrect unmarked amounts, and timeouts together. A higher count of recognized digits alone can still produce an unusable sheet.

## What counts as an improvement

A correct reading must put an **Excel number at the printed row and column**, with the original sign and percentage scale. A value stored as text or under the wrong year fails. The second measure counts the same number anywhere in the body, once per printed occurrence. A large gap between the two measures points to layout errors.

Before running the comparison, we required an improvement of at least **eight percentage points over the published 2.6.1** for release. We also required further gains over the previous research build, gains across sources, a substantial reduction in unmarked mistakes, no new incorrect simulated automatic inserts, and acceptable timing. The release must keep recognition local with no extra setup and have no open critical security findings.

## Test design

- Compare [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), [the 2.7 research build](https://github.com/gioguidi/LocalTable/tree/e5e2bd4f8412e8b3406538ff9b1c28595e78d512), and the frozen 2.8 candidate with the same model files, eight-second production deadline, and [independent scorer](../Tests/PublicFilings/independent.py)
- Use the earlier [650 cases](ACCURACY.md) and older examples for development only. Reserve [collection 29](../Tests/PublicFilings/README.md#collection-29) for the comparison, with no tuning on those images. Compare the image hashes against 3,690 earlier inputs
- Give each reader only PNG pixels. Keep document text, references, and original PDFs out of recognition. Simulate the Excel sidebar in **Automatic** mode and include failed reads as zero matches
- Rotate the order of the three readers by source. Warm each on the same bundled sample. Reverse the order on a separate repeat. The repeat checks stability and adds no independent examples
- Use 10,000 paired resamples by document or photograph to quantify sampling uncertainty. Report the effect of removing the largest contributor. Different books and annual reports can still share a layout

A correct number marked for review contributes to both accuracy and review effort. The unmarked error rate counts incorrect numbers at numeric positions per 1,000 printed amounts. Unmarked precision also counts extra numbers. Both red and orange marks count as warnings. A separate table or format warning can still block insertion. These tests simulate the write decision without opening a workbook.
