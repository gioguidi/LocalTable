# Test a new table reader

Run the [manual boundary diagnostic](geometry/README.md) on development data separately from the [paired experiment](../../docs/PLAN-3.0.md). Neither tool accesses the clipboard, a workbook, or an online recognition API.

## Collection 48

The [plan](../../docs/PLAN-READINESS.md) separates routine scans from requests that arrive while Vision is preparing. Recompute the published routine results offline with Python 3.13.

```sh
python3.13 -IBS Tests/Architecture/geometry45.py --collection 48 --report docs/ACCURACY-READINESS.csv Tests/Architecture/repeat48.csv
```

For a fresh run, stage [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) as `BASE`, [d7c0e93](https://github.com/gioguidi/LocalTable/tree/d7c0e93d505256655adaceed6819221c44b05ff1) as `PREVIOUS`, and [dd7853d](https://github.com/gioguidi/LocalTable/tree/dd7853dd880be32dfc327fb36a585e68b4872999) as `PILOT`. Use the same native binary and model assets in all three staged checkouts. Follow the [six source guides](../PublicFilings/README.md#collection-48) to populate a new `$WORK/datasets` directory. Run from the reporting checkout.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry45.py --collection 48 "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/PublicFilings/offsets.py "$WORK"/candidate/*-test
```

To repeat the [contention test](preparation48.csv) separately, set `GRID47` to the root containing the [collection 47 datasets](../PublicFilings/README.md#collection-47). The test releases a simulated warmup lock after 300 ms or holds it throughout the request. The input, readers, and number conversion are real. Workbook insertion is simulated. The fallback column counts returned tables, so an empty result has zero fallback tables.

```sh
"$PYTHON" -IBS Tests/Architecture/preparation.py "$PREVIOUS" "$GRID47/datasets"
"$PYTHON" -IBS Tests/Architecture/preparation.py "$PILOT" "$GRID47/datasets"
```

## Collection 47

The [plan](../../docs/PLAN-GRID.md) fixes the comparison before recognition. Recompute the published totals with Python 3.13 without loading any images or models.

```sh
python3.13 -IBS Tests/Architecture/geometry45.py --collection 47 --report docs/ACCURACY-GRID.csv Tests/Architecture/repeat47.csv
python3.13 -IBS Tests/Architecture/geometry/axes47.py --report Tests/Architecture/geometry/axes47.csv
```

For a new run, follow the staging instructions below in separate checkouts. Use [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) as `BASE`, [1687265](https://github.com/gioguidi/LocalTable/tree/16872651ff77ec11957e726e824518d4ad6d8497) as `PREVIOUS`, and [8133620](https://github.com/gioguidi/LocalTable/tree/8133620cb36e67fc10d79798be21d14f4c410280) as `PILOT`. Rebuild the [six groups](../PublicFilings/README.md#collection-47) under a fresh `$WORK/datasets` folder. Use this checkout to score the three builds.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry45.py --collection 47 "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/PublicFilings/paired_placement.py "$WORK/previous" "$WORK/candidate"
"$PYTHON" -IBS Tests/PublicFilings/offsets.py "$WORK"/candidate/*-test
```

The [paired diagnostic](../PublicFilings/paired_placement.py) reserves all correct placements retained by both builds, then matches remaining gains to available copies within each image, including their sign and percentage scale. A repeated amount can only match once per copy. A match elsewhere shows availability. It does not show which original cell supplied the number. Run the separate [row and column diagnostic](geometry/README.md#collection-47) after the timing comparison.

For the [post-fix check](guard47.csv), stage [550c611](https://github.com/gioguidi/LocalTable/tree/550c6117f5dfb6325841ef08822e3cd7cbdd7efd) in `FINAL`. A value of 1 in `identical` means the saved recognition record and both conversions matched the previous build, ignoring elapsed time and run identifiers.

```sh
for group in financial history textbook banks international photos
do
  "$PYTHON" -IBS Tests/Architecture/geometry45.py --collection 47 --batch "$FINAL" "$WORK/datasets/$group-test" "$WORK/final/$group-test"
done
"$PYTHON" -IBS Tests/PublicFilings/paired_placement.py "$WORK/previous" "$WORK/final"
```

## Collection 46

The [plan](../../docs/PLAN-ALIGNMENT.md) covers placement, accuracy, timing, and a separate sidebar exercise. Recheck the published scores without images or a Mac using Python 3.13.

```sh
python3.13 -IBS Tests/Architecture/geometry45.py --collection 46 --report docs/ACCURACY-ALIGNMENT.csv Tests/Architecture/repeat46.csv
```

For a fresh run, stage [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0), [3b7890e](https://github.com/gioguidi/LocalTable/tree/3b7890ec73c96c4f411514db5f6fc52aa8bd0bb7), and [ab096ab](https://github.com/gioguidi/LocalTable/tree/ab096ab719e1bfd8aeff2335256fa3f26422a02e) as `BASE`, `PREVIOUS`, and `PILOT`. Follow the same staging instructions as collection 45. Rebuild the [six groups](../PublicFilings/README.md#collection-46) in a new `$WORK/datasets` folder. The runner schedules the primary and reverse-order batches and checks the inventories again before scoring.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry45.py --collection 46 "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
node Tests/Architecture/shift_replay.cjs "$WORK/candidate" --headings > "$WORK/headings.jsonl"
"$PYTHON" -IBS Tests/Architecture/shift_report.py "$WORK/candidate" "$WORK/headings.jsonl"
"$PYTHON" -IBS Tests/Architecture/heading_audit.py "$WORK/candidate" "$WORK/headings.jsonl" Tests/Architecture/heading46.jsonl
"$PYTHON" -IBS Tests/PublicFilings/offsets.py "$WORK"/candidate/*-test
```

The heading replay checks each offered action using the real pane handlers, a saved conversion, and a simulated Excel host. It checks values, percentages, precision, formatting, highlights, confirmation, and reset. The scorer loads references separately and asks how many placements a perfect choice could recover. The test caption is a placeholder for the new row. Only numeric positions earn credit.

The [saved choices](heading46.jsonl) record a separate AI reviewer’s decisions based on the public images and proposed cell text alone. The audit applies a choice only if the pane offered it. This developer exercise used the original top-row control. It does not measure human performance. For a regression check of the later row selector, add `--all-rows` to the Node command on earlier development data. Use the resulting file with `shift_report.py` only. Multiple available insertion points need separate decisions.

## Collection 45

The [plan](../../docs/PLAN-GEOMETRY.md) fixes the sample and release criteria before recognition. Recompute the published comparison offline with Python 3.13.

```sh
python3.13 -IBS Tests/Architecture/geometry45.py --report docs/ACCURACY-GEOMETRY.csv Tests/Architecture/repeat45.csv
```

For a new run, follow the staging instructions below for three separate checkouts. Use [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) as `BASE`, [60d7ee5](https://github.com/gioguidi/LocalTable/tree/60d7ee5a7bde61b5c5723d8b4c39026950262625) as `PREVIOUS`, and [d3efb5f](https://github.com/gioguidi/LocalTable/tree/d3efb5fdca71beb0dee5cf4476643d7dea60d1ff) as `PILOT`. Reuse the same native binary and model assets after checking Swift source equality. Rebuild the [six groups](../PublicFilings/README.md#collection-45) under an empty work directory. Launch from this reporting checkout, with other recognition tasks stopped.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/geometry45.py "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
```

The runner freezes reader and image inventories and reuses the scoring columns described in collection 44. It automatically runs a separate reverse-order sample. Keep the primary and repeat CSVs separate. Per-group preparation times go to standard output.

### Optional shift audit

Replay the saved Automatic conversions in the simulated sidebar. For every available shift, check that the first click waits for confirmation, the second writes the expected permutation, and resetting preserves the original conversion request. The script checks numbers, percentage precision, formats, and highlights. No workbook or clipboard is involved. Only the second command reads the answer key. It reports the most a user could gain with perfect choices, including the option to leave the table alone.

```sh
node Tests/Architecture/shift_replay.cjs "$WORK/candidate" > "$WORK/shifts.jsonl"
"$PYTHON" -IBS Tests/Architecture/shift_report.py "$WORK/candidate" "$WORK/shifts.jsonl"
```

## Collection 44

The [registration](../../docs/PLAN-ANCHORS.md) covers three readers, 300 images, and a separate repeatability check. To inspect the published scores without reading any images, use Python 3.13 from the repository root.

```sh
python3.13 -IBS Tests/Architecture/anchor_report.py docs/ACCURACY-ANCHORS.csv Tests/Architecture/repeat44.csv
```

For a fresh experiment, prepare separate staged checkouts using the instructions below. Set `BASE` to [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0), `PREVIOUS` to [44ff157](https://github.com/gioguidi/LocalTable/tree/44ff1576353f07c21566219ac651ac2168097da5), and `PILOT` to [be6369b](https://github.com/gioguidi/LocalTable/tree/be6369bc44b3745e2b59f261f2c5f85282d00585). The native source is unchanged. Use the same binary and bundled models in each checkout. Rebuild all [seven input groups](../PublicFilings/README.md#collection-44) into a fresh `$WORK/datasets` directory. Run the scripts below from the reporting checkout.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/anchors.py "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/Architecture/anchor_repeat.py "$BASE" "$PREVIOUS" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/Architecture/anchor_report.py "$WORK/results.csv" "$WORK/repeat/results.csv"
node Tests/Architecture/review44.cjs "$WORK/candidate" > "$WORK/review.csv"
```

The primary CSV has three rows per case. `newSign`, `newScale`, and `newPeriod` compare risk positions to the release. The `vsPrior` columns compare to the preceding experiment. `axesTargets` counts target numbers in references with at least one header row and one label column. Those axes can still be ambiguous. `labeled` checks a unique matching row label and the original column index. `linked` additionally checks the heading, section, and currency context. `single` and `ordered` are answer-key diagnostics. The reader never sees them.

The sidebar replay walks unresolved choices with the saved automatic conversion. It checks that the preview cells match and nothing is inserted. `locations` counts unresolved choices, `grouped` counts locations offering a narrower filter, and `keep` counts visible Keep buttons. A person still needs to check the source. This does not measure review time.

The [development confidence audit](confidence44.py) expects archived collection 43 candidate outputs under `dist/benchmarks/selection43/candidate`. The [extra crop trial](crops44.py) takes the same folder and the preceding runtime as its two arguments. Both scripts are diagnostics and leave recognition policy unchanged.

## Collection 43

The [layout selection study](../../docs/ACCURACY-SELECTION.md) uses seven groups and 160 images. The older 39-image runner below has different group sizes. To audit the published per-image measurements without any OCR dependencies, run the following command at the project root.

```sh
python3.13 -IBS Tests/Architecture/selection_report.py docs/ACCURACY-SELECTION.csv
```

To repeat recognition, follow the staging instructions below with `BASE` on 2.12.0 and `PILOT` on [ea92df7](https://github.com/gioguidi/LocalTable/tree/ea92df7a80aeb0a2741d4c2f22905f443dbce381). Prepare the [seven locked groups](../PublicFilings/README.md#collection-43) in a fresh `$WORK/datasets` directory. Run the following commands from the checkout containing this guide. Keep the two readers and input files unchanged. Each process prepares its reader once per batch. At most two recognition batches run concurrently.

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/selection.py "$BASE" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/Architecture/selection_report.py "$WORK/results.csv"
"$PYTHON" -IBS Tests/Architecture/selection_flags.py "$WORK" --details
"$PYTHON" -IBS Tests/Architecture/selection_flags.py "$WORK" --repeat --details
"$PYTHON" -IBS Tests/PublicFilings/alignment_limits.py "$WORK/candidate/"*-test
```

The [plan](../../docs/PLAN-SELECTION.md) fixes the automatic comparison. The following diagnostics have different purposes and stay outside those scores.

- **Development layouts.** Stage [cb7f60d](https://github.com/gioguidi/LocalTable/tree/cb7f60d18168762756465982b07d58a172a00f03) as `PREVIOUS`. Point `OLD` to the parent directory of the rebuilt collection 39–42 work folders. The diagnostic compares complete intermediate grids in memory, using each image's native read once. The published run cached the native requests privately by image digest. The reference convention is used only to score the returned grids
- **Previous build.** One extra read per new image estimates how much changed since the preceding research branch. It has no paired reverse pass
- **Manual choices.** Stage this checkout as `$TIP/runtime`. The [simulator](choices.cjs) uses saved first-pass candidate readings and the real converter with a simulated Excel host. It tries every offered column under each convention in separate sessions, then tests omission of added spacer rows in another fresh session. It supplies no answer key to the sidebar. `newWrong` counts newly erroneous numeric positions or extras, including previously blank or text cells. `errorsRemoved` counts positions that no longer hold a numeric error

```sh
"$PYTHON" -IBS Tests/Architecture/alternatives.py "$PREVIOUS/runtime" \
  "$OLD/accuracy-216" "$OLD/architecture-30" "$OLD/body-grid" "$OLD/row-layout" > "$WORK/alternatives.csv"
for group in textbook-test history-test financial-test international-test scans-test photos-test banks-test; do
  "$PYTHON" -IBS Tests/Architecture/selection.py --batch "$PREVIOUS" \
    "$WORK/datasets/$group" "$WORK/previous/$group"
done
"$PYTHON" -IBS Tests/PublicFilings/impact.py "$WORK/previous" "$WORK/candidate" \
  textbook-test history-test financial-test international-test scans-test photos-test banks-test
"$PYTHON" -IBS Tests/Architecture/selection_manual.py "$TIP/runtime" "$WORK" "$WORK/manual.csv"
```

## Collections 40–42

All three trials use the same commands and group sizes. Start a separate work directory for each. Keep `BASE` on 2.12.0. Use the same version of the scoring scripts throughout a comparison. Run the analysis from a checkout containing this guide. The frozen readers predate some of the reporting tools.

| Trial | Checkout for `PILOT` | Public inputs |
| --- | --- | --- |
| Heading reconstruction | [ef723fc](https://github.com/gioguidi/LocalTable/tree/ef723fc301e4674f086e2376d53ef090b66840d2) | [Collection 40](../PublicFilings/README.md#collection-40) |
| Independent rows and columns | [4f620db](https://github.com/gioguidi/LocalTable/tree/4f620db83ab7cda9e1367dcf879f66e7eedfefc4) | [Collection 41](../PublicFilings/README.md#collection-41) |
| Two-period statements and ruled layouts | [28a34ba](https://github.com/gioguidi/LocalTable/tree/28a34ba303b3054113747f6161e8f1b0ab8ea87b) | [Collection 42](../PublicFilings/README.md#collection-42) |

## Reproduce the paired experiment

1. Prepare separate checkouts of [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) and the chosen pilot above. Make a staged `runtime` folder in each checkout. Use the same Apple silicon Mac, Python 3.13, Node.js, Swift binary, OCR dependencies, and model files. The paired runner checks the pane against each checkout. The pilot used the same staged 2.12 binary in both builds because the Swift sources were identical. Independently compiled binaries may differ. Verify matching sources before sharing the binary at staging time
2. Follow the five public input guides in the corresponding collection. Place each rebuilt group under `$WORK/datasets` with the exact group name from the table. Use a new work folder under `dist/benchmarks`. Each group needs `LOCK.sha256`, `references.json`, `images.json`, and the corresponding `images` directory. Only pixels go to recognition. Keep all intermediate images and reader outputs outside Git
3. Use the same optional readers in both staged runtimes. The pilot enabled PP-OCRv5 in `third-vendor` and the Fin model. Use staged assets only. Never copy a live installation's private settings, credentials, or certificates. Set `BASE`, `PILOT`, and `WORK` to the absolute paths above, then run from the project root

```sh
source Pane/python.sh
"$PYTHON" -IBS Tests/Architecture/paired.py "$BASE" "$PILOT" "$WORK"
"$PYTHON" -IBS Tests/Architecture/report.py "$WORK" "$WORK/results.csv"
```

The runner checks input hashes, isolates each reader in its own process, and tests the actual sidebar conversion against a simulated Excel host. It alternates reader order by group and reverses the order on the second run. Each batch starts with the bundled sample. The recorded seconds exclude this preparation call, simulated Excel insertion, and conversion. System load can still affect time-limited recognition steps.

## Interpret the results

The CSV has four records per image. `baseline` and `reverse-a` are 2.12.0. `candidate` and `reverse-b` are the frozen pilot. A source number identifies one document across both passes. `placed` counts typed numbers with the correct position, sign, and percentage scale. `covered` and `linked` count targets with identifiable context and those that also have the correct value under the [conservative context check](../PublicFilings/ASSOCIATION.md). `hidden` includes incorrect and extra numbers without an individual warning, even if a separate table warning stopped insertion. `complete` requires the reference dimensions, every number correct, and no extras in the scored body.

The `newSign`, `newScale`, and `newPeriod` fields screen for newly exposed risks at reference coordinates. A shifted row can trigger these screens. Inspect the printed table before calling a risk an actual change of sign, scale, or period. See the [heading comparison](../../docs/ACCURACY-3.0.md) and [independent grid results](../../docs/ACCURACY-BODY-GRID.md). Recompute the published comparisons and paired intervals offline with the following commands.

```sh
python3.13 -IBS Tests/Architecture/report.py docs/ACCURACY-3.0.csv
python3.13 -IBS Tests/Architecture/report.py docs/ACCURACY-BODY-GRID.csv
python3.13 -IBS Tests/Architecture/report.py docs/ACCURACY-ROW-LAYOUT.csv
```

## Check whether the new layout detectors apply

For the [two-period study](../../docs/ACCURACY-ROW-LAYOUT.md), the [proposal diagnostic](proposals.py) runs after the comparison. Run this command from the checkout containing the diagnostic, pointing at the frozen candidate and completed work directory.

```sh
python3.13 -IBS Tests/Architecture/proposals.py "$PILOT" "$WORK" > "$WORK/proposals.csv"
```

The diagnostic checks the staged candidate and dataset hashes against the run manifest. It reads each public image afresh with the same native binary and sends that draft to the two early detectors in their normal order. A proposal must require review. The [saved results](proposals42.csv) distinguish an annual or ruled proposal, a declined reconstruction, and missing single-grid evidence.

The last two columns count signed amounts that match the reference at the same position under the reference number convention. Blank fields mean no comparable grid. These counts describe the first draft and the new proposals **before** crop verification, alternate layouts, and Excel number conversion. They cannot establish which route the timed process took. In particular, that process can run out of time before a layout is considered. Never add these observations to the paired scores.

To count misplaced amounts in actual previews, run the existing offset diagnostic once for each build. It identifies the row or column displacement only when the figure is unique in both tables.

```sh
for build in baseline candidate reverse-a reverse-b
do
  python3.13 -IBS Tests/PublicFilings/offsets.py "$WORK/$build/"*-test
done
```

## Test a tighter image

This follow-up compares the 2.12.0 previews of full excerpts with 2.12.0 previews of the same pages cropped just above the units and dates. It is an exploratory test on known examples. Keep these observations separate from the main comparison.

Reviewers marked the [cut coordinates](title_cuts42.json) from the source pixels and reference headings without using OCR results. Each top coordinate is the first pixel row to retain, measured from zero. The row count removes only the corresponding leading reference headings. A null entry means the cut would cross necessary information.

```sh
python3.13 -IBS Tests/Architecture/title_crop.py "$BASE" "$WORK" "$WORK/title-crop"
```

The [paired output](titles42.csv) uses the original release reads already saved under `baseline` and `reverse-a`. It reads each tighter image twice, in opposite orders, with the staged release. Each row gives the same target count before and after the cut. The cropped columns measure placement, wrong or extra numbers without cell warnings, correct numbers flagged, failures, and automatic insert attempts. These figures cannot establish that removing a heading is safe. For example, the ADT crop omits the parent-company qualifier.

## Repeat the period safeguard check

This is a development check after collection 42 was scored. Preserve the completed work directory. Stage [997d502](https://github.com/gioguidi/LocalTable/tree/997d502d3ef1003b9837a234d31adb538dbc4114) as `FOLLOW` with the same assets. The [comparison file](periods42.csv) pairs each saved `candidate` read with one `final` read. Its risk columns use the frozen candidate as the reference. The second Canadian run only checks repeatability.

```sh
for group in scans-test banks-test financial-test history-test textbook-test
do
  "$PYTHON" -IBS Tests/Architecture/paired.py --batch "$FOLLOW" "$WORK/datasets/$group" "$WORK/final/$group"
done
"$PYTHON" -IBS Tests/Architecture/paired.py --batch "$FOLLOW" "$WORK/datasets/scans-test" "$WORK/final2/scans-test"
"$PYTHON" -IBS Tests/PublicFilings/impact.py "$WORK/candidate" "$WORK/final" scans-test
```

To audit all groups with the same context checks, run the following command at the repository root.

```sh
"$PYTHON" -IBS - "$WORK" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, "Tests/Architecture")
import report
report.summary(report.collect(Path(sys.argv[1]), ("candidate", "final")))
PY
```
