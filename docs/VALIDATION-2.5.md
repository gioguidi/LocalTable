# LocalTable 2.5 validation

**Check the row and column headings before inserting.** The biggest improvements came from repairing shifts in annual statements and converting grouped numbers that were previously text. These changes affect particular layouts. Results on earlier examples can overstate how much a new table will improve.

## Independent comparison

See the [2.5 release](https://github.com/gioguidi/LocalTable/releases/tag/v2.5.0) for the independent comparison. Correct placement went from 2,556 to 2,571 of 3,745 amounts. All 15 gains came from one table. We keep the 270-table comparison for 2.5 separate from the development and regression scores below. It covers 80 digital filings, 70 historical paper scans, 60 photographs, and 60 textbook tables.

Our target for a broad accuracy improvement is at least four percentage points on the independent comparison across multiple sources, fewer incorrect values without warnings, fewer unnecessary warnings, and no new erroneous automatic writes. We also target a median under three seconds and a maximum under nine after warm-up. We publish narrower fixes separately when the gain is limited and the safety checks pass.

## Development check on 130 new tables

Correct placement rose from 1,529 to 1,535 of 2,073 amounts (73.8% to 74.0%). All six additional matches came from one filing. Whole table matches rose from 19 to 20. Wrong numbers without orange fell from 91 to 87, and correct numbers flagged fell from 331 to 328.

A food inventory table showed why the numeric score alone misses some errors. Both readers could collapse `4 1/3` into `41/3`. The scorer treats both strings as text. We added an insertion check for possible fractions, short dates, and cell borders that appear as text. That case now needs manual review. We used this example during development, so it cannot independently validate the rule.

## Regression check on the previous 150 tables

We used these examples during development, so they show which problems the changes solve. We reran the 2.5 reader on the same images and compared the results with the stored 2.4 outputs. The last column gives our targets for this set.

| Source | 2.4 placement | 2.5 placement | Goal |
| --- | ---: | ---: | ---: |
| [Digital filings](../Tests/PublicFilings/filings24/README.md) | 708/953 (74.3%) | 832/953 (87.3%) | 83% |
| [Paper scans](../Tests/PublicFilings/scans24/README.md) | 205/454 (45.2%) | 244/454 (53.7%) | 60% |
| [Photos](../Tests/PublicFilings/photos24/README.md) | 434/657 (66.1%) | 470/657 (71.5%) | 73% |
| [Textbooks](../Tests/PublicFilings/photos24/README.md) | 394/496 (79.4%) | 455/496 (91.7%) | 90% |
| **Total** | **1,741/2,560 (68.0%)** | **2,001/2,560 (78.2%)** | **75%** |

Only 12 of the 150 tables gained correctly placed amounts. None lost any. Seven layout repairs accounted for 163 additional matches. All 36 gains on photos came from a single fare table. Four exercises in one book contributed the remaining 61. These last 97 numbers were already present in the OCR text. The new conversion suggests treating the commas as thousands separators and requires confirmation. A matching row total cannot settle scale by itself.

For example, [Tyson Foods, page 45](https://s203.q4cdn.com/483587180/files/doc_financials/2024/ar/TSN-FY2024-10K.pdf#page=45) has two rows of headings. The previous reader put them on one line, shifting the data up one row. The label Sales and its figures stayed together, but the printed address for 2023 Sales contained 50,250 from Cost of Sales. Preserving the header restores 52,881 at that address and puts 28 amounts in the expected cells. This is why the fixed-position score can improve dramatically without any change to the digits.

| Regression measure | 2.4 | 2.5 | Goal |
| --- | ---: | ---: | ---: |
| Signed amounts found anywhere in the body | 83.4% | 87.6% | 89% |
| Correct dimensions | 113/150 | 120/150 (80.0%) | 85% |
| Dimensions and all amounts correct | 66/150 | 73/150 (48.7%) | 55% |
| Whole tables correct | 24/150 | 28/150 (18.7%) | 25% |
| Negative amounts in position | 170/252 | 218/252 (86.5%) | 80% |
| Correct amounts flagged | 608/1,741 (34.9%) | 650/2,001 (32.5%) | ≤27% |
| Unmarked wrong numbers per 1,000 targets | 71.1 | 40.2 | ≤45 |
| Orange cells per image, including labels | 12.73 | 12.27 | |
| Simulated automatic inserts / with errors | 5 / 1 | 4 / 0 | No new errors |
| Warm median / 95th percentile / maximum in seconds | 1.93 / 3.41 / 4.41 | 2.20 / 3.39 / 4.44 | ≤3 / 5 / 9 |

Of the amounts correct in both runs, 41 lost an orange mark and one gained one. Another 82 newly correct amounts were marked. That explains why the rate fell even as the number of correct amounts flagged increased. No previously flagged wrong value became an unmarked wrong value. Of the 103 remaining wrong numbers without orange, 100 were on grids with incorrect dimensions. The new insertion check stopped one of the five previous automatic writes, the [previously recorded heading error](VALIDATION-2.4.md#why-a-correct-number-still-needs-checking).

## What the comparison measures

- We separated [400 public images](../Tests/PublicFilings/README.md#version-25) into 130 development and 270 test tables. The image hashes differ from 1,730 earlier benchmark entries. The 50 reserved 2.4 inputs remained unused for recognition. No private screenshots or generated examples contributed to these results
- We recorded the goals before running the new reader. Both versions received identical image pixels. The readers had no reference answers or PDF text. The protocol freezes the test inputs, readers, and scorer before either version runs on the blind test. Neither model was retrained
- Both readers used Automatic number conversion, the same local PP-OCRv5 reader, and the same financial Table Transformer model. The Excel simulation used the sidebar handlers. The numeric score checks the signed value, percentage scale, and printed cell address. The whole-table score also checks labels, headings, blank cells, other text, and printed dollar signs. Missing data and failed reads count against the result
- The fixed scorer treats 21 development decimals without a leading zero and one footnoted test value as text in the textbook references. The scan references preserve two arithmetic discrepancies printed in the source. See the dataset notes for inclusion criteria
- The filing test has 20 issuers. The physical scans come from 35 other issuers, all from a 1977 collection. Some photos are short exercises. Both accounting books share authors and a publisher. One layout error can move an entire column or row. These results describe the selected tables and cannot predict an individual user's success rate
- Before testing the blind sample, we added a review step for fractions, short dates, and stray edge bars. We reran the sidebar and conversion for all 280 earlier and development cases on the exact saved OCR from the 2.5 candidate, retaining its recognition timing. Only the JavaScript insertion rule and the runtime manifest changed. The independent protocol runs both versions end to end on the blind test
- Excel 16.118 on Mac read back the values and formats in a disposable workbook. The test adapter also checked leading zeros, formula-like text, overwrite protection, Undo, and preservation of edits. It simulates the Office.js selection and events
- We timed sequential recognition after warm-up on an Apple M1 Pro running macOS 27.3. The clock excludes first-use preparation, number conversion, and workbook writes. Cold starts can take longer

See the [reproduction instructions](../Tests/PublicFilings/README.md#version-25), [2.4 validation](VALIDATION-2.4.md), and [2.3 validation](VALIDATION-2.3.md).
