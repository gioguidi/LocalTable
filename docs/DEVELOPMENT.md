# How LocalTable works

[Walkthrough](../README.md) · [Install and dependencies](INSTALL.md) · [Contribute](../CONTRIBUTING.md)

## From clipboard to cells

1. Excel loads the [manifest](../Pane/manifest.xml.in) and the [task pane](../Pane/public/taskpane.html) from a local HTTPS service. The Home command opens an idle pane. The clipboard button starts one native snapshot alongside destination capture. ⌘V uses the paste event’s own data, including its image fallback
2. [Structured input](../Pane/structured.py) reads rectangular tab-separated cells or the visible fragment of a copied HTML table. Where both exist, hidden cells and selection boundaries take precedence over the plain text. A rejected HTML selection can use an image fallback. Raw HTML never runs in the pane. The [Swift worker](../Sources/LocalTableOCR) also extracts simple text-based PDF tables with PDFKit, checks placement against the rendered page, and reports skipped pages
3. For images, Apple Vision identifies cells. [Tesseract](../Pane/second_reader.py) reads the same regions with a separate local model. A small or dense image can be enlarged, and [layout recovery](../Pane/fast_layout.py) can split nearby blocks. If the original grid appears incomplete, [column recovery](../Pane/recover_layout.py) looks for recurring amount edges, preserves the original pixels for redaction checks, and improves contrast on textured scans. In 2.12, recovered layouts need manual insertion even when the independent line and column checks pass. The fallback using two Tesseract passes requires manual insertion
4. [Reading selection](../Pane/choose_reading.py) weighs the observed strings, close-ups, and surrounding formats. The optional [third reader](../Pane/third_reader.py) checks up to 24 disputed crops with a 1.4-second timeout within the recognition budget. It can support or contest an existing reading. The pipeline has no generative model
5. [Financial checks](../Pane/finance.py) recognize common labeled relationships. [Import policy](../Pane/public/policy.js) determines which tables qualify for automatic insertion. The [Excel integration](../Pane/public/excel.js) checks the destination, writes typed cells, and retains a single in-memory undo record for the open pane

### Research sidebar controls

These controls belong to the [collection 43 experiment](ACCURACY-SELECTION.md). The supported [2.12.0 release](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) has its own [walkthrough](../README.md).

1. Leave **Numbers** on **Automatic**. Open **Compare number formats** when the original has ambiguous separators. Pick a column and compare every listed value with the picture. For example, `5,500` can mean 5500 or 5.5. Select **US** or **European**, then **Apply to this column**. Only the listed cells change. **Other warnings** offers a read-only sample
2. Verify the table and destination, then insert manually. A number format cannot resolve conflicting digits. Editing a cell resets the choices in that table because the edit can change the evidence for the entire table. **Reset column formats** clears the selected table's overrides. Changing the global **Numbers** setting clears all overrides
3. If an image was split into same-width tables, **Stack all tables** keeps one blank row between sections by default. Choose **Omit added blank rows** only if the picture shows a continuous table. Check the starting rows relative to the import and confirm before inserting. The option preserves blanks within sections. It is unavailable with column overrides or multi-page PDFs

The [choice simulation](../Tests/Architecture/choices.cjs) exercises both formats and the spacer option independently. Each session starts with the same saved OCR result. The choices are never used in automatic recognition scores.

### How the image-first grid works

The [collection 47 experiment](ACCURACY-GRID.md) checks horizontal whitespace and repeated right edges independently of the words, then tests up to six physical crops against a draft. The [four-way diagnostic](../Tests/Architecture/geometry/README.md#collection-47) measures how much the same single-pass reader changes with annotated rows, columns, or both.

For stacked dates, the recovered first row owns one pair of verification crops per date. Each pair is also checked for masking. The research branch stops layout changes once those crops are assigned. Moving the first row without moving its checks could verify the wrong heading. See [the regression tests](../Pane/test_statement_layout.py).

[The 2.12 detector](../Pane/ink_grid.py) estimates row centers from vertical strips of the image and, separately, looks for white space across the page. Each row votes for gaps between columns. A wide caption can cross a gap without erasing the votes below it. Neither search needs a date or reads a word. Vision still runs first in the service. Its word positions enter this detector only after the boundary search.

A candidate must account for each observed line once, have at least three fully populated rows of figures, and recover content the earlier grid missed. Changing the number of rows alone is insufficient. A title can span several cells. The reader retains the original pixels for mask checks, then sends the selected cell crops to the existing second reader. This runs inside the usual time budget. A replacement always needs review, even if the readers agree.

[Layout tests](../Pane/test_ink_grid.py) cover undated headings, a centered row label, cell boundaries, missing observations, ties with the original, masks, and the time limit. [Collection 35](../Tests/PublicFilings/README.md#collection-35) tests placement with three versions of the full reader.

### Financial table layout

On a single accounting schedule, [statement recovery](../Pane/statement_grid.py) can group repeated right edges of printed amounts with cents. It keeps detail and total columns separate and carries wrapped labels to the next line. It declines ambiguous signs and overlapping crops.

For some multi-year grids, [the layout step](../Pane/table_structure.py) can try [Table Transformer Fin](../Tests/StructureModel/README.md) once. The model receives the image in an isolated local process. It has at most 2.3 seconds and must leave at least two seconds for other checks. The worker verifies the model before loading it. Other readers supply every character. The model proposes boundaries, which the reader checks against Vision text rectangles, existing headings, and masked regions. A missing model, timeout, or rejected proposal leaves the prior draft available. The model may not change a single native grid solely to add or remove rows when the column count matches. The single-period rule also needs evidence of an incorrect column count. These repairs require review.

After this step, independent text lines can support a different grid. The reader checks for repeated year positions, multiple amounts per column, and preservation of each row’s signed figures. It can split repeated month and day labels above each year, remove extra gutters, and join a wrapped label or a shared period caption. It checks the original and proposed crops for redactions and keeps the review requirement. Review the [alignment tests](../Pane/test_table_structure.py) and [statement tests](../Pane/test_statement_layout.py) when changing these rules.

A separate layout check starts with the printed amounts. It looks for at least three complete rows with aligned right edges, maps those rows back to the existing grids, and checks column order and signs. The native grid, a layout from the optional model, and a grid built from positioned text are available only when their respective checks pass. No extra model call is required. A layout change always requires review.

The statement reader uses [printed baselines](../Pane/statement_grid.py) to check which dates, units, and figures share a row. It can recover a collapsed schedule when the printed years and repeated right edges agree. It checks signs and word order within fused cells. A separate [caption check](../Pane/recover_layout.py) can restore missing titles above intact year columns. The [financial grid check](../Pane/table_structure.py) also tests for detached accounting columns and fragments sharing a single year axis. For ruled photos it checks for a narrow empty strip above the printed border. Repaired grids require review.

[Caption recovery](../Pane/recover_layout.py) checks for repeated groups of years, a detached scale, and a title sharing the label column. It checks the first body amounts before restoring a line. [Table reconstruction](../Pane/table_structure.py) can reconnect a separate heading to a continuous block of amounts. It checks the printed dates against the column positions, the vertical gap, and the original crops. Both paths keep a layout warning.

The [2.13 experiment](ACCURACY-2.13.md) adds one more check in [row alignment](../Pane/row_alignment.py). It locates the first and last rows with two amounts, checks the labels against positioned text, and requires a separate Tesseract crop to confirm an amount in the same column at both ends. Two different tolerances for grouping printed lines must yield the same heading. Existing heading words, numbers, and units must survive. The new proposal reuses the body cells and their source rectangles and requires manual insertion.

In the [2.14 experiment](ACCURACY-2.14.md), if heading recovery declines, [amount rows](../Pane/amount_rows.py) builds a second layout from the right edges of amounts in the original image. It needs three observations per column and at least two rows spanning all the columns. It allows blanks, separate currency symbols, and a supported wrap in a row label. Both the straight and wrapped drafts have to account for every observation. An existing amount or standalone year must survive in order within its column. When more figures become separate cells, Tesseract checks the first and last newly observed amounts on enlarged crops. It never uses a subtotal to fill in a digit. The [layout tests](../Pane/test_amount_rows.py) cover missing words, masks, uncertain splits, and a deadline reached before work begins.

### Verifying numeric rows in the 2.16 experiment

A missing caption is safe to restore only if the rows below it already agree. [The numeric row check](../Pane/amount_rows.py) groups the positioned text by baseline and looks for repeated right edges. The first, middle, and last parts of the table must each contain a complete row. One mapping must explain every intervening figure and blank. Periods, qualifiers, and units stay over the same series. A footnote alone cannot distinguish two columns for the same year.

[The second reader](../Pane/second_reader.py) can use that evidence before it checks individual cells. A suspect grid may have detached currency symbols, a redundant label column, or missing years or labels. A replacement must account for each observation once and pass the mask checks. The worker verifies the new crops and leaves the table in review. After verification, a separate caption repair must preserve all prior review evidence and pass the numeric row check too.

The new checks run on a single original-scale image of up to six million pixels with at most 500 observations. On images above four million pixels, the later comparison only considers a missing caption. The eight-second server budget remains in place. See the [synthetic cases](../Pane/test_numeric_block.py) and [test plan](PLAN-2.16.md).

### Comparing layouts in the 2.15 experiment

[Layout selection](../Pane/layout_choice.py) starts after the original cell, crop, and financial checks. It only runs on one image grid at original scale with at least 650 ms left. It stops scheduling work after 350 ms. The parent still controls the eight-second budget. A reader error keeps the original draft.

- Compare the original with heading and amount-row proposals. Keep the sequence of amount rows, including their sign, text, and empty slots. Match labels to their amount rows and keep period and scale cues in column order. A lost dispute, image snippet, or arithmetic warning blocks the change
- Restore an isolated missing caption only above an intact grid under review. Multiple lines can be a wrap. An extra line needs separate evidence such as a scale
- For a repeated currency or unit below each heading, require two positioned lines per occupied cell, the same combined text, and a fresh exact Tesseract read of every separated line. Only these reads supersede the joined crops. A competing unit or date blocks the split
- For two plausible breaks of a text-only title, preserve the original layout by default. [The sidebar](../Pane/public/policy.js) offers a reversible choice before editing. The body, warnings, and row links move together. No choice accepts the other OCR decisions or enables automatic insertion

The first and last review rows share the existing preview budget. Missing or masked crops leave the row index available for manual review. See the [synthetic tests](../Pane/test_layout_choice.py), [predeclared goals](PLAN-2.15.md), and [paired results](ACCURACY-2.15.md).

A section label can also share a row with an item or the previous heading. To separate them, the reader checks two successive indented labels against their signed amounts and looks for ink beside the section label. A second possible split blocks the repair. A detached year heading cannot cross an intervening currency, percentage, or scale change.

The [2.11 row check](../Pane/row_alignment.py) matches repeated amount lines to one statement with distinct annual columns. Each proposed join or split must preserve the order, text, and crops of the amounts. The reader checks the label indentation, continuity of the phrase, and ink in the amount columns. It skips competing joins and rejects a partial repair when a label still has a possible lowercase continuation. Every accepted grid passes the coverage and mask checks and requires review. See the [synthetic regression tests](../Pane/test_row_alignment.py) and [public comparison](ACCURACY-2.11.md).

The [number parser](../Pane/finance_formats.py) can propose a reading for an amount with a second dollar sign before the next period. A scaled dollar statement can also support grouped amounts when at least two columns reconcile independently. A rounded sum can fail this exact check. In that case the rule makes no proposal. The totals never supply missing digits or authorize a write.

When one reading differs only by a detached vertical stroke, the [crop verifier](../Pane/ocr_verification.py) can measure that border. The sidebar requires evidence at the same edge in another row and checks that the amount and its scale are unchanged before resolving a flag. This evidence cannot authorize an automatic insertion.

For a receipt without headings, the reader can separate a single-digit quantity from an item description. Every row must have a visible gap, a separate price, and the same text in the original cells and line readings. Numbered lists, masked regions, and inconsistent column positions prevent the split. Prices still go through normal number conversion.

The number converter treats ambiguous thousands separators as proposals when printed relationships support the interpretation. Examples include a subtotal plus tax that matches the amount paid, or a factor applied consistently across several rows with allowance for the printed precision. Repeated item prices need supporting quantity and price patterns. These checks do not infer missing values. Arithmetic can balance at more than one scale, so separator proposals require confirmation.

### Where to make changes

- [Crop preparation](../Pane/ocr_crops.py) handles pixel operations. [Verification](../Pane/ocr_verification.py) controls bounded retries and which observations can support a reading. [The reader](../Pane/second_reader.py) owns the deadline, masking, and orchestration
- [Statement reconstruction](../Pane/statement_grid.py) requires positioned text and repeated columns of ink. Reconstructed annual statements always require review. Joined labels, split headings, and trimmed dot leaders never authorize a write
- [Parsing](../Pane/finance_amounts.py), [format inference](../Pane/finance_formats.py), and [equations](../Pane/finance_relations.py) are separate from [final validation](../Pane/finance.py). The [currency examples](../Tests/currencies.json) exercise the Python parser, Swift converter, JavaScript presentation, and the independent Excel format allowlist
- [Policy](../Pane/public/policy.js) defines the warning categories used by the preview, validation, and Excel highlights. [The document module](../Pane/public/document.js) owns PDF page selection and joining
- Add runtime files to [the package inventory](../Pane/integrity.py). Keep setup helpers separate. Only static files explicitly listed in [the server](../Pane/server.py) have public routes. Test both the ZIP and the Homebrew path after setup changes

### Multiple PDF pages

For an opened PDF, the helper checks file size and copying permissions before reporting the page count. The pane submits up to 20 selected pages sequentially. The Python helper uses fixed worker commands and passes the validated page number on the first line of standard input, followed by the PDF bytes. Each request includes the file and a page number, so the helper can validate access without keeping an open document or a PDF history. A text page uses native extraction where possible. Scanned pages use local image recognition. The same eight-second limit applies separately to each page.

[Joining](../Pane/public/document.js) requires adjacent pages, one table per page, a matching unambiguous header, and a consistent source type. The pane retains page boundaries, warnings, and cell evidence. A gap ends the current join. Skipped pages require review. The sample, PDF picker, and page plan cannot initiate Auto-insert.

### Rounding and uncertainty

Automatic mode looks for a header below a leading title, tracks currency columns, and separates monetary amounts from measurements. An amount such as `2025` in a body row is still a payment. An unresolved number stays as text and gets a warning. Each stacked table has independent context.

For product comparisons, two or more product columns must show grouped counts on the same row. Each needs either an unambiguous dollar price with a decimal point or two whole-dollar prices. The same products can then support grouping on explicitly labeled total machine or labor hours. The hint applies only to individual cells. A per-unit measurement can still use a decimal comma.

When a proposed number removes a space or duplicated dollar sign, the arithmetic check reads its precision and currency from the same corrected text used for conversion. It checks the actual Excel value against the subtotal. The original reading stays visible, and the proposed correction still requires review.

For large unsigned counts on plain backgrounds, Tesseract checks Vision's reading near the original print size. If the readings disagree, the enlarged view remains available for a retry. When Tesseract supplies both fallback readings, the enlarged view can guide the size of the other crop for large comma-grouped integers. The pane still requires review of fallback results.

The review queue keeps unresolved differences separate from settled readings. The pane retains both readings and can dismiss trailing dots or capitalization differences on plain row labels. A comma-grouped financial amount needs stronger evidence. In Automatic mode, the converter reports eligible signed integers as block-local `groupedUS` coordinates. The pane requires exact agreement between Vision and PP-OCRv5, unchanged digits and sign in the other reading, the matching typed number, and at least two other distinct verified magnitudes in the same column. A fallback, contested reading, or separator retry cannot supply that evidence. The pane rechecks after edits, format changes, and conversion for insertion.

An incomplete table still blocks Auto-insert. Grouping evidence applies to individually checked cells, so a missing reading in an unrelated row cannot disqualify an otherwise verified amount. An unchecked peer never counts as evidence.

Medium-size grouped integers use a crop scaled to the height of the printed digits. The final column can use a narrow extra margin when ink crosses the estimated boundary and ends in a clear gap. Heading and amount crops preserve redactions detected at either width. If Tesseract returns a blank or faint letter fragments for a decimal amount on gray paper, a contrast-adjusted retry must match Vision's entire string with a confidence score of at least 80. A lower confidence match can trigger one final contrast adjustment. A competing numeric reading prevents that retry from clearing the cell.

A self-contained comprehensive income section sometimes ends with a signed noncontrolling interest adjustment and the amount attributable to the parent. Automatic mode can treat commas as thousands separators when the section title repeats as a subtotal, every populated column balances exactly, and at least two distinct columns rule out decimal commas even allowing rounding. Component rows need their own exact sum that also rules out decimal commas. A blank or dash prevents this component check. No printed number is changed or supplied by arithmetic.

For eligible separator disputes, one extra Tesseract pass enlarges up to 12 small crops across the image, with a 300 ms scheduling budget inside the existing deadline. It checks neighboring formats before accepting an observed alternative. The grid keeps the earlier reading available for comparison. A retry cannot authorize Auto-insert or contribute an independent vote.

On a fallback scan, the optional reader can use up to four spare crop slots to check grouped integers that differ by one digit. The proposed value can switch only if PP-OCRv5 and an enlarged Tesseract crop agree on an existing alternative. The check skips redactions and terms in recognized equations. The table still requires review.

Suppose sales of `100` and costs of `67` give gross profit of `34`. The printed values appear off by one. If each amount is rounded to a whole unit, the three displayed numbers can jointly differ by up to `0.5 + 0.5 + 0.5 = 1.5`. A one-unit gap is plausible. A larger unexplained gap warrants review.

The allowance follows each printed precision. Rate checks use intervals for the amount, base, and rate. Missing terms, detected masks, mixed currencies, and ambiguous formats can prevent a check. A mathematical identity alone cannot justify a new reading. For a correction, an observed alternative also needs supporting image evidence. Unrecognized relationships receive no check.

The [preview checks](../Pane/public/validation.js) use the same local conversion route as insertion. Each block receives a fresh arithmetic report based on the typed values and percentage flags. A format change or edit cancels the previous preview request. Auto-insert checks again before handing values to Excel. An unresolved separator, material disagreement between numeric readings, or failed total stops the write.

### Financial evidence and small print

A sum that balances can still be off by a factor of 1,000 if every amount uses the same ambiguous separator. The reader checks other periods, statement labels, explicit currency, and possible alternative scales within rounding tolerances. A complete annual schedule can receive a proposed numeric interpretation while a scale warning blocks Auto-insert. A row labeled gross margin needs evidence of a monetary subtotal before it can borrow the grouping of sales and cost amounts. Rate columns keep their own precision.

The image reader preserves gray edges around tiny characters. For a possible minus joined to a digit, it can space the original pixels apart and read them again. With two readers, the original stays selected for review. If the optional third reader confirms the entire signed number in the unmodified crop, the signed choice can be preselected. Either outcome still requires review.

A blank or split interior row is repaired only when every cell matches a separate text line in a regularly spaced grid. Two adjacent years sharing a column must have distinct text positions, at least three matching pairs of amounts, and a matching transcript across all rows before separation. A genuine gap, incomplete line coverage, or a conflicting label preserves the original grid. The column repair pass compares measured amount edges with the line layout before accepting a narrower split. Reconstructed grids require review.

For a small set of disputed amounts, the third reader can use an enlarged crop in its existing request. The numbers must have the same punctuation and disagree on one digit or repeated instances of the same digit. A change requires exact agreement with the full-image reading and remains flagged. This path skips identifiers, masked or reconstructed tables, and numbers involved in checked equations.

The [heading preview](USAGE.md#fix-a-missing-heading) and [manual shift](USAGE.md#fix-a-shifted-row-or-column) on the research branch change only the confirmed Excel payload. The original grid stays available for comparison. The [printed line and timing trial](ACCURACY-GEOMETRY.md) and [detached caption trial](ACCURACY-ALIGNMENT.md) remain available in their frozen commits. Neither changed recognition results on its new sample.

### Practical limits

- The sidebar allows eight seconds per image or selected PDF page, including an image retry after a rejected paste. The helper gives Vision up to 3.2 seconds when the fallback is installed. A slow snapshot reduces that allowance. Conversion, selection, and writes can take additional time
- After a timeout, the helper can prepare Vision on the bundled example. The research build can wait up to 0.6 seconds for an existing preparation to finish. It first budgets for a 2.1-second read, 4.25 seconds for fallback and checks, and up to 0.75 seconds to enlarge a small PNG. If no spare time remains it skips the wait. The original captured image and the same deadline apply throughout. An idle preparation lock does not confirm that Vision succeeded
- Image layout can merge cells, lose a spanning title, or group nearby tables incorrectly. English OCR can struggle with unfamiliar scripts. Both readers can share an error
- PDF imports support simple layouts. Hidden content, annotations, or complex drawing operations can prevent direct extraction. Use a tightly cropped screenshot if the original and the preview disagree
- The sidebar’s formatting is approximate. Undo tracks the most recent import while the pane is open. Events and range snapshots help detect overlapping edits. A change that arrives after Excel accepts a write or clear cannot retroactively cancel it

## Development checks

Review the [README](../README.md) on every run. When behavior or results change, refresh the relevant instructions, examples, and limitations. Separate experiments from features available through Homebrew.

Use an Apple silicon Mac and the [build dependencies](INSTALL.md#dependencies). For Swift unit tests use full Xcode 26 or newer. JavaScript tests use Node.js 20+ and its built-in test runner. No npm packages are needed. From the project root, run the following in a shell.

```sh
set -e
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
source Pane/python.sh
./Pane/stage.sh
xcrun swift test
"$PYTHON" -I -B -S Pane/package.py
for test_file in Pane/test_*.py Tests/test_*.py Tests/PublicFilings/test_*.py Tests/PublicFilings/*/test_*.py; do
  "$PYTHON" -I -B -S "$test_file"
done
node --test Pane/test_*.js Tests/ExcelSmoke/guards.test.cjs
```

The tests exercise Swift recognition and conversion, synthetic PDF generation, clipboard parsing, financial checks, reader policy, local HTTPS behavior, and Excel insertion against a simulated workbook. Build the ZIP before running the Python tests. The packaged installer test uses a temporary profile and simulated macOS registration to check installation, rejection of modified files, upgrade, rollback, and removal. The [macOS workflow](../.github/workflows/ci.yml) runs these checks on pushes and pull requests and verifies signatures on release tags.

## Benchmark

For the [2.13 readiness comparison](ACCURACY-READINESS.md), run the [collection 48 checks](../Tests/Architecture/README.md#collection-48). The warmed benchmark waits for background preparation between inputs. The separate contention test is necessary to exercise the wait inside the request itself.

Read the [2.16 results](ACCURACY-2.16.md), [2.15 results](ACCURACY-2.15.md), [2.14 results](ACCURACY-2.14.md), [2.13 comparison](ACCURACY-2.13.md), [2.12 release results](ACCURACY-2.12.md), and [2.6.1 validation](VALIDATION.md) before comparing versions. The [150 rendered filing excerpts](../Tests/PublicFilings/expansion/README.md) and [two sets of 22 and 16 paper scans](../Tests/PublicFilings/archival/README.md) use fixed grid positions. Preserve the images, references, and scoring code when comparing builds. After examining results, treat inputs as regression cases. Keep new issuers separate for future evaluations.

The [41 familiar images](../Tests/PublicFilings/README.md) use reviewed maps. The [18 earlier independent images](../Tests/PublicFilings/independent/README.md) helped develop layout recovery. Run one benchmark at a time on the same Mac with the same optional reader. Simultaneous runs can delay Vision, trigger fallback, and change both speed and accuracy. A timed-out scan counts. The runner waits for any resulting model warmup before starting the next case.

To isolate a refactor, replay a prior benchmark directory containing the recorded images, input hashes, and OCR outputs. This runs both Automatic and US conversion through the actual pane handlers and a simulated workbook. It exits nonzero for differences in the request, converted payload, orange cells, status, or automatic write decision. Rerun recognition separately to check layout and performance.

```sh
python3.13 -IBS Tests/PublicFilings/replay_saved.py --root dist/pane/stage dist/filings
```

For the [first 2.10 evaluation](../Tests/PublicFilings/README.md#collection-32) and [separate follow-up](../Tests/PublicFilings/README.md#collection-33), score each printed amount at its original coordinates, then report position-independent recovery and warning counts separately. The [quality script](../Tests/PublicFilings/quality.py) compares matching public images and reports wrong numeric positions that lost their warning. The [impact script](../Tests/PublicFilings/impact.py) measures changes to flags on the same correct numbers and repeats the placement comparison without the largest contributor. The [readiness script](../Tests/PublicFilings/readiness.py) measures unmarked precision including extra numbers, coverage of expected amounts, and exact tables eligible for simulated automatic insertion. Related pages can share the same recognition failure. Keep results grouped by document.

After scoring, run the [displacement check](../Tests/PublicFilings/offsets.py) on one build and one pass at a time. It validates the saved position counts and separates row shifts, column shifts, and amounts that never appear as Excel numbers. It uses reference values and never feeds back into the reader.

```sh
python3.13 -IBS Tests/PublicFilings/offsets.py "$RESULTS"/{financial,scans,photos,textbook}-test
```

For the 2.2 groups, rebuild the [filings](../Tests/PublicFilings/filings22/README.md), [paper scans](../Tests/PublicFilings/scans22/README.md), and [photos and exercises](../Tests/PublicFilings/photos22/README.md) in directories named for the groups. Use the same image and reference hashes for both readers. Keep development, held-out, and supplementary results separate. Once published, all three sets are regression data. Reserve new sources for future evaluation.

### Synthetic tables

The [350-image international stress set](../Tests/FINANCIAL_BENCHMARK.md) tests 25 layouts at 14 settings each. The [120-image financial suite](../Tests/PublicFilings/README.md#synthetic-financial-suite) includes annual schedules, yield percentages, accounting signs, and rounded totals. Run it in addition to the public reports. Report the two groups separately. The smaller baseline below remains available for compatibility.

Run against the default two-reader staged build, or omit the path to test your installed configuration.

```sh
python3.13 -I -B -S Tests/benchmark_accuracy.py dist/pane/stage --details
python3.13 -I -B -S Tests/benchmark_accuracy.py --details
```

The [benchmark](../Tests/benchmark_accuracy.py) reads the ten [reader examples](../Tests/ReaderFixtures) and five [holdout examples](../Tests/AutomaticFixtures) once each. It also tests eight of those images at 60% width and height. Expected values stay outside the OCR requests. Timing includes local processing and conversion, excludes resizing and any Excel write, and does not measure installation.

For an installed-service check, run the following from the repository root.

```sh
python3.13 -I -B -S Pane/check_install.py "$HOME/Library/Application Support/LocalTable"
python3.13 -I -B -S Pane/verify_readers.py "$HOME/Library/Application Support/LocalTable"
python3.13 -I -B -S Pane/verify_readers.py "$HOME/Library/Application Support/LocalTable" --fixtures Tests/AutomaticFixtures
```

### Test in Excel

The opt-in [real Excel smoke test](../Tests/ExcelSmoke/README.md) creates a disposable workbook, exercises the production insertion and Undo code with an Apple Events adapter, and reads back actual stored values and formats. Run `node Tests/ExcelSmoke/run.cjs --live` on an idle Mac after saving and closing your work. The live command stays out of CI.

To check the actual Office.js connection and ribbon, use a disposable local workbook. Open the pane, verify it stays idle, and follow the [sample walkthrough](../README.md#your-first-import). Try inserting into the same cells again and confirm that the occupied range is protected. On an empty second sheet, enable Auto-insert and use a copied table. Check that changing the selection during recognition blocks the automatic write. Verify that editing a result prevents a destructive Undo.

## Release checklist

Use a signed-in GitHub CLI on the publishing Mac. Run `python3.13 -I -B -S script/security_check.py` before final review. The signing script repeats this read-only check and stops on new findings, unreviewed advisories, or incomplete queries. See the [Pillow packaging control](../SECURITY.md#maintainer-checks-before-signing). If GitHub has no Code Quality service for this repository, the report says so. No subscription or paid scan is started.

For an open code alert that already has a verified fix, review the underlying change, exercise its regression tests, and confirm the last scanned commit on GitHub. Pass `--reviewed-code NUMBER@COMMIT` to the signing script for that individual alert using its full scanned SHA. This applies only to that invocation. It cannot dismiss the alert on GitHub or waive a secret finding or a package advisory.

1. Update the manifest, installation instructions, and changelog. Staging generates the sidebar footer from the manifest version. Check it against the Excel registration with `localtable check`. Run the development checks from a clean copy and review the files being published. Exclude local identities, private installers, and personal samples
2. Stage the reviewed files. On the signing Mac run `./script/sign_source.sh`, review both staged checksum files, commit, and run `./script/verify_source.sh` in a clean checkout. Signing uses the existing Keychain identity and the private installation of [ReleaseSigner](../script/ReleaseSigner.swift). If either is unavailable, stop and arrange a documented key rotation. Never silently replace a key or edit a published version tag
3. For a version with the optional grid model, reproduce the [model export](../Tests/StructureModel/README.md) and compare the digest with the source pin. Check both a lean build and one with the model. Push main, confirm the macOS checks pass, and publish the version tag. Verify the downloaded source archive against the tag and the signature. Publish the verified model and its MIT notice alongside the signed checksums before testing downloads from the tap. Update the [tap formula](https://github.com/gioguidi/homebrew-tap/blob/main/Formula/localtable.rb) with the archive URL and SHA-256 checksum. Check dependency pins, helper files, and the public key against the previously trusted release key
4. Review and push the tap. Refresh the publishing Mac’s tap and run `brew upgrade gioguidi/tap/localtable`, `brew test gioguidi/tap/localtable`, and `brew audit --formula gioguidi/tap/localtable`. Confirm the version, tagged build, and public tap agree
5. As part of **every release**, run `localtable install` on the publishing Mac. Verify `localtable --version` and `localtable check` against the release, including the registered sidebar, existing identity, and optional reader. Leave open Excel sessions alone and let the user reopen Excel when convenient. Confirm the public release URL, checksums, and downloaded assets. No daily update job is needed

## Other targets

The Swift package also includes a standalone preview and `TableCheck`. Build the app with `./script/build_and_run.sh --build`. The [optional VBA integration](../Excel) launches a separate native window through AppleScript. It has its own build tools, can affect Excel’s undo history, and does not provide the multi-reader sidebar. The sidebar does not require either target.
