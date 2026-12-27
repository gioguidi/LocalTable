# Release history

## 2.12.0

This release brings the layout and number checks developed since 2.6.1 to Homebrew. Recognition stays on your Mac. The installation steps and model files are unchanged.

- Detect rows and column boundaries without requiring dates, then compare the proposed layout with the existing table before checking individual crops
- Restore some detached headings, split dates, and wrapped labels on statements. Offer additional grouped numbers and decimal formats for confirmation
- Require manual insertion whenever the reader rebuilds a table, even when the readers agree. Auto-insert stays off by default
- Use literal checks for unit and quantity headings to keep parsing predictable on long or malformed input
- Compare [120 public tables](docs/ACCURACY-2.12.md) twice against 2.6.1 and 2.11. Correct placement improved by 8.82 and 9.19 percentage points over 2.6.1. Paper scans remain difficult, and unmarked errors fell short of the improvement target

The entries below for 2.9 through 2.11 describe development builds. They were never separate Homebrew releases.

## 2.11.0 candidate

The local models and installation requirements are unchanged.

- Compare printed amount lines and label indentation to check for wrapped labels, split captions, and section headings on annual statements
- Keep the original table when a proposed repair leaves a possible continuation unresolved. Preserve signs, amounts, and their source crops
- Require a manual insert for reconstructed tables, including those that pass the existing layout checks
- Evaluate [240 public tables](docs/ACCURACY-2.11.md) with three readers and a reverse-order repeat. Both 2.10 and 2.11 placed 1,812 of 4,095 amounts correctly on both passes

## 2.10.0 candidate

This candidate uses the existing local readers and requires no new setup.

- Reconnect detached headings and combine split dates when the original rows and column positions agree. Keep a section title separate from the first indented item when the printed lines support that split
- Stop a heading repair at a change in currency, units, or scale. Check proposed dollar amounts against printed subtotals even when an extra currency sign interfered with the original reading
- Offer Excel numbers for selected grouped amounts, annual counts, and price and quantity tables. Keep repaired layouts and proposed conversions subject to review
- Clear some false warnings caused by table borders when multiple readings confirm the figure
- Compare [160 new public tables and a further 80 after revision](docs/ACCURACY-2.10.md). Correct placement improved by 5.70 and 2.00 percentage points respectively over 2.6.1. Neither comparison established a gain over 2.9

## 2.9.0 candidate

This development build keeps recognition on the Mac and uses the existing models.

- Recover missing headings, split joined year columns, and match detached currency symbols to amounts on scanned statements
- Check borders in photographed tables before removing an empty first row. Keep repaired layouts subject to review
- Offer more grouped numbers and spaced decimals for confirmation. Resolve some warnings from verified vertical rules while retaining disagreements about digits and signs
- Compare [200 new public examples](docs/ACCURACY-2.9.md) with 2.6.1 and revised 2.8. Correct placements rose from 1,892 in 2.6.1 to 2,009 out of 3,015. Unmarked errors at expected numeric positions fell from 271 to 233, but the percentage of correct numbers flagged rose from 32.2% to 33.0%

## 2.6.1

This maintenance release makes it easier to check a column and keeps warnings for disputed digits. The [public comparison](docs/VALIDATION.md) found no broad gain in recognition accuracy.

- Review several disputed figures in one column from the Excel sidebar. Each figure still needs its own decision
- Recover more printed rows around wrapped headings, section breaks, and side-by-side periods. Rebuilt grids still require confirmation
- Show how Excel will interpret ambiguous number separators, including gaps after a decimal mark. Keep the original OCR text editable
- Recheck dollar signs and figures near gridlines. Retain a warning if an extra reading shows a numeric conflict
- Let a slow Vision read use more of the existing eight-second budget when capture finishes quickly
- Detect a solid black redaction that touches a neighboring printed character
- Add [500 public examples](Tests/PublicFilings/README.md#version-27) and measure [unmarked number precision and complete tables](docs/VALIDATION.md)

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.6.1**.

## 2.6.0

- Show conflicting and unconfirmed figures first in **Review choices** with a red exclamation mark. Mark numbers when the second reading is unavailable and ask for confirmation before writing
- Repair some split annual statements and collapsed date or section headings. Compare the rebuilt rows with the source before inserting
- Propose thousands separators for some trial balances, annual totals, and payment schedules. Check the scale even when the totals agree
- Use spare recognition time to recheck a small number of figures near blurred table borders
- Avoid repeated scans of spaces before interest rates in payment schedule headings
- Remove the [Pillow ImageMath modules](SECURITY.md#maintainer-checks-before-signing) from the packaged reader and check their absence before distribution
- Add [410 public examples](Tests/PublicFilings/README.md#version-26) and measure [accuracy and unnecessary warnings](docs/VALIDATION-2.6.md) separately on new and previously seen tables

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.6.0**.

## 2.5.0

- Recover some financial statements where a missing year header, section title, or wrapped label shifted the amounts into the wrong rows. These layouts still require review
- Recheck a small number of disputed cells when a table border interferes with the reading. Remove an orange mark only with matching evidence. Keep the table on manual review
- Preview likely thousands separators in consistent series. Show a concrete conversion and ask for confirmation before inserting. Check printed row totals with a rounding allowance
- Pause auto-insert when a fraction may have lost a space or a table border appears in a cell
- Add [400 public examples](Tests/PublicFilings/README.md#version-25) and [compare both versions](docs/VALIDATION-2.5.md) on new and previously seen tables separately

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.5.0**.

## 2.4.0

- Use printed years and the positions of amounts to recover some annual statements with extra columns, wrapped labels, or dates printed across two rows. Check repaired tables before inserting
- Retry some missing numbers between gridlines when two local crops agree and Apple Vision confirms the reading. Keep previously blank cells marked for review and require manual insertion
- Clear some unnecessary orange marks when a reader picks up a table border and the exact signed amount is confirmed. Show a dotted cue above columns with joined values or conflicting years
- Explain when Apple Vision is still preparing, including on PDF pages. Skip unnecessary image enlargement during preparation
- Add 300 public examples and [compare the two versions](docs/VALIDATION-2.4.md) on new tables and the previous 165 examples separately

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.4.0**.

## 2.3.0

- Keep a section heading that extends past the label column when the text ends in a colon and the indentation supports it. Recognize some accounting columns where a detached currency sign and the amount sit on opposite sides of a centered year
- Separate combined annual columns when the original labels, printed years, row boundaries, and amounts agree. Repaired tables still require review
- Reduce unnecessary orange marks when a verified number differs only by a detached table border. If a crop introduces a bar that would turn an amount into text, keep the supported original reading highlighted for review
- Add 310 public tables and [measure recognition and review burden](docs/VALIDATION-2.3.md). Report results on 50 previously unseen filings separately. Compare signed amounts found anywhere in the table body with those placed in the right cells

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.3.0**.

## 2.2.0

- Use Microsoft Table Transformer Fin locally to help separate annual columns and align rows. Recover detail and total columns on some older printed statements. Both kinds of layout repair require review
- Use consistent annual columns to interpret grouped numbers. Warn about merged figures, incomplete headings, and conflicting scales. Ignore harmless spacing differences in verified percentages
- Include the layout model and PP-OCRv5 with Homebrew. Keep an existing opt-out. Disable ONNX Runtime telemetry before loading the library and verify model bytes before inference
- Add 403 public examples and compare the two versions on the same images. [Read the measured results and limitations](docs/VALIDATION-2.2.md)

[Update Homebrew and the sidebar](docs/INSTALL.md#update), then reopen Excel and check for **LocalTable v2.2.0**.

## 2.1.0

- Reconstruct damaged annual headings and wrapped rows from the original image. Keep rebuilt grids in review
- Recheck clipped digits, currency marks, and printed dashes. Distinguish supported grouping differences from conflicting amounts, scales, and signs
- Stop unconfirmed spelling changes and disputed peer values from clearing automatic review
- Handle image attachments exposed only through paste items. Prefer the PDF when a paste also contains text. Use Enter or Shift+Enter in the grid to skip redacted cells
- Verify local identity permissions and reject private files and unexpected assets while packaging
- Separate parsing, format inference, arithmetic, crop preparation, and verification. Share warning categories, installer inventory, and currency tests
- Add 188 public financial tables, including 38 paper scans, and a saved-output regression check. See [the measured results and limits](docs/VALIDATION-2.1.md)

[Update the package and the Excel sidebar](docs/INSTALL.md#update). Reopen Excel and check for **LocalTable v2.1.0**.

## 2.0.2

- Check copied HTML before parsing the accompanying tab-separated text. If the visible table cannot be verified, skip that text entirely and use an available image or request a screenshot
- Add a regression test that confirms unsupported column displays, hidden tables, and invalid HTML cannot trigger parsing of the parallel text
- Includes the worker command changes in 2.0.1. Recognition and review rules are unchanged

[Update the package and the Excel sidebar](docs/INSTALL.md#update). Reopen Excel and check for **LocalTable v2.0.2**.

## 2.0.1

- Keep all request data out of the OCR worker’s command line. Pass the selected page with the PDF on standard input and reject unsupported operations before starting the worker
- Add regression tests for page selection and worker dispatch. The recognition and review rules from 2.0.0 are unchanged

This intermediate tag is included in 2.0.2.

## 2.0.0

- Choose up to 20 pages from a PDF, read text and scanned pages locally, and optionally join tables with matching headers. Inspect the source page and any skipped pages before inserting
- Compare uncertain figures and labels separately. Recheck small or disputed cells at different scales and contrast levels, with an eight-second limit per image or selected page
- Retain more headings and blank positions, recognize additional currencies and regional number formats, and check more multilingual subtotal labels. Ambiguous signs and conflicting values still need review
- Diagnose installation problems with `localtable doctor`. If suggested, use `localtable repair` to restore missing registration files or start a stopped helper
- Test complete tables as well as individual amounts. The [validation report](docs/VALIDATION-2.4.md) covers new issuers, original paper scans, and separate generated tests. Keep Auto-insert off for complex reports

[Update the package and the Excel sidebar](docs/INSTALL.md#update). Look for **LocalTable v2.0.0** below **Insert table** after reopening Excel.

## 1.9.0

- Improve recognition of small printed amounts, joined minus signs, and accidental blank rows. Keep disputed signs in review, including when the optional third reader confirms a negative amount
- Check financial statement subtotals across years and allow for rounding. Handle consistent three-place yield percentages, leases, and gross margin figures. Keep scale warnings where the numbers can balance under more than one interpretation
- Reduce unnecessary review prompts when independent readings, the Excel value, and financial context agree. Preserve warnings for mixed decimal conventions
- Speed up preparation of small images by loading just the image tools needed for enlargement
- Check the Mac, package, and existing registration before making changes. Run `localtable install --check` for a read-only preview
- Add a live Excel insert and Undo smoke test and 120 generated financial examples alongside 41 public report images
- Check GitHub alerts and pinned dependency advisories before signing a release. The installed sidebar remains offline

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.9.0** below **Insert table**.

## 1.8.1

- Prevent hidden values from entering Excel through a copied HTML table or its plain-text copy. When LocalTable cannot verify visibility, it uses the available image or asks for a screenshot
- Serve only the sidebar resources included in the installation
- Use fixed matching rules for comprehensive income labels while preserving number conversion

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.8.1** below **Insert table**.

## 1.8.0

- Show unresolved readings in **Review choices** and keep settled alternatives under **View resolved**
- Clear warnings for simple label differences and independently confirmed thousands separators after checking the exact Excel value and other amounts in the same column
- Read large unsigned counts near their original print size to avoid unnecessary disagreements caused by enlargement
- Keep outdented headings intact, give clipped last digits and parentheses more room, and recheck blank decimal amounts on gray paper
- Resolve confirmed thousands separators even when unrelated cells lack a second reading. Incomplete tables still require manual insertion
- Recognize grouped comprehensive income amounts when signed adjustments reconcile exactly across independent columns and a decimal interpretation fails. Leave ambiguous values as text
- Preserve redactions at both the original and expanded crop widths

See the [public filing results](Tests/PublicFilings/README.md#review-queue-comparison) for accuracy, review counts, and fallback behavior. No additional dependency is required.

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.8.0** below **Insert table**.

## 1.7.1

- Read large grouped integers at two different scales during fallback recognition. Keep the review requirement when a table uses the fallback reader
- Import grouped unit counts and total machine or labor hours as numbers when a product comparison provides enough evidence for US grouping. Exclude dollar prices from checks of those physical totals
- Preserve grouping, decimal places, and accounting parentheses on General cells even when Keep formatting is off. Respect compatible numeric templates and include format changes in Undo

This update applies to new imports. For an earlier import, check any grouped counts or hours that Excel stored as text against the original table.

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.7.1** below **Insert table**.

## 1.7.0

- Show a moving progress bar, elapsed time, and the current step in the Excel sidebar. Cancel remains available until Excel starts writing
- Share a five-second recognition limit across the local readers. Ignore late replies and keep an available draft for review if a secondary check times out
- Preserve thin leading digits in reconstructed columns. Let the optional reader and a larger crop check a disputed digit on a fallback scan. Keep both readings available for review
- Separate currencies and physical units in shared value columns. Pause Auto-insert on split accounting signs, unsupported scientific or credit notation, and destination formats that could misrepresent amounts
- Add eight public benchmark images from Amazon and Microsoft reports. See the [accuracy and timing comparison](Tests/PublicFilings/README.md#170-development-results)

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.7.0** below **Insert table**.

## 1.6.1

- Prevent an unrelated measurement column from scaling dollar amounts by 1,000. Recognize currencies and account numbers below a title, and keep year-like payments in currency checks
- Pause when zero-padded amounts would become text, and prevent mixed-currency totals from receiving a false arithmetic match
- Enlarge disputed amounts and reread them locally within a short time budget. Preserve the earlier reading for comparison and require review. Stop counting a fallback crop as its own confirmation
- Block insertion into hidden or filtered-out cells. Pause Auto-insert when an inherited number format would hide or substitute a label. Manual insertion can reset conflicting formats, with guarded Undo
- Verify the optional reader’s libraries and model at startup and during `localtable check`. Show a warning if verification fails and keep the standard readers available
- Show the registered version below **Insert table**. Add [seven public test images](Tests/PublicFilings/README.md#optional-holdout) from five additional report excerpts, including three paper scans

To update, save your work, quit Excel, and run `brew update` followed by `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel and look for **LocalTable v1.6.1** in the sidebar.

## 1.6.0

- Recover lost rows and split amounts in printed statements using recurring column edges. Improve contrast on textured paper and check the original image for redactions
- Keep complete accounting parentheses and currency marks when a crop clips the end of a number. Flag the disagreement for review
- Use currency, unit, and statement context to interpret grouped figures. Keep possible 1,000× errors as text in Automatic mode. Check total assets and liabilities against the current subtotal plus the remaining line items, with rounding allowances
- Show **Numbers** before scanning. Preserve recognized currencies even when **Keep formatting** is off. Prevent remembered labels from changing currencies or scales
- Require independent confirmation when one reader sees a blank and the other sees a number, including zero. Pause Auto-insert on repaired layouts, mixed currencies, and unresolved numeric conflicts
- Add a [reproducible benchmark](Tests/PublicFilings/README.md) with public Form 10-K tables and scans of printed annual reports. The benchmark and its optional report downloads are separate from the Excel add-in

To upgrade, save your work, quit Excel, and run `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel after setup. Existing 1.5.0 users can keep the same optional reader. See the [update guide](docs/INSTALL.md#update).

## 1.5.0

- Start the clipboard snapshot immediately. Use the content delivered by ⌘V and never reread the clipboard for a retry
- Validate Excel values separately for each table, currency, and unit. Flag mixed percentages, ambiguous scales, and numbers left as text. Preserve rounding allowances and redacted blanks
- Check every stacked table before insertion. Show the affected tables and ask before keeping unresolved warnings
- Reject inconsistent copied amounts and footnotes that could change a number. Improve hidden-row alignment, PDF totals, and page-specific previews
- Pause automatic writes for misleading inherited formats and guard insertion and Undo against overlapping edits
- Keep the last working sidebar until startup checks pass. Recover from damaged certificates, renew expiring ones during setup, and preserve optional reader preferences
- Move to arm64 CPython 3.13 and refreshed OCR libraries. Sign release source checksums, verify installed files against the package, and test clean installation, upgrade, and rollback on macOS

Save your work, quit Excel, and run `brew upgrade gioguidi/tap/localtable && localtable install`. Homebrew installs Python 3.13. An existing optional third reader needs two updated libraries during migration, including when disabled. See the [installation guide](docs/INSTALL.md) for offline upgrades. Reopen Excel after setup.

## 1.4.1

- Pause Auto-insert for conflicting figures or ambiguous separators, even when a retry favors one reading
- Recheck the actual Excel values after edits and number format changes, including every table in a stacked import. Keep rounding allowances and skip year headings
- Preserve arithmetic warnings when reusing corrected labels, and avoid treating mixed decimal conventions as evidence for rescaling a percentage
- Respect clipboard fragment boundaries and hidden cells. Use image fallback for PDF text whose visibility or column placement cannot be verified
- Protect formulas changed between insertion and readback from Undo
- Recover interrupted registration on retry, verify the installed release, login helper, and certificate, and report progress during Vision preparation

For Homebrew upgrades, save your work, quit Excel, and run `brew upgrade gioguidi/tap/localtable && localtable install`. Reopen Excel after setup. See the [update guide](docs/INSTALL.md#update).

## 1.4.0

First public source release for Excel on Apple silicon Macs.

- Added direct imports for copied tables, tab-separated cells, and supported PDF text
- Added optional local PP-OCRv5 checks for disputed readings and expanded rounding-aware financial checks
- Added Ready, Check, and Review needed states, optional yellow worksheet highlights, and stricter automatic insertion checks
- Added approximate source formatting, optional column sizing, per-session label corrections, and one guarded Undo
- Included synthetic benchmarks, a screenshot walkthrough, and a [source installation guide](docs/INSTALL.md)

### Known limitations

Windows and Intel Macs are unsupported. Complex PDFs may require a screenshot. Recognition errors can remain even when readers agree. The public release contains source and build scripts. The private installer and optional model are built or fetched separately.
