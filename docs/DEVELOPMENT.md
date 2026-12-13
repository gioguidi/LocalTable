# How LocalTable works

[Walkthrough](../README.md) · [Install and dependencies](INSTALL.md) · [Contribute](../CONTRIBUTING.md)

## From clipboard to cells

1. Excel loads the [manifest](../Pane/manifest.xml.in) and the [task pane](../Pane/public/taskpane.html) from a local HTTPS service. The Home command opens an idle pane. An explicit clipboard request asks the Swift worker for one snapshot
2. [Structured input](../Pane/structured.py) reads rectangular tab-separated cells or the visible fragment of a copied HTML table. Where both exist, hidden cells and selection boundaries take precedence over the plain text. A rejected HTML selection can use an image fallback. Raw HTML never runs in the pane. The [Swift worker](../Sources/LocalTableOCR) also extracts simple text-based PDF tables with PDFKit, checks placement against the rendered page, and reports skipped pages
3. For images, Apple Vision identifies cells. [Tesseract](../Pane/second_reader.py) reads the same regions with a separate local model. A small or dense image can be enlarged, and [layout recovery](../Pane/fast_layout.py) can split nearby blocks. A fallback using two Tesseract passes requires manual insertion
4. [Reading selection](../Pane/choose_reading.py) weighs the observed strings, close-ups, and surrounding formats. The optional [third reader](../Pane/third_reader.py) checks up to 24 disputed crops with a 1.4-second timeout within the recognition budget. It can support or contest an existing reading. The pipeline has no generative model
5. [Financial checks](../Pane/finance.py) recognize common labeled relationships. [Import policy](../Pane/public/policy.js) determines which tables qualify for automatic insertion. The [Excel integration](../Pane/public/excel.js) checks the destination, writes typed cells, and retains a single in-memory undo record for the open pane

### Rounding and uncertainty

Suppose sales of `100` and costs of `67` give gross profit of `34`. The printed values appear off by one. If each amount is rounded to a whole unit, the three displayed numbers can jointly differ by up to `0.5 + 0.5 + 0.5 = 1.5`. A one-unit gap is plausible. A larger unexplained gap warrants review.

The allowance follows each printed precision. Rate checks use intervals for the amount, base, and rate. Missing terms, detected masks, mixed currencies, and ambiguous formats can prevent a check. A mathematical identity alone cannot justify a new reading. For a correction, an observed alternative also needs supporting image evidence. Unrecognized relationships receive no check.

The [preview checks](../Pane/public/validation.js) use the same local conversion route as insertion. Each block receives a fresh arithmetic report based on the typed values and percentage flags. A format change or edit cancels the previous preview request. Auto-insert checks again before handing values to Excel. An unresolved separator, material disagreement between numeric readings, or failed total stops the write.

### Practical limits

- The main Vision request has a five-second timeout. Subsequent checks, fallback, rendering, and conversion add time. A background warm-up uses the bundled example when necessary
- Image layout can merge cells, lose a spanning title, or group nearby tables incorrectly. English OCR can struggle with unfamiliar scripts. Both readers can share an error
- PDF imports support simple layouts. Hidden content, annotations, or complex drawing operations can prevent direct extraction. Use a tightly cropped screenshot if the original and the preview disagree
- The sidebar’s formatting is approximate. Undo tracks the most recent import while the pane is open. It does not implement a workbook-wide undo stack

## Development checks

Use an Apple silicon Mac and the [build dependencies](INSTALL.md#dependencies). For Swift unit tests use full Xcode 26 or newer. JavaScript tests use Node.js 20+ and its built-in test runner. No npm packages are needed. From the project root, run the following in a shell.

```sh
set -e
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
./Pane/stage.sh
xcrun swift test
for test_file in Pane/test_*.py Tests/test_*.py; do
  /usr/bin/python3 -I -B "$test_file"
done
node --test Pane/test_*.js
```

The tests exercise Swift recognition and conversion, synthetic PDF generation, clipboard parsing, financial checks, reader policy, local HTTPS behavior, and Excel insertion against a simulated workbook. The tests use no personal clipboard input. Stage the worker first so image tests can load the isolated native libraries.

## Benchmark

Run against the default two-reader staged build, or omit the path to test your installed configuration.

```sh
/usr/bin/python3 -I -B Tests/benchmark_accuracy.py dist/pane/stage --details
/usr/bin/python3 -I -B Tests/benchmark_accuracy.py --details
```

The [benchmark](../Tests/benchmark_accuracy.py) reads the ten [reader examples](../Tests/ReaderFixtures) and five [holdout examples](../Tests/AutomaticFixtures) once each. It also tests eight of those images at 60% width and height. Expected values stay outside the OCR requests. Timing includes local processing and conversion, excludes resizing and any Excel write, and does not measure installation.

One run of version 1.4.1 on an Apple M1 Pro with the optional third reader enabled produced the following results.

| Measure | Original sizes | Reduced sizes |
| --- | ---: | ---: |
| Tables with the expected grid | 15 / 15 | 8 / 8 |
| Exact strings, including headers and blanks | 677 / 677 | 339 / 345 |
| Exact printed numeric strings | 435 / 435 | 227 / 231 |
| Numeric strings after normalizing full-width parentheses | 435 / 435 | 231 / 231 |
| Correctly typed financial values and percent flags | 361 / 382 | 224 / 224 |
| Financial values retained as text | 21 | 0 |
| Median recognition time | 1.40 s | 2.22 s |
| Median including conversion | 1.43 s | 2.24 s |

The conversion score excludes headers, identifiers, multiples, and the timetable. The 21 values left as text include ambiguous three-decimal quotes and currency-prefixed strings. Four reduced-size mismatches involved parentheses, one was a label, and one a missing dash. The small group overlaps with the original group. These synthetic examples cannot establish general accuracy or the incremental effect of the optional reader.

For an installed-service check, run the following from the repository root.

```sh
/usr/bin/python3 -I -B Pane/check_install.py "$HOME/Library/Application Support/LocalTable"
/usr/bin/python3 -I -B Pane/verify_readers.py "$HOME/Library/Application Support/LocalTable"
/usr/bin/python3 -I -B Pane/verify_readers.py "$HOME/Library/Application Support/LocalTable" --fixtures Tests/AutomaticFixtures
```

### Test in Excel

Use a disposable local workbook. Open the pane, verify it stays idle, and follow the [sample walkthrough](../README.md#your-first-import). Try inserting into the same cells again and confirm that the occupied range is protected. On an empty second sheet, enable Auto-insert and use a copied table. Check that changing the selection during recognition blocks the automatic write. Verify that editing a result prevents a destructive Undo.

## Release checklist

1. Update the manifest, installation instructions, and changelog. Run the development checks from a clean copy and review the files being published. Exclude local identities, private installers, and personal samples
2. Push the reviewed source and version tag. Verify the GitHub source archive against the tag and update the [tap formula](https://github.com/gioguidi/homebrew-tap/blob/main/Formula/localtable.rb) with its URL and SHA-256 checksum. Check that new runtime and setup files are included
3. Test the packaged command, audit the formula, and publish the stable GitHub release. Check that the release, tag, and public tap agree
4. On the publishing Mac, update the existing installation with `brew upgrade gioguidi/tap/localtable` and `localtable install`. If the command is already current, still check the registered sidebar. Verify `localtable --version` and `localtable check` against the release. Confirm the existing identity and optional reader are preserved. Leave open Excel sessions alone and let the user reopen Excel when convenient

## Other targets

The Swift package also includes a standalone preview and `TableCheck`. Build the app with `./script/build_and_run.sh --build`. The [optional VBA integration](../Excel) launches a separate native window through AppleScript. It has its own build tools, can affect Excel’s undo history, and does not provide the multi-reader sidebar. The sidebar does not require either target.
