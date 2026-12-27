# LocalTable 2.12 evaluation

**2.12.0 improves placement over 2.6.1, but still needs review.** On the same public images it placed 190 more numbers correctly on the first pass and 198 more on the repeat. We released the tested reader with manual insertion required for all reconstructed tables. The improvements fell short of the targets for paper scans, complete numeric tables, and unmarked errors. Leave Auto-insert off for financial statements.

Compared with the 2.11 development build, 2.12 placed 100 more figures correctly on the first pass and 85 more on the repeat. Four documents accounted for all 85 gains that held up on both runs. Three Census scans accounted for 69 of the repeatable gains. Unmarked errors barely changed.

[First pass by table](ACCURACY-2.12.csv) · [Reverse-order repeat](ACCURACY-2.12-repeat.csv) · [Public source and reproduction notes](../Tests/PublicFilings/README.md#collection-35) · [Frozen candidate](https://github.com/gioguidi/LocalTable/tree/41155dfaf6c1dc3e7860e99292cb91e3fcebc9e8)

## Release decision and original targets

The comparison used the same 120 public images for each build. Entries below show the first pass followed by the reverse-order repeat. The two runs check reliability on the same inputs. We did not change the reader or the reference answers between passes.

| Measure | Target | 2.12 result |
| --- | --- | --- |
| Correct placement vs. 2.11 | +5 points, both lower bounds positive | +4.64 and +3.94 points |
| Correct placement vs. 2.6.1 | +8 points, both lower bounds positive | +8.82 and +9.19 points |
| Paper scans vs. 2.11 | +10 points, at least two archives improving | +6.28 and +7.02 points, two archives |
| Tables with every figure and correct dimensions vs. 2.11 | +5 points | +3.33 and +2.50 points |
| Unmarked errors vs. 2.11 | At least 30% fewer | 1.1% and 2.2% fewer |
| Correct numbers flagged | No increase vs. either build | Up 0.34 and 0.91 points vs. 2.11 |
| Simulated automatic insertion | No new wrong writes or rebuilt tables inserted | Same two correct textbook writes in each run, no reconstructed writes |
| Warm read time | Median ≤3 s, 95th percentile ≤6 s | Median 2.46 and 2.06 s, 95th percentile 5.12 and 3.95 s |

## Numeric results

We count a figure when the Automatic setting produces an Excel number with the correct sign and scale in its printed position. An amount returned as text, even with the right digits, is a miss. The [per-table files](ACCURACY-2.12.csv) also report matches anywhere in the body, allowing each occurrence to match once. All columns below use the same denominators across builds.

| First pass / repeat | 2.6.1 | 2.11 | 2.12 |
| --- | ---: | ---: | ---: |
| Correct placements out of 2,155 | 776 / 777 | 866 / 890 | 966 / 975 |
| Correct placement rate | 36.0% / 36.1% | 40.2% / 41.3% | 44.8% / 45.2% |
| Correct negatives out of 96 | 49 / 49 | 44 / 51 | 51 / 51 |
| Matches anywhere | 1,336 / 1,329 | 1,348 / 1,366 | 1,428 / 1,428 |
| Correct dimensions out of 120 | 58 / 58 | 63 / 65 | 68 / 69 |
| Correct dimensions and all target figures | 30 / 30 | 35 / 37 | 39 / 40 |
| Whole table matches, including labels | 10 / 11 | 12 / 13 | 13 / 13 |
| Correct numbers flagged | 39.2% / 39.1% | 38.7% / 37.8% | 39.0% / 38.7% |
| Wrong unmarked numbers at target cells | 217 / 216 | 186 / 183 | 181 / 174 |
| Unmarked extra numbers | 103 / 98 | 91 / 88 | 93 / 91 |
| Both unmarked error types per 1,000 targets | 148.49 / 145.71 | 128.54 / 125.75 | 127.15 / 122.97 |

### Where the gains came from

| Correct placements, first pass / repeat | 2.6.1 | 2.11 | 2.12 |
| --- | ---: | ---: | ---: |
| Digital reports, 314 figures | 232 / 233 | 236 / 260 | 260 / 260 |
| McGill annual reports, 534 | 52 / 52 | 101 / 101 | 108 / 117 |
| FRASER bank reports, 230 | 76 / 76 | 104 / 104 | 104 / 104 |
| Census reports, 446 | 34 / 34 | 34 / 34 | 103 / 103 |
| Photos and receipts, 298 | 153 / 153 | 155 / 155 | 155 / 155 |
| Textbooks, 333 | 229 / 229 | 236 / 236 | 236 / 236 |

On the first pass, six of 87 sources improved over 2.11 and one regressed. On the repeat, four improved and none regressed. Both runs gained 26, 21, and 22 numbers on three Census tables and 16 on one McGill scan. Removing the Census group reduces the overall gain to 1.81 and 0.94 points. The rest of the McGill sample includes a nine-number loss on the first pass that disappeared on repeat. Two digital reports accounted for the other 24 first-pass gains. The earlier reader had an unavailable check on one and used fallback on the other. It matched 2.12 on both in the repeat.

**The clearest remaining problem is a row shift.** On the first pass 2.12 placed 840 of 1,045 figures correctly on grids with the right dimensions (80.4%), compared with 126 of 1,110 on the rest (11.4%). Of the 181 wrong target numbers without a cell flag, 170 came from tables with incorrect dimensions. These are associations. The true shape is unknown when reading a new image.

The [position audit](../Tests/PublicFilings/offsets.py) found 462 figures elsewhere in the table. Of these, 291 were one row away in the right column, 83 were farther away in the right column, 54 were in a different column, and 34 were ambiguous because values repeated. Another 727 target values had no matching numeric output. A useful next test would compare the **first** misplaced amount in each column with the neighboring printed label. A shift that starts at a missing caption needs a different correction from one that starts at a wrapped description.

### Uncertainty and safeguards

We used [paired resampling](../Tests/PublicFilings/compare.py) with 10,000 draws across 87 documents or photos. The 95% intervals for the gain over 2.11 were +0.89 to +9.57 points on the first pass and +0.76 to +8.44 on the repeat. Against 2.6.1 they were +3.61 to +15.18 and +3.94 to +15.52. The paper subset covers 37 documents. Its 2.11 comparison intervals were +0.24 to +14.57 and +1.35 to +15.13 points. These intervals describe variation within this sample. Published tables share layouts, and the sample favors readable crops. One issuer supplies 92 McGill figures and one photograph supplies 79 targets. Treat the results as benchmark measurements only.

We checked the images and normalized reference grids against 4,730 prior images and 4,689 distinct prior grids. Recognition used PNG pixels only. The 720 timed reads ran on this Mac with the same optional readers, rotating version order by group. The repeat reversed each group’s order. The one 2.12 fallback on each pass was retained. Timing excludes Excel insertion and model preparation between cases. No read failed. Two correct simulated automatic insertions are too few to establish safety. Compared with 2.11, 27 and 20 wrong target positions became newly unmarked on the respective passes, even though the total fell. A table-level warning can still be present.

## What changed

The [new grid detector](../Pane/ink_grid.py) looks at the pixels before it assigns words. It measures the horizontal strips of print in two ways. One counts rows across the whole page. The other finds the centers of short lines in narrow vertical slices, so slightly tilted rows can still be separated. Gaps that repeat across several rows suggest column boundaries. A caption can span those boundaries. There is no requirement for years in the heading.

The detector competes with the existing layout. It must recover missing content, keep at least as many apparent figures, and give every observed line one destination. It leaves an equally supported but conflicting result alone. The selected crops go to the existing second reader. An ink pattern can still be ambiguous, especially when headings are stacked or labels wrap. Every rebuilt table requires manual insertion. LocalTable does not derive values from a total.

### What we left out

We tested two alternative local structure models on the 240 previous images in [collection 34](../Tests/PublicFilings/README.md#collection-34). A shape match means the row and column counts agree, including captions. This is a prerequisite for exact placement of the whole grid. It says nothing about whether the digits are right.

| Development measure | [SLANet_plus](https://huggingface.co/PaddlePaddle/SLANet_plus_onnx/tree/7dbe640e127602bf506815e822c09758de73c482) | [RT-DETR-L wireless](https://huggingface.co/PaddlePaddle/RT-DETR-L_wireless_table_cell_det_onnx/tree/94c021be206064f0136ef1383fbd4b68b168fa61) |
| --- | ---: | ---: |
| Valid grid with correct dimensions | 94/240 | 100/240 |
| Shapes fixed / broken if every valid proposal replaced the preview | 12 / 51 | 13 / 22 |
| Fixed / broken after confidence and text coverage checks | 1 / 5 | 4 / 4 |
| Warm median CPU inference | 109 ms | 1,427 ms |
| Model size, decimal MB | 7.8 | 129.4 |

The existing 2.11 preview matched 138 shapes. The model experiment compared boundaries against saved text positions without rerunning recognition on those model crops. The larger model also exceeds the 120 MB limit for a single model. Neither model ships in the add-in. There are no new production dependencies, downloads, or network calls.

We also screened a warning rule using agreement between a value, a second crop, and a third reader on 4,668 archived cases. Removing 40 warnings would have hidden four wrong figures and two numbers on blank cells. A stricter follow-up removed only eight warnings across four images. We designed it after seeing those failures, so it has no independent validation. We kept the existing warning policy.

### Development checks

A trial on 41 deliberately selected older tables with difficult layouts went from 16 to 429 correct placements out of 918. The new reader gained 421 positions and lost eight. Unmarked wrong numbers at target positions fell from 143 to 100. Some new mistakes were unmarked even though the total fell. Neither build automatically inserted any of these tables. Selection depended on proposed changes, so these numbers cannot estimate the benefit on new documents.

On a separate set of 67 earlier safety cases both versions placed 836 of 845 amounts correctly and produced the same 60 simulated writes. There were no incorrect numeric writes. One existing label used `x` for `×`. All seven rebuilt tables remained in review. The live Excel test on a disposable workbook checked numeric types, visible formats, protection against overwrites, Undo, and preservation of edited cells. It exercised the Excel adapter separately from the image benchmark.
