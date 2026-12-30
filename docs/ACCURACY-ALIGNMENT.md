# Can one missing heading explain a table of misplaced numbers?

**Sometimes, but the latest automatic rule did not improve accuracy on new images.** It tied the previous reader on all 48 tables. We removed the rule, kept the manual heading preview on the research branch, and left the supported release at [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0).

[Plan before scoring](PLAN-ALIGNMENT.md) · [All 144 primary reads](ACCURACY-ALIGNMENT.csv) · [36 repeats](../Tests/Architecture/repeat46.csv) · [Public sources](../Tests/PublicFilings/README.md#collection-46) · [Reproduction](../Tests/Architecture/README.md#collection-46) · [Sidebar example](USAGE.md#fix-a-missing-heading)

## Results

A correctly placed amount must be a number in the required Excel row and column, with the correct sign and percentage scale. A complete numeric table must have the right shape and every number in place with no extras. This measure still allows text errors. The experiment used Automatic conversion and no manual corrections.

| Measure | 2.12.0 | Previous | Trial | Target |
| --- | ---: | ---: | ---: | ---: |
| Correct placements | 433/1,166 | 501/1,166 | 501/1,166 | ≥583 |
| Overall | 37.1% | 43.0% | 43.0% | ≥50% |
| Digital US filings, 172 | 53.5% | 53.5% | 53.5% | ≥85% |
| Classroom, 213 | 24.4% | 38.0% | 38.0% | ≥60% |
| Paper scans, 395 | 15.7% | 19.7% | 19.7% | ≥35% |
| Camera photos, 100 | 67.0% | 67.0% | 67.0% | ≥80% |
| International reports, 286 | 55.9% | 64.0% | 64.0% | ≥60% |
| Complete numeric tables | 8/48 | 9/48 | 9/48 | ≥20 |
| Correct placements flagged by OCR | 35.1% | 33.1% | 33.1% | ≤25% |
| Unflagged wrong or extra numbers per 1,000 targets | 222.1 | 187.8 | 187.8 | ≤100 |
| Warm median | 1.88 s | 1.80 s | 1.77 s | ≤4 s |
| 95th percentile | 3.16 s | 3.07 s | 3.16 s | ≤8 s |

The [frozen trial](https://github.com/gioguidi/LocalTable/tree/ab096ab719e1bfd8aeff2335256fa3f26422a02e) gained zero percentage points over the [previous reader](https://github.com/gioguidi/LocalTable/tree/3b7890ec73c96c4f411514db5f6fc52aa8bd0bb7). It needed two. The 5.83-point difference against 2.12.0 was already present before this run. Six tables gained correct placements and 42 tied. Across all cells, 80 became correct and 12 previously correct positions were lost. Excluding classroom material leaves +39/953. Excluding the most influential source leaves +45/1,142.

The 95% resampling interval for the difference against 2.12.0 was +1.12 to +12.26 points. We resampled 35 whole source URLs with replacement 10,000 times using seed 220. The photos share one archive, several chapters share a textbook, and the bank reports repeat layouts. These are deliberately selected examples. The percentages do not predict typical accuracy or a trend across different collections.

## What the automatic trial tested

The reader checked a single wide line above the unmodified native grid. A second local OCR pass had to confirm the title, including punctuation and digits, before the reader could put it back and move the rest of the table down. We kept both readings, transferred the original checks, and required layout review. On four selected earlier examples this took correct placements from 1 to 95 out of 98. That result belongs to development.

The three builds ran sequentially on the same Mac with the same Swift binary, local PP-OCRv5, Fin model, and a rotating order. All 36 preparation calls succeeded in 0.81–1.23 seconds. Warm times exclude preparation, conversion, and Excel interaction. No primary read failed or used fallback. The slowest trial read took 4.45 seconds. The 12 preselected repeat images covered 251 numbers. All 36 repeat reads matched the primary recognition and both conversion records exactly. Each research build repeated 152 correct placements and 2.12.0 repeated 142.

## Why a global shift can be wrong

The trial found 846 of the 1,166 amounts somewhere in the numeric body, of which 501 were correctly placed. Among the displaced values, 203 appeared one row away in the correct column and 68 farther away in the same column. A further 26 moved across columns, 14 moved on both axes, and 34 were ambiguous because the same amount occurred more than once. The remaining 320 targets were absent as matching numbers from the scored body. This includes failures of transcription, conversion, and layout.

| Additional check | 2.12.0 | Both research readers |
| --- | ---: | ---: |
| Correct numbers anywhere in the body | 837 | 846 |
| Best single row offset per table using answers | 711 | 726 |
| Best order-preserving row alignment using answers | 792 | 803 |
| Correct column and matching unique row label | 547 | 548 |
| Verified heading, label, section, and currency context | 184 | 243 |
| Entire grid correct including text and currency | 3 | 3 |
| Wrong or extra numbers | 436 | 375 |
| Wrong or extra without an individual OCR warning | 259 | 219 |

The two answer-based rows are diagnostic limits. They cannot select an alignment during recognition. A matching row label can still identify a number after a row shift. The strict context check covered 273 targets in the trial, of which 243 were correct. The other 893 targets lacked verified context. Of the 395 paper amounts, historical scans yielded 23/275 and Reserve Bank scans 55/120.

The trial added no sign, unit, or period risks versus the previous reader. Both research builds had one newly unflagged currency mismatch versus 2.12.0. In `mpt-p067`, the amount 287,793 matched but the dollar sign was missing. The simulated workbook received an automatic insertion only on `textbook46-002` in each build. Its 24 numbers and text matched. One successful table gives little evidence about automatic insertion safety.

## Manual heading exercise

The frozen sidebar offered a new top row on 40 images. None had an eligible blank row to remove. A perfect choice using the answers would improve two tables by 56 placements. Among the 40 available actions, seven left placement unchanged and 31 made it worse. This is a numeric upper bound. An invented title can move the figures into the right positions while making the headings wrong.

Separately, an AI reviewer saw only the public images and proposed text grids. It recorded [48 decisions](../Tests/Architecture/heading46.jsonl) without seeing the references or scores. It proposed three titles. Two were blocked by the image and mask safeguards. In the third, the period and year had also collapsed into one row, so restoring the title gained zero positions. **This simulation recovered none of the 56 hypothetical gains.** It cannot establish how real users would perform or how much time they would save.

Inspection after scoring showed why the two apparently fixable grids were tricky. One was missing a line of units between the periods and body. Another had compressed a section heading into a row of amounts. Prepending a title would move the numbers but misrepresent the source. Never insert a line just to make the positions match.

## What we kept

After evaluation, we added an insertion row selector to [Fix headings](USAGE.md#fix-a-missing-heading). It lets the user place a real missing line above any row through the first detected amount. Rows above the selected position stay put. It cannot split an occupied row or restore an entire missing column. The scores above do not credit this later control.

We exercised all 1,051 available heading actions on 396 older public scans in a simulated workbook. The checks verified the values, percentage precision, formats, and highlights at their new positions, plus confirmation and reset. The final pane also reproduced unedited Automatic and US conversions, marks, and write decisions on all 48 new saved results. These tests establish how the edits behave. They do not measure whether users choose the right row.

The [final branch code](https://github.com/gioguidi/LocalTable/tree/662987dd1fd256dd04518d94010e1a65b8709611) passed 18 Swift, 215 JavaScript, and 1,548 Python tests. An isolated build verified the runtime inventory and assembled the offline installer. The [live workbook check](../Tests/ExcelSmoke/README.md) on Excel for Mac 16.118.1 inserted the literal heading `=1+2` at the default position, retained the types and formats of 5,500, ($42.50), 00123, and 12.5% below it, and restored the original cells and formats with Undo. The test used the pane handlers and real Excel cells with a simulated image, conversion, and Office.js adapter. It did not load the research ribbon. Intermediate heading positions were checked in simulations.

## Next decision

Stop adding special cases for captions. In the 48 new images, even perfectly aligning the rows in order with the answer key could place only 803 of 1,166 amounts. Test a method that separates column headings, units, and section labels from the data before assigning row numbers. Measure how often physical rows map to the right headings and how many correct cells are displaced. Then repeat on new sources before considering a release.
