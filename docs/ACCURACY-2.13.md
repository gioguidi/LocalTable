# LocalTable 2.13 development comparison

**Keep 2.12.0 as the supported release.** The new heading check did not put a single additional number in the right cell on either pass. The same 911 of 1,857 amounts were correct in both versions. Both also left 297 wrong or extra numbers without a cell flag. The sidebar can make a questionable row easier to inspect, but we have no measurement of how much time or how many errors it saves.

[First pass by table](ACCURACY-2.13.csv) · [Reverse-order repeat](ACCURACY-2.13-repeat.csv) · [Rebuild the images](../Tests/PublicFilings/README.md#collection-36) · [Frozen candidate](https://github.com/gioguidi/LocalTable/tree/8faf250ee86ae8df265f9e7f9947fe8faf28ccf0) · [2.12.0 baseline](https://github.com/gioguidi/LocalTable/tree/v2.12.0)

## Release criteria

The minimums applied to both passes on the same images. Gains are absolute percentage points, except for the relative reduction in unmarked errors. The last column gives the minimum and the stretch goal for the candidate.

| Measure | 2.12.0 | 2.13 candidate | Goal |
| --- | ---: | ---: | --- |
| Correct placement | 49.1% | 49.1% | +3 / +5 points |
| Placement on paper scans | 30.6% | 30.6% | +5 / +10 points, at least two archives improving |
| Correct dimensions and all target figures | 37/120 | 37/120 | +3 / +5 points |
| Unmarked errors per 1,000 targets, including extras | 159.9 | 159.9 | 15% / 30% fewer |
| Correct numbers flagged | 365/911 (40.1%) | 365/911 (40.1%) | No increase |
| Warm median, first / repeat | 1.99 / 1.84 s | 1.99 / 1.84 s | ≤3 s |
| Warm 95th percentile, first / repeat | 3.52 / 3.22 s | 3.80 / 3.23 s | ≤6 s |

No source gained or lost a correct placement. The paired 95% interval was [0, 0] points on each pass, both overall and on paper. This misses the positive lower bound we required. It reflects identical placement counts for each document in this sample. It cannot establish equivalence on other documents. Leaving out each archive in turn or grouping photos by collection gave the same zero change.

**No automatic inserts occurred in Automatic mode.** Neither version attempted to write a reconstructed or flagged row in either number mode. With the US convention selected, both versions attempted one correct write per pass. These counts give little evidence about automatic insertion safety.

## What went wrong

All 205 unmarked wrong numbers at target positions and all 92 unmarked extra numbers came from the 57 tables with the wrong dimensions. On both passes, the 63 grids with the right dimensions placed 811 of 922 amounts correctly (88.0%). The other 57 placed just 100 of 935 (10.7%). The correct dimensions are known to the evaluator only. This is a reason to investigate alignment before relaxing any warnings.

| Both versions, both passes | Correct placements | Complete numeric tables | Unmarked errors |
| --- | ---: | ---: | ---: |
| Digital reports | 298/330 (90.3%) | 12/20 | 9 |
| McGill paper scans | 160/453 (35.3%) | 10/32 | 153 |
| FRASER paper scans | 25/168 (14.9%) | 1/14 | 77 |
| Census paper scans | 145/459 (31.6%) | 1/14 | 40 |
| Photos and receipts | 98/184 (53.3%) | 5/20 | 3 |
| Teaching materials | 185/263 (70.3%) | 8/20 | 15 |

Both versions placed 72 of 106 negative amounts correctly. Only 11 tables also matched the headers, labels, and other cells. The [position audit](../Tests/PublicFilings/offsets.py) found 1,392 amounts somewhere in the body for 2.12.0 and 1,391 for the candidate. A misplaced `7,518` on one Census scan came back as text with a trailing vertical bar in the candidate. Both versions missed its printed position. The candidate had 228 unique amounts one row away in the correct column, 162 farther away in the correct column, 30 in other columns, and 60 matches with ambiguous positions due to repeated values. Another 466 amounts had no numeric match in the body.

**The row preview appeared on 63 images.** Of the 43 tables with an unmarked error, 34 had the preview. Those tables contained 253 of the 297 errors, which could occur anywhere in the table. The other 29 previews appeared on tables without these errors. Showing the first row does not verify the entire table.

We also replayed the same candidate readings in the 2.12.0 sidebar, removing only the row preview fields and retaining layout warnings. In both number modes, adding the new review controls changed no values, flags, or automatic insertion decisions. This replay isolates the sidebar behavior and has no separate recognition timing.

**Forcing US separators is risky.** With that explicit choice both readers placed 987 numbers correctly, 76 more than Automatic. Unmarked errors rose from 297 to 343. No suggestions were accepted in the comparison. The preview lets a person compare the scale before choosing a convention.

### What to try next

**Test whether two text fragments belong to one cell.** In 16 tables, every unique matched amount was in the right column and shifted vertically by the difference in grid heights. We required zero correct placements and matches spanning multiple rows and columns. These tables accounted for 186 misplaced figures and 103 unmarked errors in the candidate on each pass.

After scoring, we traced the heading decision on those 16 images. Fifteen reached the check with the same draft cells as the scored run. One image exceeded the four-megapixel limit. Six drafts stopped because one cell contained two OCR fragments. In five of those, joining the fragments and ignoring spaces reproduced the existing cell exactly. The other nine drafts failed checks for table size, numeric rows, heading structure, or possible masking. No change was made to the tested code.

The next experiment should use the fragments' positions to verify an existing value or label, preserve the original numbers, and reject fragments that could belong to neighboring cells. Keep the redaction checks. Test on earlier documents first, then repeat the same release criteria on unseen sources. Separately, measure missed errors and review time with and without the preview before deciding whether to ship it on its own.

### Speed and startup

The longest timed read was 4.69 seconds. No timed read failed, reported a fallback, timed out, or exceeded eight seconds. Only 79 of 120 images had complete verification for every table in each version on each pass. The optional third reader checked at least one cell in 97 images per pass.

We also measured the first bundled example in 12 new processes per version. Both medians were about 0.82 seconds, with all examples under one second. The operating system could still have cached Vision. During development, one direct Vision warm-up outside the server took about a minute. A later check of the installed 2.12.0 sidebar initially reported that Vision was still preparing, then passed on retry. The warm timings do not predict a first scan after a model update.

## What changed

When a reader misses a caption, it can read the right numbers and put every one of them a row too high. In the [previous sample](ACCURACY-2.12.md), the first pass had 374 unique amounts in the correct column on the wrong row. Of those, 239 came from 15 tables with a consistent vertical shift.

The [new check](../Pane/row_alignment.py) finds the first and last rows with two or more amounts. At both ends it checks the row label, the positions of the amounts, and a separate Tesseract reading of a crop from the same column. It changes the heading only if two ways of grouping the printed lines agree and the existing heading text survives. The body keeps its values and source rectangles. The reader never fills a blank from a total.

The check can start with more than 1.4 seconds left in the existing eight-second budget. It stops starting new crop reads after 350 ms. It uses the existing local readers and adds no model, download, background update, or network request.

## Review in the sidebar

<table>
<tr>
<td width="38%" align="center" valign="top"><a href="images/review-2.13.png"><img src="images/review-2.13.png" width="300" alt="Candidate sidebar with the Equipment row, the source crop, and US and European interpretations for 5,500 and 4,200"></a></td>
<td valign="top">

**Compare the row.** When the layout needs review, the sidebar can show the first row of amounts with the corresponding image strip. Choose **Go to row** to check the cells. Here, Equipment belongs beside `5,500` and `4,200`. Open **Original** to check the headings and the last row too. If the crop is missing or masked, the sidebar can still point to the row.

**Compare number formats.** With **Numbers → Automatic**, choose **Compare number formats** when the sidebar offers it. The local converter previews up to five ambiguous entries. For `5,500`, US means five thousand five hundred and European means five and a half. Both interpretations could produce a balanced total.

**Choose explicitly.** The comparison leaves the preview and worksheet untouched. Changing **Numbers** affects every table in the pane. Check the original before changing the setting. Rebuilt tables and tables marked for row review require manual insertion.

*The image shows the development sidebar and local converter with a synthetic expenses table, simulated OCR, and a simulated Excel host. This example does not count toward the accuracy results.*

</td>
</tr>
</table>

## How we tested

We froze the reader, reference answers, image hashes, local models, scoring code, and goals before the first timed read. [Collection 36](../Tests/PublicFilings/README.md#collection-36) contains 120 public images from 89 documents or photographs, including 60 genuine paper scans from 37 reports. The image and normalized grid checks found no duplicates among 4,850 previous crops and 4,809 distinct previous grids. The reader received only PNG bytes.

We alternated the starting version by group, then reversed that order within each group. Both runs used the same images. The 480 timed reads represent 120 cases. Each run stands on its own. We used the [paired comparison](../Tests/PublicFilings/compare.py) with 10,000 resamples of documents or photographs and seed 220. The intervals reflect uncertainty within this sample. Earlier versions tested on other documents cannot be compared directly.

- **Placement** requires an Excel number at the printed coordinates with the exact sign and percentage scale. Digits returned as text count as a miss. Matches anywhere use each occurrence at most once
- **Complete numeric tables** require the right dimensions and every target number in place. The stricter whole-table score also checks headers, labels, other cells, and missing currency marks
- **Unmarked errors** include wrong numbers at target positions and extra numbers elsewhere in the body without a cell flag. An overall layout warning can still be visible. The rate uses all target numbers, including missing values, as its denominator
- **Correct numbers flagged** divides the number of correctly placed amounts with a cell flag by all correctly placed amounts. A flag can still be justified when the OCR evidence is weak
- **Timing** covers the local server read after preparation. We retained failures and fallback reads. Startup samples, readiness waits, number conversion in the pane, and Excel insertion are separate

**Limits.** These are selected, readable crops. Most McGill excerpts have two amount columns. All 18 negative Census numbers come from one report. Eleven photos have only two rows and one score sheet repeats a value 21 times. Five teaching documents supply 136 of the 263 textbook figures. The sample does not estimate accuracy on arbitrary full pages. Future changes need fresh documents.

## Development and Excel checks

The nine older examples selected because the proposed heading change affected them went from 0 to 188 correctly placed amounts out of 213. The reader still flagged 111 of the 188. Selection makes this an example of what the rule can do under favorable conditions. We excluded all nine from the new comparison.

On 69 historical safety cases, both builds placed 848 of 857 numbers correctly. The same 62 tables would have been inserted automatically, with no incorrect numeric writes. Both versions had one existing label mismatch (`x` versus `×`). The automatic writes in the benchmark are simulations.

Each package configuration passed 1,067 Python, 183 JavaScript, and 18 Swift tests. The [live Excel adapter test](../Tests/ExcelSmoke/run.cjs) used a disposable workbook in Excel 16.118.1. It checked numeric types and formats, including `5,500`, negative currency, a percentage, and zero, preserved a formula-like string as text, blocked overwrites, and tested Undo and edited cells. It did not click the ribbon or measure human review time.
