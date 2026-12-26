# LocalTable 2.8 accuracy study

**2.8 remains experimental.** The new reader improved on the public release, but the first candidate merged a date heading and moved 19 numbers in a previously correct statement. It also missed the release target. Keep the published version for everyday use and check the alignment of each table.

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

**Sample limits.** The 139 document or photograph groups include many related sources. The digital reports favor multirow headings, most historical tables have checkable arithmetic, the photos favor legible crops, and most textbook cases share a publishing format. Scoring includes all 240 inputs. Timing includes recognition and conversion on a warmed Mac, excluding Excel writes. The earlier 650 cases have a different mix, so the percentages across studies are not a trend.

## Development evidence

Before seeing collection 29, we tested seven known photo failures, restored statement captions, checked receipt quantities, and proposed conversions for additional printed amounts. We kept review mandatory for reconstructed grids and ambiguous separators. We rejected a warning relaxation that would have hidden eight incorrect positions in a development check.

The first candidate gained 467 correctly placed numbers on 117 deliberately selected controls compared with the earlier research build. These cases included the inputs expected to change and all 56 previous automatic insertion cases. The same 54 simulated writes went through with the same values. One had a known label error. One image returned no grid under load and succeeded when retested separately. The original failure stays in the diagnostic count. The large improvement on these selected controls did not generalize to the independent comparison.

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
