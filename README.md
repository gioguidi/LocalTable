# LocalTable for Excel on Mac

Turn a screenshot, a copied table, or a PDF into editable Excel cells. Open **Home → LocalTable**, select an empty cell, and click **From Clipboard**. The sidebar waits for your click. Recognition, number conversion, and checks run on your Mac.

**Apple silicon · macOS 26+ · Excel for Mac · MIT**
Windows, Intel Macs, and Excel for the web are currently unsupported.

[Install](#install-on-mac) · [Try a sample](#your-first-import) · [Review a scan](#when-to-review) · [Dependencies](docs/INSTALL.md#dependencies) · [Troubleshooting](docs/INSTALL.md#troubleshooting) · [How it works](docs/DEVELOPMENT.md)

![Excel workflow mockup with LocalTable on the Home ribbon and the sample table inserted from C3 through F7](docs/images/workflow.svg)

*Excel workflow mockup. The screenshots below show the actual sidebar running against a simulated Excel workbook with synthetic data. Click any screenshot for the full-size view.*

## Install on Mac

You need an **Apple silicon Mac**, **macOS 26 or later**, desktop **Excel for Mac** with ExcelApi 1.16 and local add-ins enabled, and Apple’s developer tools with Swift 6.2 or newer. Homebrew installs arm64 Python 3.13 for you. See the [installation guide](docs/INSTALL.md) for dependency checks and offline setup.

### Homebrew

Anyone with [Homebrew](https://brew.sh) and a compatible Mac can install from the public tap. No GitHub account or manual clone is needed. Save your work, quit Excel with **⌘Q**, and paste this line into Terminal.

```sh
brew install gioguidi/tap/localtable && localtable install
```

Homebrew builds the [published formula](https://github.com/gioguidi/homebrew-tap/blob/main/Formula/localtable.rb) on your Mac. The second command sets up the sidebar for your account. If prompted, approve the LocalTable certificate for `localhost` in your login keychain. First-time setup downloads verified dependencies and prepares recognition with a sample. Scans work offline.

When Terminal says **LocalTable is ready**, reopen Excel and click **Home → LocalTable**. If necessary, load it once from **Home → Add-ins**. Try the [sample](#your-first-import) or run `localtable check` to test the helper. See [Homebrew setup](docs/INSTALL.md#homebrew), [updates](docs/INSTALL.md#update), and [removal](docs/INSTALL.md#remove).

To check the package and your Mac before registering the sidebar, run `localtable install --check` after Homebrew finishes. This leaves Excel, your Keychain, and the installed helper unchanged.

**Already installed?** Save your work and quit Excel. Update both Homebrew and the sidebar with the following command, then reopen Excel.

```sh
brew upgrade gioguidi/tap/localtable && localtable install
```

<details>
<summary><strong>Install manually without Homebrew</strong></summary>

1. **Prepare the tools.** If `xcode-select -p` fails, run `xcode-select --install` and wait for installation to finish. Install arm64 CPython 3.13 and check the [release signing key](SECURITY.md#build-and-update) before trusting a download
2. **Build your copy.** Run the following in Terminal. The first build downloads and verifies Office.js, the image libraries, and English OCR data. Normal scans work offline

```sh
git clone --branch v1.9.0 --depth 1 https://github.com/gioguidi/LocalTable.git
cd LocalTable
./script/verify_source.sh
./Pane/stage.sh
```

3. **Install the sidebar.** Save your work, quit Excel with **⌘Q**, and run this command from the same folder

```sh
./Install\ Sidebar.command
```

4. **Approve the local connection.** If prompted, trust the LocalTable certificate for `localhost` in your login keychain. The installer registers a helper for your user account and checks a bundled example
5. **Open Excel.** Wait for `LocalTable is ready`, reopen a workbook, and choose **Home → LocalTable**. If the button is missing, choose **Home → Add-ins → LocalTable** once. It may appear under **Developer Add-ins**

The GitHub ZIP contains source. Build it before running the installer. [See the ZIP and offline installer instructions](docs/INSTALL.md).

</details>

Neither method requires Excel macros, a cloud account for OCR, Node.js, or a separate Python package installation.

## Your first import

Try the built-in example before using a real document.

1. Select **C3** in a blank worksheet and open **Home → LocalTable**
2. Click **Try a sample table**. The sample always stops at the preview
3. Compare the original with the editable grid. Click **Insert table**
4. Check **C3:F7**. Milan’s revenue in **D4** should be `1250` and its margin in **F4** should display `40%`

<table>
<tr><th>1 · Start with a blank cell</th><th>2 · Compare the preview</th><th>3 · Check the inserted range</th></tr>
<tr>
<td valign="top"><a href="docs/images/idle.png"><img width="285" src="docs/images/idle.png" alt="Idle pane showing From Clipboard, Open file, and Try a sample table with C3 selected"></a></td>
<td valign="top"><a href="docs/images/preview.png"><img width="285" src="docs/images/preview.png" alt="Original sample and editable five-row preview with revenue, costs, and numeric margins"></a></td>
<td valign="top"><a href="docs/images/undo.png"><img width="285" src="docs/images/undo.png" alt="Successful insert at Sheet1 C3 through F7 with the Undo button beside Insert table"></a></td>
</tr>
</table>

**Undo** restores the last LocalTable import in the open pane. Stay on the original sheet. If the inserted values or tracked formatting have changed, Undo stops to protect your edits. **Clear** removes the draft from the sidebar and leaves the worksheet alone.

## Import your own table

| Source | What to do |
| --- | --- |
| Screenshot | Press **⌃⇧⌘4** (Control + Shift + Command + 4), drag around the table, and click **From Clipboard** |
| Copied cells or a web table | Copy the selection, then click **From Clipboard** or press **⌘V** in the sidebar outside an editing field. Structured text can skip image recognition |
| Image file | Choose **Open file** or drag the image onto the pane. Include the header and the full width of every number |
| PDF | Open or drop an unlocked PDF that allows copying, up to 20 pages. Check the page number and column alignment. See [PDF limits](#pdfs-and-multiple-tables) |

### One-click imports

While LocalTable reads a table, a moving bar and elapsed time show that the scan is running. The bar does not estimate completion. The sidebar stops waiting for recognition after five seconds. Checking the destination, converting numbers, and writing to Excel can take additional time. You can cancel until Excel starts the write.

Choose a single empty cell and turn on **Auto-insert** before clicking **From Clipboard**. The option resets when you reopen the pane. It also turns on **Stack all tables**, which you can turn off. Opening the ribbon button never starts a scan.

LocalTable checks the destination again before writing. It stops if the selection changes or the target includes occupied, hidden, filtered-out, merged, or protected cells. An inherited number format that could hide a label or misrepresent an amount also pauses Auto-insert. Choose a visible, empty area with General formatting, or insert manually to reset conflicting formats to General. Undo includes those format changes. On a shared sheet, another edit can still land between Excel’s last check and the write.

The version printed below **Insert table** identifies the sidebar loaded in this Excel pane. After an update, reopen Excel to load the new version. Displaying it needs no network request.

### When to review

<table>
<tr><th>Compare two readings</th><th>Choose how much to automate</th></tr>
<tr>
<td width="50%" valign="top" align="center"><a href="docs/images/compare.png"><img src="docs/images/compare.png" width="320" alt="A close-up confirms zero where Vision saw a blank and Tesseract read 0"></a></td>
<td width="50%" valign="top" align="center"><a href="docs/images/preferences.png"><img src="docs/images/preferences.png" width="320" alt="Dark-mode sidebar with Auto-insert, Keep formatting, Stack all tables, and Import preferences"></a></td>
</tr>
<tr><td>Here the crop shows a zero. Choose either reading, type a correction, or move to the next difference.</td><td>The example has optional settings enabled. Open <b>Import preferences</b> to control yellow highlights and label memory.</td></tr>
</table>

| Status | With Auto-insert enabled | What to check |
| --- | --- | --- |
| 🟢 **Ready** | Can insert | No unresolved conflicts were detected. Verify critical figures |
| 🟡 **Check** | Can insert | Inspect yellow cells and any alignment warning. A PDF can need a layout check even without yellow cells |
| 🔴 **Review needed** | Waits for you | Inspect a conflicting figure, failed arithmetic check, incomplete scan, or skipped page. Insert manually when satisfied |

Orange cells in the draft need a second look. **Review choices** steps through those cells and shows the original crop when available. **View resolved** lets you inspect or change readings that LocalTable settled automatically. Yellow highlights in Excel mark unresolved readings and number warnings by default. A green result cannot rule out an error shared by multiple readers.

For example, one reader might see `6,341` and another `6.341`. In **Automatic** mode, LocalTable can resolve that difference when Apple Vision and the optional third reader agree on the comma, other amounts in the column support it, and conversion confirms the exact signed integer. A disagreement about the digits or sign still needs review.

If two readers give different plausible numbers (e.g., `14` and `(14)`), the pane suggests a value and waits for you. Unresolved separators, mixed percentage conventions, and unexpected numbers stored as text also pause Auto-insert. For stacked tables, check every flagged table. Choose **Insert anyway** only if you want to keep the flagged values. You can edit the draft without scanning again.

### Numbers, formatting, and corrections

- **Numbers → Automatic** interprets separators within each table and separates evidence by currency and unit. A lone `1,234` can remain text. Choose **US** for `1,234.56`, **Italian** for `1.234,56`, or **Keep as text** for identifiers. You can choose before or after scanning. The choice applies to all tables in the pane until you change it or close the sidebar
- **Quantities and hours** can use the thousands separator in a product comparison when several products show grouped unit counts and consistent dollar prices. Per-unit measurements and rates stay separate. For an ambiguous entry, check the source before choosing a convention
- **Keep formatting** approximates headers, fills, rules, indentation, and number formats. With this option off, numbers in General cells still retain printed grouping, decimal places, and parentheses for negatives. Compatible number templates keep their own formatting. Recognized currencies and percentages keep their units in either mode. **Fit widths** resizes entire worksheet columns and may affect data outside the inserted range
- **Remember corrected labels** reuses an edited label after a manual insert when the original label, heading, and column match. It excludes numbers and recognized currency and scale labels. Click **Forget corrections**, turn the option off, or close the pane to forget the edits
- **Redactions** detected as solid bars are left blank. Never rely on OCR to sanitize a document. Inspect the source before sharing the resulting sheet

### PDFs and multiple tables

Select one detected table from the picker or use **Stack all tables** to separate blocks by a blank row. PDF text extraction estimates columns from text positions. The preview follows the selected table’s page when available. Check the original PDF if that page could not fit in the preview or the layout looks unusual.

Clipped text, ruling lines, or columns that run together can prevent direct PDF import. If no page yields a text table, LocalTable tries image recognition on page one only. Skipped pages block automatic insertion. For a scanned PDF, capture each remaining table separately. A table split across pages may need manual alignment.

For copied web tables, LocalTable checks the selected fragment and leaves hidden cell positions blank. If it cannot establish which cells are visible, it tries the clipboard image or asks for a screenshot.

## Accuracy and speed

Apple Vision locates rows and columns. Tesseract reads the cells independently. If the readers disagree about a thousands separator, LocalTable can enlarge just that cell and read it again. The new reading must preserve the digits and sign, and match other amounts in the column. Compare these suggestions with the image before inserting. An [optional PP-OCRv5 reader](docs/INSTALL.md#optional-third-reader) can check up to 24 uncertain crops. It cannot introduce a new amount.

**Rounded figures are allowed.** Three items printed as `33` can legitimately total `100`. LocalTable allows half a unit in the last displayed place for each term and for the total. It never fills in a missing value by subtracting the other rows. Editing a value or changing the number format reruns the checks on the values Excel would receive, without repeating OCR.

**A separator can change the amount by 1,000×.** If a column mixes `12,345` and `12.345`, compare the flagged cells with the image before selecting a convention. An explicit number setting can change the scale of every table in the import. If you see **Image fallback**, Tesseract supplied the initial table without Apple Vision. Check the draft carefully or retry when Vision is ready. Auto-insert waits on fallback scans and on tables with potentially missing or shifted columns.

The [public financial statement benchmark](Tests/PublicFilings/README.md) tests 10 Form 10-K excerpts at two resolutions and six scans of printed annual reports. Two additional sets include five excerpts from those reports and four from [Amazon and Microsoft](Tests/PublicFilings/README.md#optional-check-on-two-additional-issuers). The benchmark measures amounts in the correct row and year, counts wrong numbers separately from text and blanks, and simulates Auto-insert without opening Excel. The [review queue comparison](Tests/PublicFilings/README.md#review-queue-comparison) tracks how often correct numbers still need a second look.

The [live Excel smoke test](Tests/ExcelSmoke/README.md) checks storage, number formats, and Undo in a disposable workbook using Apple Events. The full ribbon and Office.js connection have a [separate walkthrough](docs/DEVELOPMENT.md#test-in-excel).

In a [1.5.0 baseline](docs/DEVELOPMENT.md#benchmark) on an M1 Pro, the median time through number conversion was **2.03 seconds** for 15 synthetic tables and **2.33 seconds** for eight smaller versions. The small images included a missed dash and a misread label. Hardware, image quality, and first-time model preparation affect results. These timings exclude writing to Excel.

## What stays local

The sidebar talks to a per-user helper on `127.0.0.1:43827`. The helper serves a local Office.js copy, checks the requesting origin and a random installation token, and processes scans in memory. LocalTable does not poll the clipboard, send tables to a remote OCR service, save a scan history, or check for updates in the background.

**Excel and macOS have their own sync settings.** For sensitive work, use a local workbook outside synced folders. Open a local image file if you want to avoid Universal Clipboard or clipboard managers. Keep generated manifests, keys, and installers private. See [installation details](docs/INSTALL.md#what-gets-installed) and the [security policy](SECURITY.md).

## Project

- [Build, test, and understand the code](docs/DEVELOPMENT.md) · [Contribute](CONTRIBUTING.md) · [Release notes](CHANGELOG.md)
- [MIT license](LICENSE) for original LocalTable code · [Third-party components and terms](THIRD_PARTY_NOTICES.md)

LocalTable is an independent project. Microsoft does not maintain or support it.
