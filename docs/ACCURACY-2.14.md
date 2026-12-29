# LocalTable 2.14 research results

**Keep 2.12.0 installed.** The candidate placed 54 more figures correctly and completed four more numeric grids. One Census table accounted for 42 of the 54. Fewer figures passed the new context check, and unmarked errors increased. Both passes gave the same cell-level gains and losses.

[First pass](ACCURACY-2.14.csv) · [Reverse order](ACCURACY-2.14-repeat.csv) · [Context and risk counts](ACCURACY-2.14-context.csv) · [Public sources](../Tests/PublicFilings/README.md#collection-37) · [Frozen candidate](https://github.com/gioguidi/LocalTable/tree/2f4cc6fe0c683c88d6c7ef7674b86397008f5b6e)

## Release criteria

All 2,241 printed figures count in both accuracy measures, including unresolved values. Changes in points are absolute percentage-point differences. All reported uncertainty intervals use paired documents or photos. The [plan](PLAN-2.14.md) specifies minimum and stretch goals.

| Measure | 2.12.0 | 2.14 candidate | Minimum |
| --- | ---: | ---: | ---: |
| Correct with verified grid context | 437 (19.5%) | 422 (18.8%) | +5 points |
| Correct at printed position | 1,134 (50.6%) | 1,188 (53.0%) | +3 points |
| Correct at printed position on paper | 516 (37.7%) | 566 (41.3%) | +5 points |
| Exact dimensions, all figures, no extras | 42/120 | 46/120 | +3 points |
| Unmarked errors per 1,000 figures | 144.1 | 149.9 | 15% fewer |
| Correctly placed figures marked for review | 38.7% | 39.1% | No increase |
| Median warm read, first pass | 2.19 s | 2.20 s | ≤3 s |
| 95th percentile, first pass | 4.73 s | 4.36 s | ≤6 s |

The **context change was −0.67 points** with a 95% interval from −2.90 to +1.16. The scorer could identify the full context of 503 baseline and 489 candidate targets. Unresolved cells may still be correct. Placement rose by 2.41 points (−1.02 to +7.00) overall and 3.65 points (−2.00 to +11.33) on paper. All three intervals include zero. Grouping photos by their two archives instead gives 73 clusters, with almost identical overall placement and context intervals.

**Complete numeric grids improved by 3.33 points** (+0.80 to +6.61). Both builds matched 19 whole tables including headings, labels, and other text. They placed 66 and 67 of 156 negative figures correctly. Counting typed values anywhere in the body with duplicates limited to the reference multiplicity gives 1,775 for the baseline and 1,773 for the candidate. The improvement came from placement.

## Where the difference came from

Each pair of counts shows 2.12 followed by 2.14. The last column includes extra numbers. Tables from the same document can share errors.

| Public group | Targets | Correct position | Correct with context | Unmarked errors |
| --- | ---: | ---: | ---: | ---: |
| Digital annual reports | 341 | 266 → 267 | 136 → 135 | 26 → 18 |
| McGill scans | 513 | 283 → 291 | 138 → 132 | 103 → 102 |
| FRASER scans | 190 | 65 → 65 | 11 → 11 | 57 → 57 |
| Census scans | 666 | 168 → 210 | 4 → 4 | 99 → 122 |
| Table photos | 205 | 162 → 162 | 51 → 51 | 0 → 0 |
| Receipt crops | 17 | 1 → 1 | 0 → 0 | 0 → 0 |
| Course tables | 309 | 189 → 192 | 97 → 89 | 38 → 37 |

Six images improved, two regressed, and 112 had no net placement change. The same 76 positions improved and 22 regressed in both passes. Omitting [one Census table on page 7](https://www2.census.gov/prod2/popscan/p60-107.pdf#page=7) leaves a gain of 0.55 points. Omitting the entire Census archive leaves 0.76 points (−2.24 to +3.67). Two paper archives improved, but the result is too concentrated to rely on.

### Why checking the digits alone can mislead

- In the Census example, the new reader separated a caption and units, moving the placement score from 2/44 to 44/44. Neither grid matched all the heading evidence needed for context credit
- On [a two-line income statement title on page 30](https://archive.org/download/McGillLibrary-637730-27440/637730.pdf#page=30), the candidate split the title into two rows. All 20 amounts lost placement credit. The printed foreign exchange gain of `(766,000)` remained negative, but now sat at the reference subtotal position
- In `textbook37-015`, the candidate placed all 12 numbers correctly, up from nine. It retained only one of three printed dollar headings. Context credit fell from 12 to four

### Review and automatic insertion

Unmarked wrong numbers at target positions rose from 220 to 234. Unmarked extra numbers fell from 103 to 102. The combined count rose from 323 to 336, a 4.0% increase. Of the 336 candidate errors, **332 were in the 41 images with incorrect dimensions**. Comparing individual cells revealed 90 newly unmarked wrong or extra positions and 77 resolved ones. Every changed grid with new unmarked positions required review. No automatic write occurred on those grids.

The risk screen identified eight new opposite-sign comparisons, 51 possible period conflicts, and 82 possible scale or currency conflicts. These groups overlap. We inspected the six affected source images. All eight opposite-sign comparisons involved different rows at the printed coordinate. Counting them as eight misread minus signs would overstate the evidence. There were genuine heading losses, including the dollar signs above, and date columns shifted in `armk-p066`. The table warnings did not make those individual cells reliable.

Automatic number conversion produced one simulated write per build per pass. US conversion produced two. All matched their reference tables, and no rebuilt or row-review table was written automatically in either mode. This small number of attempts cannot establish automatic insertion accuracy.

Forcing US conversion on the candidate would place 1,271 figures correctly, up from 1,188, while increasing unmarked errors to 374. The Automatic setting remains the primary comparison. Only one of ten candidate suggestions matched its reference position.

### Recognition time and verification

The reverse-order median and 95th percentile were 2.11 and 4.05 seconds for the baseline, and 2.10 and 3.99 seconds for the candidate. The slowest candidate read took 4.94 seconds. The 12 separate startup probes per build had medians of 0.90 and 0.91 seconds for a bundled sample. The Mac may have cached model files. Timed reads exclude readiness checks and Excel insertion.

No timed read failed, timed out, or reported a fallback. Both passes fully checked 75 baseline and 72 candidate images. The optional third reader ran on 96 images in each build. The candidate identified both review rows on 68 images. The first close-up was available on 63 and the last on 61. Replaying all candidate scans with the 2.12 pane preserved values, individual flags, and simulated write decisions in both number modes. Review time has not been measured with people.

## What to try next

**Keep the draft with stronger evidence for each column.** After scoring, we ran the [earlier 2.13 build](https://github.com/gioguidi/LocalTable/tree/82484e36f042c4322cda04f893b1536b9dff7811) twice on the 12 cases where the Automatic request, values, flags, or write decision differed between 2.12 and 2.14. This is a diagnostic subset chosen after seeing results.

The earlier heading check already reproduced both the 42-position gain on `census107-a` and the 20-position loss on `637730-income`. On `census103-d` and `census116-c`, the older versions had 31 unmarked errors combined, versus 80 for 2.14, with no net placement gain on those two images. One financial table, `armk-p066`, varied across the two additional reads. The subset cannot isolate every change or supply a fresh accuracy estimate.

For the next experiment, retain the first draft's verified headings and crop readings when only a body row needs repair. Compare the final preview in both drafts. Decline a change if a period moves columns, a currency or scale disappears, or a previously disputed cell becomes unmarked without new evidence. Where the drafts disagree about a wrapped title, show both layouts for manual selection. Recheck on fresh sources with the same decision criteria.

Test the two-row preview independently with randomized correction tasks. The goal is 25% less time with no increase in final errors. The current replay only verifies the effect on values and simulated decisions.

## What changed in the reader

The experiment starts with the existing draft. When an isolated heading repair does not work, [the new check](../Pane/amount_rows.py) looks for amounts ending at the same horizontal position on several lines. It builds rows around those columns, tests whether an indented label wraps onto another line, and considers the heading separately. Earlier standalone amounts and years must remain in column order. When merged figures become separate cells, Tesseract checks enlarged crops of up to two newly separate amounts. No figure comes from forcing a total to balance.

All of this runs on the Mac. The optional refinements share a 350 ms scheduling window and start only if more than 1.4 seconds remain. The service keeps its eight-second budget. A changed grid requires manual insertion, even if the readers agree.

## Review in the sidebar

<table>
<tr>
<td width="35%" align="center" valign="top"><a href="images/review-2.14.png"><img src="images/review-2.14.png" width="290" alt="Research sidebar showing Equipment in row 2 and Training in row 5 alongside their source crops"></a></td>
<td valign="top">

**Check both ends of a block.** Compare the printed labels and values with the first and last suggested rows. Click a row number to jump to the preview. If the two ends match, still check any section boundaries in the middle.

**Check the unit and number format.** In this example, `5,500` may mean five thousand five hundred or five and a half. **Compare number formats** previews the different interpretations. A missing heading such as “in thousands” affects the whole column.

**Check individual warnings.** A row comparison can reveal a shift. It does not resolve a disputed sign or a decimal separator. Redactions suppress row images. When a close-up is missing, refer to the original.

This screenshot shows the research pane with a synthetic example and a simulated Excel host. It is separate from the accuracy evaluation. The supported Homebrew release has the earlier review interface.

</td>
</tr>
</table>

## How we tested

The [decision rules](PLAN-2.14.md), reader, [scorer](../Tests/PublicFilings/ASSOCIATION.md), and public manifests were committed before the first timed read. The signed 2.12.0 baseline and the candidate used identical local recognition assets, including the optional readers. Each build saw only image pixels. Reader order alternated by group, then reversed on the same images. We report each pass separately. The second pass tests repeatability.

The 120 images came from 91 public documents or individual photographs. The 60 scans came from three paper archives. We checked 4,970 earlier image records, 4,929 distinct normalized reference grids, and 2,213 identifiable source units for overlap. Similar layouts can recur. These crops favor readable excerpts and do not estimate the success rate on a particular user's files. Independent agent readings and source checks can still miss transcription errors. No personal screenshots or generated images contributed to the public scores.

- **Placement** requires a numeric Excel value at the printed row and column, including the sign and percentage scale. A numeric string fails
- **With context** requires the correct value, an identifiable row label, column heading, and matching section and unit evidence. The score allows some vertical movement. Missing or ambiguous context earns no credit. The reference grids lack pixel boundaries and explicit spans, so this conservative measure can reject a valid association
- **Unmarked errors** include incorrect figures at target cells and extra body numbers without an individual orange flag. A table-level warning may still block insertion. The denominator is all printed target figures
- **Correct figures flagged** uses correctly placed amounts as the denominator. This is separate from how many review steps a user takes
- **Automatic writes** are simulated by replaying the sidebar. A separate disposable workbook checked numeric types, formatting, overwrite protection, and Undo in Excel for Mac. The adapter does not test the live ribbon or Office.js transport

For the 95% intervals, we drew 10,000 paired resamples of the source documents or photographs, with seed 220. The intervals reflect source variation in this collection. They do not measure error in the reference or variability across different Macs.

## Development checks

The previous two collections were development data. On 42 selected layouts where proposals could differ, exact placement rose from 300 to 639 of 913 figures and the context count from 93 to 179. There were 23 newly unmarked wrong or extra positions even as the total fell from 152 to 54. This deliberately selected subset cannot predict accuracy on fresh images.

A separate 69-case regression set produced the same 62 simulated writes with both versions. One existing mismatch involved the table content with zero wrong amounts written. Native PDF, copied table, and synthetic cases were tested separately. Both the smaller and full Mac packages built successfully. Each passed 18 Swift tests, 185 JavaScript tests, and 1,122 Python tests. The final six-test McGill source check was also rerun separately in each build after its validation script was consolidated.
