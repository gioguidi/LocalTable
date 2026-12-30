# What better cell boundaries could recover

**Try a second crop on uncertain figures and preserve the original reading.** On 149 physically matched figures, removing whitespace and edge rules made 20 more reads usable and lost one previously correct read. Hand-marked regions had 35 more correct reads than the trimmed regions. The [full results](results.csv) are a development diagnostic on 12 previously seen images. They cannot establish an improvement in the Excel add-in.

| Measure | Detected regions | Automatic trim | Manual regions |
| --- | ---: | ---: | ---: |
| Correct digit sequence, 149 matched figures | 125 | 123 | 141 |
| Correct signed amount, 149 matched figures | 72 | 91 | 126 |
| Correct signed amount, 91 matched paper figures | 45 | 60 | 79 |
| Signed amounts at detector grid positions, 319 targets | 27 | 35 | n/a |

**Placement and transcription are separate problems.** Of the 72 correctly read amounts in physically matched detected boxes, 45 were assigned to the wrong grid coordinates. The matching test uses manual boundaries for scoring only. It cannot resolve those placements in the application. An automatic crop by itself leaves almost all placement losses intact.

**Digits alone can be misleading.** Across all 319 manually located targets, the single-line reader got 303 digit sequences and 247 signed amounts right. The ADM crop for 5,500 read as 5.500, while the actual 2.12 Automatic preview had all 19 target amounts right on that image. One Census table with printed significance marks accounts for 35 of the 56 manual reads with the right digits but an unusable or incorrect amount. Trimming erased the previously correct 12,844 in one McGill subtotal. Recovering a parseable string is insufficient evidence to replace a disputed figure automatically.

## Design

1. Sample two cases per [collection 39 group](../../PublicFilings/README.md#collection-39) from sorted case names using Python 3.13, one random generator with seed 300, and groups in alphabetical order. Inspect the public pixels, dark-pixel projections, and reference labels. Freeze [manual cuts](cuts.json) before examining predictions for this diagnostic. This is a single annotation pass without independent boundary review
2. Use zero-based reference row indices for label and section links, skipping rows without figures. Numeric columns start after the reference label columns. Each heading in the file identifies the corresponding printed column, including parent periods where applicable. Coordinates are original PNG pixels with exclusive right and bottom bounds. Per-column vertical offsets follow skew. A uniform enlargement in the reader scales both axes
3. Send only the PNG to the staged 2.12.0 reader. Capture the automatically chosen regions just before secondary OCR, with the optional model disabled. Run the same bundled English Tesseract single-line reader and standard crop preparation on those boxes, [trimmed versions](trim.py), and manually located boxes in the same grayscale image. No reader receives a target value. The trim experiment was added after the initial manual comparison and frozen before its first run
4. Link a detected box to a manual region only when it covers over half the manual region and the match is unique in both directions. Use the original detector links for both automatic cases. Of 319 targets, 170 had no unique matching region, including all 140 targets on two images. The 149 paired targets disproportionately represent easier layouts. Keep missing positions in the full denominator
5. Compare using [the existing amount parser](../../PublicFilings/independent.py) with sign and percentage scale. A printed dash, footnote, or currency outside this parser's scope does not create an extra numeric target. The separate digit sequence check discards every non-digit, even a minus sign or decimal point. No score here establishes correct headings, absence of extras, or safe insertion

The CSV reports detected crops at fixed coordinates (`fixed`), physical region matches (`paired`), correct matched detector reads (`linked`), and the subset displaced in the grid (`shifted`). `manual` and `manualDigits` include all targets. The paired columns and gains and losses use only the common physical matches, with the original detected crop as comparator. `released` comes from the [published full 2.12 Automatic preview](../../../docs/ACCURACY-2.16.csv), which placed 62/319 correctly using multiple readers and Excel conversion. That comparison has different inputs and checks from this isolated single-reader experiment.

## Repeat locally

Use the original six collection 39 dataset directories and a trusted staged [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) runtime. The script checks the manifests, each selected image, and the worker version. For a different staging location pass `--runtime` with its path. No workbook, clipboard, or network access is required once those inputs are present.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry/test_geometry.py
"$PYTHON" -IBS Tests/Architecture/geometry/diagnose.py dist/benchmarks/accuracy-216/datasets
```

Two runs on the same Mac produced byte-identical CSV files. Vision output can vary with platform changes. Repeated reads do not increase the sample size.

## Compare two readers before digit verification

[Compare the untrimmed boxes](compare_boxes.py) on the same twelve development images with the optional model disabled in each isolated worker. Pass trusted runtime directories containing `second_reader.py` and `bin/LocalTableOCR`. Use the same binary and dependency versions in each. The command writes one CSV row per image to standard output.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry/test_compare_boxes.py
"$PYTHON" -IBS Tests/Architecture/geometry/compare_boxes.py \
    dist/benchmarks/accuracy-216/datasets dist/pane/stage "$CANDIDATE/runtime"
```

The `physical` columns count unique matches covering more than half of a manual region. The `iou` columns use intersection area divided by union area, requiring at least 0.5. This symmetric measure penalizes oversized boxes. Each rule separately rejects multiple matches on either side. All annotated regions compete for links, but only numeric targets count. Missing boxes and multiple detected tables earn zero matches for that image.

For each rule, the plain count measures physical matches. The `Column` count additionally requires the reference column index, and `Cell` requires both reference indices. These are geometry counts regardless of the digits inside the boxes. They describe the grid at the start of cell verification. Later layout revisions, OCR choices, and Excel number conversion are outside this comparison.

### Supplemental comparison on ruled scans

Use `--history41` for the [seven new paper scans](../../PublicFilings/history41/README.md). Place the rebuilt `history-test` folder under `$WORK/datasets`. The two readers receive the same image. We compare their grids with the [independently marked regions](cuts41.json) only after recognition. If the detector declines to replace a grid, the fallback grid remains in the comparison. The `ruled` fields show whether the new proposal supplied the measured boxes.

```sh
"$PYTHON" -IBS Tests/Architecture/geometry/compare_boxes.py \
    "$WORK/datasets" "$BASE/runtime" "$CANDIDATE/runtime" --history41
```

The regions cover all 284 numeric targets across these seven pages. We marked the visible vertical separators, horizontal midpoints between the printed rows, and offsets for skew by eye. We used one annotation pass after freezing the reader and before inspecting its Census predictions. Printed borders, scan noise, and the width of empty margins can affect overlap. The test only checks location. It gives no credit for better digits or formatting and cannot establish the meaning of a heading.

## Collection 47

The [geometry diagnostic](axes47.py) separates errors in row placement, column placement, and transcription. It runs **after** the frozen comparison. Never feed [the annotations](cuts47/) into the general reader. They are approximate, axis-aligned cuts estimated by AI reviewers using the public images and references, without seeing the predictions. They indicate the intended row and column gutters, including headings and section lines. The outer bounds are the PNG edges. Straight cuts can clip curved tables, including the last heading of photo 005.

Use the [collection 47 comparison](../README.md#collection-47) first. Use the same frozen trial runtime and its recorded inventory.

```sh
"$PYTHON" -IBS Tests/Architecture/geometry/axes47.py "$WORK/datasets" "$PILOT/runtime" > "$WORK/axes.csv"
"$PYTHON" -IBS Tests/Architecture/geometry/axes47.py --report "$WORK/axes.csv"
```

The diagnostic uses the first pixel projection with at least three strips, without help from recognized words. The reader under test has additional paths, including a second projection and the original Vision table. This diagnostic deliberately isolates the first projection on the full-resolution original PNG. It does not evaluate that full reader.

- **Geometry** compares all rectangular regions, including label and heading regions, before selecting numeric targets. A physical match must cover more than half of the annotated box. The stricter overlap measure (IoU) divides the overlapping area by the union and requires at least 50%. Both require a unique match in each direction. The `Column` and `Cell` suffixes also require the right column or the right row and column respectively. Count matches only compare the number of rows or columns
- **Transcription** reads all rectangles including headings, independently for each grid, with Tesseract English single line and the standard crop preparation. The same Automatic converter receives the full matrix. Exact signed values and percentage scales must match in their reference positions. Each `Lost` column counts previously correct pixel-only placements that were lost with the indicated annotations
- **Coverage** matters because a missing axis yields zero placements in any variant that requires it. Report both the full sample and the subset where the projection returned both axes. On that subset, compare the same images with only the rows supplied, only the columns supplied, and both supplied. An annotated cut can hurt. None of these variants is an automatic improvement to the add-in

[Photo annotation source and license](../../PublicFilings/photos47/README.md) · [Other sources](../../PublicFilings/README.md#collection-47)
