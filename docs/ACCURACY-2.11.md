# LocalTable 2.11 evaluation

**Keep 2.6.1 as the supported release.** The 2.11 row experiment placed the same 1,812 of 4,095 amounts correctly as 2.10, on both runs. The new rules worked on selected development examples but did not improve placement on new documents. The [insertion safeguard](#automatic-insertion) is a separate change made after the comparison.

[First pass by table](ACCURACY-2.11.csv) · [Reverse-order repeat](ACCURACY-2.11-repeat.csv) · [Sources](../Tests/PublicFilings/README.md#collection-34) · [Original targets](PLAN-2.11.md)

## Release decision

We compared [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), [2.10](https://github.com/gioguidi/LocalTable/tree/0768a9eb732de5a8d0343dd1d5ea6950189d0949), and the [frozen 2.11 build](https://github.com/gioguidi/LocalTable/tree/31fde15d0a7b70745dca8796bef8468252aa34f9) on 240 public tables from 160 documents or photographs. There were 1,440 recognition runs. Each repeat used the same images and reversed the reader order within each source group.

| First pass | Required for release | Observed for 2.11 |
| --- | --- | --- |
| Correct placement vs. 2.10 | +5 points with a positive lower bound | 0.00 points |
| Correct placement vs. 2.6.1 | +8 points with a positive lower bound | +5.23 points, 95% interval +2.25 to +8.74 |
| Paper scans vs. 2.10 | +10 points, gains across archives | 0.00 points in every archive |
| Correct dimensions and all figures vs. 2.10 | +5 points | 0.00 points |
| Unmarked errors per 1,000 targets vs. 2.10 | 30% reduction | 126.25 in both builds |
| Correct amounts flagged | No increase over either build, aim for 20% or less | 31.6%, above both builds |
| Simulated automatic writes | No new mistakes or writes of reconstructed tables | No new mistakes. One reconstructed table inserted before the follow-up |
| Warm recognition time | Median ≤3 s and 95th percentile ≤6 s | 1.93 s and 3.79 s |
| Setup | Same local readers, no new model | Unchanged |

## First pass

The main score requires Excel to receive a number with the right sign and percentage scale at its printed coordinates. A correct number one row too high is a miss. We also count signed values found anywhere in the body, allowing each occurrence to match only once.

| Measure | 2.6.1 | 2.10 | 2.11 |
| --- | ---: | ---: | ---: |
| Correct number in the right cell | 1,598 (39.0%) | 1,812 (44.2%) | 1,812 (44.2%) |
| Number found anywhere in the body | 2,740 | 2,809 | 2,809 |
| Correct negative amounts, of 288 | 186 | 200 | 200 |
| Number with matching unique label and heading | 855 | 1,000 | 1,002 |
| Wrong number at a target | 931 | 808 | 808 |
| Of those, no cell warning | 496 | 391 | 391 |
| Text at a target | 576 | 578 | 578 |
| Blank or missing | 990 | 897 | 897 |
| Extra numbers outside target positions | 267 | 242 | 242 |
| Of those, no cell warning | 148 | 126 | 126 |
| Total unmarked errors, including extras | 644 | 517 | 517 |
| Correct numbers flagged | 499 (31.2%) | 563 (31.1%) | 572 (31.6%) |
| Tables with correct dimensions | 121 | 138 | 138 |
| Correct dimensions and all amounts | 67 | 77 | 77 |
| Also correct on text and currency checks | 21 | 24 | 24 |
| Simulated automatic insertions | 2 | 2 | 2 |
| Failed reads | 0 | 0 | 0 |

The [label diagnostic](../Tests/PublicFilings/quality.py) requires unique matching text for both the row and column. It can credit a figure after a row shift and excludes ambiguous labels. In 2.11, 1,165 positions could be compared this way. Of those, 1,002 had the right value. The main score retains the full denominator.

Against 2.6.1, the candidate gained 240 correct placements and lost 26. The gain fell from 5.23 to 4.48 points after removing the largest contributor. Across all targets, 21 previously correct numbers acquired new warnings and 26 positions acquired new unmarked errors. Against 2.10 there were zero gains or losses, even at individual coordinates. Nine correct amounts gained warnings on one digital report, `stag-p097`, where the two runs used different verification paths.

### Results by source

| Correct placements | 2.6.1 | 2.10 | 2.11 |
| --- | ---: | ---: | ---: |
| Digital annual reports | 531/691 | 575/691 | 575/691 |
| McGill annual report scans | 267/862 | 432/862 | 432/862 |
| FRASER bank report scans | 122/447 | 124/447 | 124/447 |
| Census scans | 30/979 | 30/979 | 30/979 |
| All paper scans | 419/2,288 | 586/2,288 | 586/2,288 |
| Table photos | 235/364 | 235/364 | 235/364 |
| Receipt photos | 0/51 | 3/51 | 3/51 |
| Teaching examples | 413/701 | 413/701 | 413/701 |

The 120 paper scans came from 65 reports. Against 2.6.1, the gain was 7.30 points (95% interval +2.78 to +13.04). McGill supplied 165 of the 167 net gains. The Census pages have dense columns and account for almost a quarter of all targets. An overall rate from another collection is a poor comparison.

### Where figures went

The [position diagnostic](../Tests/PublicFilings/offsets.py) found 2,809 signed amounts somewhere in the 2.11 output. Of the 997 away from their printed positions, 757 had a unique match in the **right column but a different row**. Of these, 357 were one row away and 400 were farther away. Another 35 moved horizontally, 67 moved in both directions, and 138 matches were ambiguous. The remaining 1,286 printed amounts had no matching typed number in the output body. Some may have been stored as text.

The 102 tables with incorrect dimensions accounted for 377 of the 391 unmarked mistakes at expected positions. A cell warning cannot be relied on to detect a shift.

**Why the repair had little reach.** A retrospective check of the 2.10 first-pass grids found only 93 of 240 with a single grid within the supported size limits, no visible mask or fallback, and a distinct year for each amount column near the top. Only 213 of the 757 vertical misses fell in those grids. This is a rough diagnostic using final output, before considering whether enough printed lines agree. It cannot count actual repair attempts. None of the 28 Census outputs passed even this basic screen.

A better next experiment would measure whether the printed rows can be recovered **without a year heading**. Compare the number of printed lines with the number of output rows before reading individual digits. Keep section titles and missing figures explicit. Evaluate with new source documents, particularly tables without period columns, and retire the extra rules if the gains stay confined to development examples.

## Reverse-order repeat

The candidate again placed 1,812 numbers correctly, with all 240 per-table counts unchanged. Both candidates also returned matching Excel values and percentage markers on this pass. The difference in correct placement vs. 2.10 was 0.00 points on both runs. Identical counts produce a zero-width bootstrap interval on this sample and cannot establish general equivalence.

| Measure | 2.6.1 | 2.10 | 2.11 |
| --- | ---: | ---: | ---: |
| Correct placement | 1,588 (38.8%) | 1,812 (44.2%) | 1,812 (44.2%) |
| Correct dimensions and all amounts | 66 | 77 | 77 |
| Unmarked errors including extras | 644 | 518 | 517 |
| Correct figures flagged | 511 | 572 | 572 |
| Median time, first pass / repeat (s) | 1.92 / 1.83 | 1.91 / 1.80 | 1.93 / 1.86 |
| 95th percentile, first pass / repeat (s) | 4.03 / 3.62 | 3.76 / 3.59 | 3.79 / 3.67 |
| Longest scan across both runs (s) | 7.27 | 4.55 | 4.52 |

Compared with 2.6.1 the repeat gained 240 correct placements and lost 16, a net +5.47 points (95% interval +2.53 to +9.02). Removing the largest contributor left +4.73 points. No reader had an empty result in either pass. There were five fallback reads on 2.6.1 and one on 2.10 in the first pass, and none on the repeat.

Times measure warm recognition, excluding the initial model preparation, Excel conversion, and insertion. Each image kept the eight-second recognition deadline. The [paired analysis](../Tests/PublicFilings/compare.py) samples 160 documents or photographs with replacement 10,000 times, preserving all excerpts from each. The 122-source sensitivity analysis grouped photographs from the same collection together. It gave a first-pass interval of +2.26 to +9.02 points over 2.6.1.

## Automatic insertion

The two CSVs describe the frozen recognition comparison. All three builds attempted two simulated automatic writes per pass, both correct. One was a four-number photo, `photo34-005`. The other was a 12-number statement, `630590-assets`. The older layout checks had cleared the warning on that statement because the reconstructed grid and original readings agreed. This violated the stricter 2.11 requirement for manual review of every reconstruction.

**Separate follow-up.** The [pane policy](../Pane/public/policy.js) now stops automatic insertion of reconstructed images even if the layout warning has cleared. It leaves individual cell warnings unchanged. A [regression test](../Pane/test_pane.js) covers both states of the estimated-layout flag and verifies that the user can still insert the table.

We replayed the saved OCR results with the revised pane and the same converter in both Automatic and US number modes. This isolates the insertion decision and adds no new images or timing measurements.

| Saved 2.11 outputs in Automatic mode | Before | With safeguard |
| --- | ---: | ---: |
| First pass, 240 tables | 2 | 1 |
| Repeat, 240 tables | 2 | 1 |
| Historical insertion controls, 65 tables | 63 | 59 |
| Development checks, 22 tables | 0 | 0 |

All six stopped writes across the 567 saved outputs were reconstructions, including the same statement on both fresh passes. Every stopped write produced the original values and formats on simulated manual insertion. No new automatic writes or cell warnings appeared. Only one distinct fresh image still qualified, far too few to establish general reliability.

## How the candidate was chosen

On the [two previous samples](ACCURACY-2.10.md#where-the-missing-figures-went), 392 amounts appeared once in each table and stayed in the correct column but landed on a different row. In 52 affected previews the first apparent problem was a heading or caption in 15 cases, multiple table fragments in 12, a wrapped label in nine, a fused section title in five, and another layout issue in 11. None of the 52 triggered automatic insertion.

The [new row check](../Pane/row_alignment.py) operates on a single annual statement. It anchors amounts to lines of print, compares possible continuations between anchors, and checks when a heading belongs on a separate line. Amounts keep their text, order, and image crops. The reader can abstain on a partial repair. A changed grid must still cover every observation exactly once, pass the mask checks, and go to review. It adds no downloads or online calls.

### Development results

These are deliberately selected regression cases. They cannot estimate a typical gain.

- In 221 single-grid drafts from the earlier 240 images, 109 additional amounts matched the printed positions after the repair. Comparing the unchanged grid, the earlier layout, the local structure model when available, and the repair with the answer key did not produce a better per-table count. The other 19 drafts were outside this diagnostic. This check precedes Excel conversion
- An early version made a partial repair on four historical examples. It introduced four new unmarked wrong positions and ten extra figures. The final version rejects unresolved continuations and checks for coordinated phrases across lines
- A fresh run of the full readers on 22 development cases placed 191 of 277 numbers correctly, up from 68 for 2.10. None of the original correct placements were lost. Of the 123 gained, 32 carried a warning. One new wrong position carried a warning. Neither build attempted an automatic write
- On 65 historical insertion controls, both versions attempted the same 63 writes with identical payloads. All written amounts were correct. Both used the letter `x` for the multiplication sign in one label on `textbook25-44`, which fails the exact text check

### Changes we dropped

A second Tesseract pass on up to four uncertain digit conflicts per image used contrast adjustment, a fixed threshold, and a 48-pixel crop height. Across 440 prior examples, 71 disputes qualified. Following the alternative reading would have changed seven, fixed one, and spoiled four correct readings. We omitted this pass.

Relaxing the warning rule on a separate archive replay removed 15 warnings. Eleven had been on correct amounts, three on misplaced numbers, and one on a number in a reference blank. We retained the original warning policy.

## Scope of the test

See [collection 34](../Tests/PublicFilings/README.md#collection-34) for the public sources, selection rules, and rebuild instructions. We checked the new images against 4,490 earlier image hashes and compared normalized grids where references were available. The comparison uses no personal screenshots or generated images. The [synthetic tests](../Pane/test_row_alignment.py) exercise failure cases separately.

A second AI reviewer visually checked the paper excerpts and samples from the other groups before scoring. The proposed references were visible during some checks. The review found two pairs of offsetting transcription errors that passed arithmetic checks. We corrected those entries against enlarged originals. Two printed bank totals genuinely disagree with their line items, so the [bank references](../Tests/PublicFilings/banks34/README.md) keep the printed amounts. One digit in a photo was ambiguous, so we excluded the entire seven-figure section before locking the sample.

These are legible, selected excerpts. Two reports were incorrectly screened out by language before the paper sample was locked. Some publishers, archives, and page designs recur. Twenty table photos have only two rows. The [unchanged scorer](../Tests/PublicFilings/independent.py) excludes some currency and grouping formats, including 24 figures in the teaching material. Results describe the scored positions in this sample. Individual imports can differ substantially.


## Package and workbook checks

The standard and offline packages each passed 18 Swift, 178 JavaScript, and 972 Python tests after the safeguard. Both package inventories and ZIPs verified. Excel for Mac 16.118.1 stored 5,500, a negative accounting value, a percentage, and zero as numbers in the disposable workbook. It preserved literal text, blocked overwrites, restored the original formatting on Undo, and protected later edits. The [live test](../Tests/ExcelSmoke/README.md) exercises the insertion code through Apple Events. It does not exercise the ribbon or Office.js transport.

LocalTable 2.6.1 remains the signed release. The candidate has no release tag, Homebrew update, or new model dependency.
