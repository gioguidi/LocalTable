# LocalTable 2.15 research results

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** Restoring a missing title fixed 16 positions on one bank statement. On the other 119 images, the total number of correctly placed amounts did not change. No additional amounts passed the separate label, period, and unit checks. The experiment missed the [release criteria](PLAN-2.15.md).

[Candidate source](https://github.com/gioguidi/LocalTable/tree/ab05fb5bd0024e0661e8fc43bb99317a99881d86) · [Public inputs](../Tests/PublicFilings/README.md#collection-38) · [First pass](ACCURACY-2.15.csv) · [Reverse order](ACCURACY-2.15-repeat.csv) · [Context and risk counts](ACCURACY-2.15-context.csv)

## How the candidate compared

The first pass covered 2,304 printed amounts. Both builds used the same PNGs and optional local readers. The scoring harness replayed the Excel pane in Automatic number mode. It counted only numbers in the expected cells with the correct sign and percentage scale. A printed number imported as text is a miss.

| Measure | 2.12.0 | 2.15 | Minimum change or limit |
| --- | ---: | ---: | ---: |
| Correct with verified context | 262 (11.4%) | 262 (11.4%) | +5 points |
| Correct at printed positions | 832 (36.1%) | 848 (36.8%) | +3 points |
| Correct on historical paper | 209 (15.3%) | 225 (16.4%) | +5 points |
| Exact dimensions, all amounts, no extras | 25/120 | 26/120 | +3 points |
| Unmarked errors per 1,000 targets | 169.7 | 166.7 | 15% fewer |
| Correct amounts flagged | 300/832 (36.1%) | 308/848 (36.3%) | No increase |
| Median warm recognition | 1.98 s | 1.97 s | ≤3 s |
| 95th percentile | 3.44 s | 3.53 s | ≤6 s |

**Reversing the order reproduced all 16 gains, zero lost correct positions, 16 resolved unmarked errors, and nine newly unmarked errors at the same positions.** The repeat flagged one more correct candidate amount (309/848). Median times were 2.23 s for both readers. The 95th percentiles were 3.72 s and 5.02 s, with maxima of 4.50 s and 7.60 s. Both passes met the minimum speed requirements.

The 95% paired interval for placement was 0.00 to +2.24 percentage points overall (estimate +0.69) and 0.00 to +3.76 on paper (+1.17). The complete numeric grid change was +0.83 points (0.00 to +2.59). Removing FRASER eliminated the gain. Removing either other archive left the same 16 gains. The [context check](../Tests/PublicFilings/ASSOCIATION.md) resolved only 293 of 2,304 targets and found 262 correct in each build. Its paired difference and interval were zero. Unresolved cells can be correct.

## What the original scans showed

The columns below show the first pass, baseline followed by candidate. Unmarked errors include wrong values in target cells and extra numbers without an individual cell flag. A layout warning can still be visible.

| Source | Targets | Right position | Verified context | Unmarked errors |
| --- | ---: | ---: | ---: | ---: |
| Digital annual reports | 327 | 269 → 269 | 93 → 93 | 26 → 26 |
| McGill scans | 532 | 130 → 130 | 59 → 59 | 156 → 156 |
| FRASER bank scans | 234 | 59 → 75 | 7 → 7 | 83 → 76 |
| Census scans | 603 | 20 → 20 | 0 → 0 | 84 → 84 |
| Table photos | 204 | 120 → 120 | 7 → 7 | 0 → 0 |
| Receipts | 18 | 2 → 2 | 0 → 0 | 0 → 0 |
| Course tables | 386 | 232 → 232 | 96 → 96 | 42 → 42 |

- **Atlanta, 1960** gained a row. Adding “Statement of Condition” moved an intact block down one row. All 16 amounts landed correctly. Eight of the gains were flagged
- **Richmond, 1958** still needed review. Adding the title left several earnings lines fused and a long expense label split. Four wrong positions and one extra number became individually unmarked. A caption cannot fix the body on its own
- **McGill scan 635725** still had five columns instead of three. The candidate restored the title, leaving one new unmarked wrong position and three new unmarked extras. The scan prints 29,497 for 1991 and 30,837 for 1990. At the expected 1990 position C10, the candidate now shows 29,497. The 1990 value sits in E10 under its own year. At C13 the reference total is $60,420 but the candidate has 4,272 from joint ventures. The actual total sits at E14. These triggered the new period and scale checks. The printed thousands label survived. Column and row displacement explain the risks without a change of multiplier

All three examples required manual insertion. The safety screen found no new unmarked sign issues. Both readers placed 55 of 103 negative amounts correctly and matched nine entire tables including text. Individually unmarked errors fell from 391 to 384, a 1.79% reduction. The candidate still had 276 unmarked wrong targets and 108 unmarked extra numbers. This rules out relaxing review.

## How much could row alignment recover?

The [diagnostic](../Tests/PublicFilings/alignment_limits.py) uses the answer key after scoring. It starts with the typed values in the scored body of each saved preview. It cannot change a sign, convert text, or supply a missing figure.

| Allowed matching, with answers available | 2.12.0 | 2.15 |
| --- | ---: | ---: |
| Printed coordinates | 832 | 848 |
| Best single vertical shift per table | 1,432 | 1,434 |
| Separate gaps between whole rows, preserving order and columns | 1,553 | 1,555 |
| Anywhere in the body, limiting repeats to their printed count | 1,706 | 1,708 |

**The next experiment should check row boundaries and column assignments together.** On this set a perfect choice of one row offset could recover up to 586 more placements. Of these, 317 come from Census alone. Allowing internal row gaps adds another 121. These are optimistic bounds that can include coincidental matches. The algorithm has no answer key in use. Another 596 figures were absent from the scored numeric body, including text, omissions, and misplaced headers.

Start by testing whether the first and last amounts and at least one internal row line up with their printed labels and years. Reject a shift that leaves a merged numeric row, an extra period column, or inconsistent offsets across sections. Treat this collection as development data from here on. Keep the same release thresholds on new documents.

## What changed in the sidebar

A wrapped title can sit in one cell or occupy two rows. The [candidate](../Pane/layout_choice.py) keeps the original break by default. When both readings contain the same words, the pane can offer **One row** and **Two rows**. This changes only the title and the row numbers below it. The choice closes after a manual edit or accepted OCR reading. Layout changes always need manual insertion.

<img src="images/review-2.15.png" width="300" alt="LocalTable preview showing the two-row title option, two source crops, and matching links to the revenue and net income rows">

This example uses synthetic data in the candidate pane. In an older public example the switch moved both review links, preserved the five remaining disputes, and restored the original body on switching back. The default already matched that title. No human review-time improvement has been measured.

## Development checks

The comparison code runs after the original crop and financial checks. It can restore missing captions, check a repeated unit row against separate line crops, and compare a row reconstruction with the existing amount and label order. When a revision cannot preserve the original evidence, the reader keeps the draft. [Implementation and limits](DEVELOPMENT.md#comparing-layouts-in-the-215-experiment)

On 44 deliberately selected older images a broader trial added 142 positions but introduced 28 unmarked wrong positions. We restricted the changes before testing on fresh scans. The final development run added 120 correct positions without losing one, but 62 of the gains were flagged, and just two Census tables accounted for 76 gains. Only 11 more figures had verified context. The screen identified 11 new possible period issues. All 11 amounts matched the references, but the headings still included broken text. These are development results with selection bias.

The separate 70-image safety set produced the same 63 simulated writes in both readers. One pre-existing label used “x” for “×” in a formula description. Its amounts were correct. In a disposable Excel 16.118.1 workbook the adapter passed a live write, read-back, number formats, overwrite protection, Undo, and edited-cell protection. The test simulates the selection and events. It does not click the ribbon or install a development build.

## Two alternative local models

The two Paddle models often made the same mistake. Both produced a valid proposal on 297 images. They agreed on the dimensions of 151, including 59 wrong grids. Following their agreement where it differed from the current preview would have **fixed nine grids and broken 34**. The paper subset alone had one fix and ten regressions. Neither model entered the candidate.

| Development comparison | SLANet | SLANet Plus | Raw Fin |
| --- | ---: | ---: | ---: |
| Usable proposals out of 360 | 319 | 322 | 350 |
| Exact dimensions out of 360 | 105 | 112 | 131 |
| Exact dimensions on 180 paper scans | 10 | 13 | 18 |
| Fixes / regressions if substituted when usable | 15 / 102 | 14 / 99 | 24 / 98 |
| Median local CPU time | 97 ms | 99 ms | 535 ms |
| 95th percentile | 133 ms | 129 ms | 1,081 ms |

The full 2.12 reader chose the right dimensions for 207 images overall and 67 on paper. Raw Fin is one model run in isolation. The 360 **development** images come from collections 35–37. Six oversized inputs counted as misses. Even a high-confidence filter that required each alphanumeric line center to land in exactly one cell produced three fixes against eight regressions for SLANet and four against ten for Plus.

We also projected the same saved OCR lines into each grid in reading order. Even with the answer key to choose the best whole-table result, switching only to a *different* Paddle shape could add at most 252 of 6,253 matches, including 109 of 3,659 on paper. Requiring the replacement dimensions to be correct cuts those counts to 136 and 64. This proxy skips new crop reads and Excel conversion. It measures the opportunity in these specific proposals. Other readers or new text observations could do better.

[Per-image measurements](ACCURACY-2.15-models.csv) · [Recalculate the comparison](../Tests/StructureModel/compare_layouts.py) · [SLANet checkpoint](https://huggingface.co/PaddlePaddle/SLANet_onnx/tree/94c4873d01ee3409d47801c8eef299aee9831b71) · [Plus checkpoint](https://huggingface.co/PaddlePaddle/SLANet_plus_onnx/tree/7dbe640e127602bf506815e822c09758de73c482)

The CSV prefixes are `classic`, `sla`, and `fin`. The `typed` column is the 2.12 preview count. Each `_exact` column is a signed placement proxy with invalid proposals counted as zero. Paddle used a minimum token probability of 0.70 and mean of 0.95 for the confidence filter. Fin used 0.80 minimum retained confidence. Timings include PNG decoding, inference, and geometry decoding on one CPU thread in ONNX Runtime 1.32.0. They exclude the first read and size refusals, and overlapped other development work.

## Validation and limitations

- We froze the reader, source images, targets, conversion code, and scoring methods before running 480 local reads. All 120 images were distinct from the 5,090 archived image hashes. The overlap check also covered 5,049 distinct earlier reference grids. Two candidate images were replaced after finding reprinted rows. No user screenshots were used
- We alternated the reader that started each group, then reversed that order. Repeats use the same sources. We resampled 93 paired documents or photographs 10,000 times with seed 220. Grouping photos by their two archives instead gave 75 source groups and a placement interval of 0.00 to +2.27 points
- Both builds had zero failed reads, timeouts, fallback flags, or missing optional reader warnings. All 24 preparation calls succeeded, with a maximum of 1.20 s. Warm times exclude that preparation, Excel startup, and insertion. The candidate had complete secondary checks for 66 images compared with 69 before. The three restored titles had no second cell check. The slowest repeat skipped some optional checks and changed a Census text cell, with no change in placement for that image
- Replaying the same candidate results in the older sidebar without the new review metadata changed zero values, cell flags, or insertion decisions in either mode. The candidate showed a first review row on 62 images and a last row on 61 in the first pass, falling to 61 and 60 on repeat. No title switch was offered in this new sample
- Neither mode attempted automatic insertion on any of these images. This provides no estimate of automatic write accuracy. Manually selecting US number format increased placed amounts from 901 to 917 across the builds, with 452 and 445 unmarked errors respectively. Both exceed Automatic’s error count
- The sample favors legible paper excerpts. Some reports share formats or repeat historical figures, and the course set includes 18 printed entries outside the scorer’s number grammar. Four receipts offer limited evidence. These figures do not estimate results for other scan mixes, selectable PDF text, or copied cells
- Each build configuration passed 1,174 Python, 189 JavaScript, and 18 Swift tests. The lean package and the package containing the optional readers were verified separately. Only the full reader was timed. No new reader downloads or background checks were added
