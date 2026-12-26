# Which tables improved?

**Keep 2.6.1 as the published release.** On 650 new images, the candidate put 113 more numbers in the correct Excel cell. That is a gain of **1.38 percentage points**, below the eight-point release requirement. The largest gains came from receipts and historical statements. Review effort increased, and two simulated automatic writes lost a heading with either reader.

[Reproduce the comparison](../Tests/PublicFilings/README.md#collection-28) · [Published release validation](VALIDATION.md) · [How the reader works](DEVELOPMENT.md)

## Primary comparison

| Measure | 2.6.1 | Candidate | Goal |
| --- | ---: | ---: | ---: |
| Correct number in the correct cell | 69.1% | 70.5% | ≥75% |
| Correct number anywhere in the body | 81.1% | 82.2% | ≥85% |
| Correct row and column counts | 77.2% | 78.9% | ≥88% |
| Exact dimensions and all figures | 47.2% | 49.2% | ≥55% |
| All cells, including labels and headings | 140/650 | 148/650 | Increase |
| Correct numbers marked for review | 27.8% | 28.7% | ≤18% |
| Unmarked mistakes per 1,000 numeric positions | 47.7 | 45.5 | ≤25 |
| Correct share of unmarked numbers, including extras | 86.1% | 86.6% | Increase |
| Incorrect simulated automatic writes | 2/20 | 2/20 | No new failures |
| Median recognition time | 1.83 s | 1.83 s | ≤3 s |
| 95th percentile | 3.49 s | 3.27 s | ≤6 s |
| Slowest warmed read | 7.40 s | 5.79 s | ≤9 s |

The primary comparison gained 128 correctly placed amounts and lost 15. Incorrect figures at printed coordinates fell from 679 to 648. The candidate left 834 amounts as text and missed 935. It produced 413 additional numbers outside printed amount positions. All 650 images produced output.

**Layout remains the main problem.** Of the candidate's 373 unmarked mistakes at numeric positions, 361 occurred on the 137 tables with incorrect dimensions. This association does not establish that a layout change alone would fix them. Recapture a tighter selection with the complete heading when labels or dates appear out of place.

## Breakdown by source

| Public source | Images | 2.6.1 | Candidate | Net correct |
| --- | ---: | ---: | ---: | ---: |
| Digital reports | 150 | 1,974/2,403 | 1,976/2,403 | +2 |
| Paper scans | 200 | 1,180/2,049 | 1,219/2,049 | +39 |
| Photographed tables | 100 | 809/1,454 | 809/1,454 | 0 |
| Receipts | 50 | 30/400 | 91/400 | +61 |
| Textbooks | 150 | 1,675/1,892 | 1,686/1,892 | +11 |
| **Total** | **650** | **5,668/8,198** | **5,781/8,198** | **+113** |

Over half the gain came from receipts, where placement remained low at 22.8%. Excluding the entire photo and receipt group reduced the gain to 0.82 points. The paired 95% bootstrap interval for the overall gain was **+0.65 to +2.22 points** across 311 document or image groups (10,000 resamples). Grouping shared collections together gave +0.31 to +2.85 points across 164 sources.

**Reverse-order repeat.** The candidate again placed 5,781 figures correctly. The release placed 5,654, a difference of +1.55 points (95% interval +0.91 to +2.37). On digital reports both reached 1,976. Across both runs, 549 images received complete checks on all four reads. On that subset, each comparison improved from 4,873 to 4,960 of 6,812 figures. The candidate's repeat took 1.93 seconds at the median, 3.46 seconds at the 95th percentile, and 6.64 seconds at most.

## Review and automatic insertion

- The number of correct figures with red or orange marks rose from 1,577 to 1,659. Among the 5,653 positions correct in both versions, three lost their mark and 13 gained one
- Separator checks rose from 15 figures in two tables to 52 figures in 11 tables. All 52 proposed values matched the reference, 34 also had a cell mark, and none of these tables was inserted automatically
- Excluding both types of review, the count of correct figures rose from 4,080 to 4,104. A table-level warning can still prevent an automatic write
- The candidate introduced four newly unmarked wrong positions in the first run. Two of these recurred on the repeat. A lower total error count can hide local regressions
- Both versions attempted the same two incomplete textbook imports on both runs. One lost the heading. The other also added an empty first column. The amounts remained in sequence but appeared at the wrong coordinates. **Leave Auto-insert off** when a missing header could affect downstream work

### Separate safety follow-up

The comparison above uses [the frozen candidate](https://github.com/gioguidi/LocalTable/commit/18f746096da46dcc615177e2676359c050465f94). The next change asks for review when a native table has an entirely blank first column or when Vision places letters or digits outside the detected table. It leaves the preview editable. It cannot catch a heading that Vision never detects.

We reran all 56 distinct images that triggered a simulated automatic write in either the 123-case regression check or the 650-image comparison. On both reruns, the safeguard stopped the two shifted textbook imports and retained all 53 previously exact writes. One earlier label error remained (a multiplication sign read as a lowercase x). The simulator wrote all 29 numbers in that table correctly.

This is a regression check on known failures. It does not show how often the safeguard will pause correct imports on new tables. The safeguard needs an independent test before release.

## How to interpret the experiment

We locked both readers, the scoring code, and all 650 [input images](../Tests/PublicFilings/README.md#collection-28) before starting. During the digital-report run, an independent subtotal check caught one paper-scan transcription error. We corrected `64 610` to `64 510` in the reference for `635828-expenditures` before either reader processed any paper scan. Reversing this one change reproduced the original reference checksum. Both readers used the same corrected reference. The comparison uses the [2.6.1 release](https://github.com/gioguidi/LocalTable/tree/v2.6.1) and the research code on the same Mac (M1 Pro, macOS 27.3.1). Both have the same optional readers, the same eight-second production deadline, and the same [scoring rules](../Tests/PublicFilings/independent.py). Each sees only the PNG. The reference transcription, document text, and original PDF stay outside the reader. The Excel host is simulated. The test measures what the add-in would write in **Automatic** mode.

The primary measure counts only Excel numbers at the correct row and column with the correct sign and percentage scale. A correctly transcribed number stored as text earns no credit. **Anywhere** matches repeated figures one occurrence at a time, ignoring their coordinates. **All figures** also requires the exact grid dimensions. **Whole table** further requires matching labels, headings, printed currency markers, and other cells. Failed reads count as zero matches. Each table starts at A1.

We warmed each reader on the same bundled example. The release ran first on annual reports and photos, and the candidate ran first on paper scans and textbooks. The repeat reversed both orders. It measures stability on the same images and does not increase the sample size. Timing includes local reading and verification. It excludes model warm-up, opening the sidebar, and Excel writes.

The main test counts a wrong, unmarked number at a printed numeric position separately from an extra number in a blank or text position. Precision includes the extras. A red or orange cell mark, a request to check separators, and a table layout warning have different meanings. A table can require manual review even if no cells are highlighted.

## What we tried on older data

- **Layout.** Compare recurring number positions with the native grid and any available model proposal. Require support for the words and signs in a replacement. Preserve masks. Rebuilt grids require review
- **Conversion.** Use printed quantities, consistent decimal spacing, and supporting calculations to suggest interpretations. An equation can balance at the wrong scale. Keep confirmation mandatory
- **Disputed digits.** Give the existing third reader a larger view of a small number of disagreements. Keep the warning when changing the suggested value. The isolated development replay recovered 27 numbers across 1,330 archived images, 21 from one textbook
- **Blank cells.** Rejected automatic filling after three readers agreed on the same clipped neighboring digit in two archived scans

We tested [MobileNet CRNN](https://huggingface.co/Felix92/onnxtr-crnn-mobilenet-v3-small) and [PARSeq](https://huggingface.co/Felix92/onnxtr-parseq) locally on archived disagreements. On 5,315 comparable signed amounts in a separate historical sample, they matched 1,998 and 2,646 respectively. The bundled PP-OCRv5 matched 3,322. The full existing pipeline placed 4,174 correctly. With a conservative rule for changing a reading, CRNN recovered eight positions and lost three. PARSeq recovered 13 and lost four. Neither model is included. This deliberately difficult subset measures competing readings of disputed cells only.

### Regression checks

The end-to-end regression set deliberately selected 123 archived images that triggered a proposed repair or had previously produced an automatic write. The release correctly placed 942 of 1,675 amounts and the candidate placed 1,575. The candidate preserved every previously correct position in this run. Of the 633 gains, 256 carried a red or orange flag. The candidate proposed 270 separator checks versus 18 on the release. All proposals matched the reference, and none of those tables was written automatically.

Of 35 simulated release writes, 34 were exact. The candidate retained their payloads and made one additional correct write. Both versions read a multiplication sign in a label as a lowercase x in one table. Its 29 numbers were correct. This sample intentionally favors changed cases. It cannot estimate a general accuracy improvement.

## Limits

The test mix gives more weight to tables with more numbers. The financial reports have recoverable text layers, even though the reader receives only pixels. The paper scans come from a single historical archive and 101 issuer reports. Of the 200 scans, 184 have just two amount columns. Printed arithmetic was checked on 183. The source pages were checked for a single raster image without searchable text. The transcriptions have no independent second annotator. The six digital textbooks share some publisher layouts. TabRecSet crops include numeric regions from non-English pages. They do not measure language support. CORD receipts share some merchant templates. The selection excluded apparent repeat transactions as well as exact image duplicates. A fresh image can still resemble an earlier layout. These scores cannot estimate performance on every workbook, scanner, or Mac.
