# Financial image benchmark

Use three separate scores to track OCR, Excel number conversion, and review decisions. Together these sets cover 511 images and 8,878 amount positions. Count the 41 public images separately because some show the same table at two resolutions.

| | [Public reports](PublicFilings/README.md) | [Synthetic baseline](benchmark_financial.py) | [International holdout](financial_holdout.py) |
| --- | ---: | ---: | ---: |
| Images | 41 | 120 | 350 |
| Amount positions | 1,074 | 1,861 | 5,943 |
| Sources | 25 excerpts | 12 scenarios | 25 new scenarios |

The holdout includes sales, credit, margins, rates, reserves, and expenses. Every scenario appears in 14 different renderings, each with new values. The tables vary in width, typeface, contrast, alignment, compression, and rotation. They include comma and point decimals, narrow spaces and apostrophes between thousands, signed percentages, accounting parentheses, and totals rounded independently of their components. Seventy blank cells test whether the output preserves the distinction between an empty cell and zero.

Keep the holdout separate when adjusting the reader. Once a result has informed an OCR or policy change, describe subsequent runs on those same images as development checks. These are generated examples, including the simulated scan effects. They do not establish performance on real scans.

## Run locally

Use the [Mac build tools](../docs/INSTALL.md#dependencies) and Node.js 20 or later. From the repository root, build the helper once. Then run the suites with separate, fresh work directories.

```sh
set -e
source Pane/python.sh
./Pane/stage.sh
"$PYTHON" -I -B -S Tests/benchmark_financial.py --root dist/pane/stage --work dist/financial
"$PYTHON" -I -B -S Tests/benchmark_financial.py --root dist/pane/stage --work dist/holdout --holdout
```

To use the installed helper, replace `dist/pane/stage` with `"$HOME/Library/Application Support/LocalTable"` and run from the matching checkout. Keep the optional reader configuration the same between comparisons. The Swift renderer uses local Mac fonts. Only image bytes go to OCR. A [simulated Excel host](PublicFilings/replay.cjs) exercises the pane without reading the clipboard or editing a workbook. After staging, both synthetic suites run offline.

Use `--render-only` to inspect images and references, or `--limit 2` to check a couple of images. For a test of the scorer alone, run `python3.13 -I -B -S Tests/test_benchmark_financial.py`.

## Run the holdout in batches

As an alternative to one 350-image run, use seven batches of 50. Each batch covers all 25 scenarios twice. Use the same checkout, helper, and work directory for all seven commands. A failed batch can be rerun on its own. Separate batches can run concurrently, but processor contention changes timing and may trigger extra fallback reads. Use sequential runs on an idle machine for speed comparisons.

```sh
set -e
source Pane/python.sh
for n in 1 2 3 4 5 6 7; do
    "$PYTHON" -I -B -S Tests/benchmark_financial.py --holdout --batch "$n" \
        --root dist/pane/stage --work dist/holdout-batches
done
"$PYTHON" -I -B -S Tests/benchmark_financial.py --holdout --combine --work dist/holdout-batches
```

Combining reads the records from each batch, checks the references, input hashes, reader fingerprints, and run identifiers, and calculates a single median across all 350 reads. Use a fresh output directory for a new build.

## Interpret the results

`scores.json` contains the Automatic mode summary and individual results. Keep the input images, hashes, `references.json`, and `outputs/` when comparing builds. The same seeds reproduce the source figures. Rendered pixels may differ with macOS and font versions.

- **Numbers.** `typed` requires the exact signed number and correct percentage flag at the original coordinate. `wrongNumber`, `text`, and `missing` count all remaining amount positions, including those lost to failed reads. Currency symbols, decimal display precision, and styling are outside this score
- **Grid.** `layoutErrors` counts images with a split, missing table, or changed dimensions. Misaligned values are scored in their actual output positions. `complete` requires the original shape and all amounts correct
- **Text and blanks.** `headerErrors` and `rowLabelErrors` compare the first row and the remaining first-column cells exactly, including accents and capitalization. Their sum is `labelErrors`. `blankErrors` counts missing or filled blank cells. `allCorrect` requires a complete grid with no text or blank errors
- **Review.** `typedOrange` counts correct numeric cells flagged in the preview. `correctLabelOrange` counts flagged headers and row labels with matching text. Compare these with the wrong-number and automatic insertion counts before relaxing review rules
- **Automatic insertion.** `attempts` counts simulated writes. `unsafeAttempts` counts each attempt with any scored error once. The overlapping subsets `attemptsWithWrongNumber`, `attemptsWithMisses`, and `attemptsWithLabelErrors` identify incorrect numeric proposals, incomplete grids, and text discrepancies respectively
- **Time.** `medianSeconds` and `maxSeconds` measure recognition only. Check `readFailures` and `fallbackImages` alongside timing
