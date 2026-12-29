# Test a new table reader

Run the [manual boundary diagnostic](geometry/README.md) on development data separately from the [paired experiment](../../docs/PLAN-3.0.md). Neither tool accesses the clipboard, a workbook, or an online recognition API.

## Choose the comparison

Both trials use the same commands and group sizes. Start a separate work directory for each. Keep `BASE` on 2.12.0. Use the same version of the scoring scripts throughout a comparison.

| Trial | Checkout for `PILOT` | Public inputs |
| --- | --- | --- |
| Heading reconstruction | [ef723fc](https://github.com/gioguidi/LocalTable/tree/ef723fc301e4674f086e2376d53ef090b66840d2) | [Collection 40](../PublicFilings/README.md#collection-40) |
| Independent rows and columns | [4f620db](https://github.com/gioguidi/LocalTable/tree/4f620db83ab7cda9e1367dcf879f66e7eedfefc4) | [Collection 41](../PublicFilings/README.md#collection-41) |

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
```
