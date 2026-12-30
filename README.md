# LocalTable for Excel on Mac

**Turn a screenshot into editable Excel cells without uploading the image.** Open **Home → LocalTable** in Excel, then select **From Clipboard** in the sidebar. Recognition runs on your Mac and works offline after setup.

For selectable tables, copy the original cells to skip image recognition. For a PDF, choose **Open file** and select the pages you need.

[Install](#install-on-mac) · [Try it](#your-first-import) · [Review a scan](#review-a-scan) · [Accuracy](#accuracy-and-speed) · [Troubleshooting](docs/INSTALL.md#troubleshooting)

![Excel mockup showing Home → LocalTable, the sidebar preview, and a table inserted at C3](docs/images/workflow.svg)

## Install on Mac

You need an **Apple silicon Mac**, **macOS 26 or later**, desktop **Excel for Mac** with local add-ins and ExcelApi 1.16 enabled, and [Apple developer tools with Swift 6.2 or later](docs/INSTALL.md#dependencies). Windows, Intel Macs, and Excel for the web are unsupported.

Save your work, quit Excel with **⌘Q**, and run this in Terminal with [Homebrew](https://brew.sh) installed.

```sh
brew install gioguidi/tap/localtable && localtable install
```

Homebrew downloads Python 3.13, the recognition models, and the other dependencies. If prompted, approve the LocalTable certificate for `localhost`. Reopen Excel and choose **Home → LocalTable**. If the button is missing, choose **Home → Add-ins → Developer Add-ins → LocalTable** once.

<details>
<summary>Update, check, or remove LocalTable</summary>

Quit Excel before updating. Homebrew updates the package, and the second command updates the registered sidebar.

```sh
brew update
brew upgrade gioguidi/tap/localtable && localtable install
```

Check the version below **Insert table** after reopening Excel. Run `localtable doctor` to diagnose setup or `localtable check` to test a sample scan.

[Manual installation](docs/INSTALL.md#build-and-install) · [Model settings](docs/INSTALL.md#optional-third-reader) · [Repair](docs/INSTALL.md#diagnose-and-repair) · [Uninstall](docs/INSTALL.md#remove)

</details>

## Your first import

1. Select the first empty cell where you want the table. Choose **Home → LocalTable**. Opening the sidebar leaves your clipboard untouched
2. Press **Control + Shift + Command + 4** and drag around a table to copy it. Include the headings, units, and rightmost digits
3. Click **From Clipboard**. Compare the preview with the original and click any cell to edit it
4. Choose **Insert table**. To reverse the import, use **Undo** in the sidebar before changing the imported cells

**Try it without a screenshot.** Select **C3** on a blank sheet, choose **Try a sample table**, and click **Insert table**. You should see `1250` in D4 and `40%` in F4.

| Copied table | Image file | PDF |
| --- | --- | --- |
| Copy cells or a web table, then choose **From Clipboard**. LocalTable uses the cell data directly when available | Drop an image onto the sidebar or choose **Open file** | Choose **Open file**, enter up to 20 pages (e.g., `2, 4-6`), and click **Read pages** |

## Review a scan

<table>
<tr>
<td width="35%" align="center" valign="top"><a href="docs/images/compare.png"><img src="docs/images/compare.png" width="270" alt="The sidebar compares 350 and 850 for Cash in 2025 and offers Review column B for three flagged figures"></a></td>
<td valign="top">

**Start with the layout.** Check one amount near the top, middle, and bottom against its row label and year. Repeat after any section break. If a column contains only currency symbols or the labels shift, retake the screenshot with one complete table and its headings.

**Review red figures first.** In this example, the readers disagree on Cash for 2025 (`350` or `850`). Choose **Review choices** to compare the readings with the image. **Review column B (3)** takes you through three flagged cells individually.

**Check the scale.** A lone `5,500` can mean `5500` or `5.5`. Start with **Numbers → Automatic**. Choose **US** for comma thousands or **European** for decimal commas only if the convention fits every table in the pane. Even an exact total can be off by a factor of 1,000.

**Leave auto-insert off for financial statements, scans, and photos.** Both readers can agree on the same error. Orange cells need a look, and unmarked values can still be wrong.

[PDF page selection](docs/USAGE.md#pdfs-and-multiple-tables) · [Formatting and corrections](docs/USAGE.md#numbers-formatting-and-corrections) · [Auto-insert and Undo](docs/USAGE.md#one-click-imports)

</td>
</tr>
</table>

*The Excel overview is a mockup. The sidebar shows simulated readings in a test workbook.*

## Accuracy and speed

**[LocalTable 2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) is the supported Homebrew release.** It works best with clearly separated rows and columns. Keep the original open when reading older scans.

In a [300-image comparison](docs/ACCURACY-ANCHORS.md), the release placed **2,716 of 5,674 numbers (47.9%)** in the correct Excel cells. A correct number must also have the right sign and percentage scale. Recognition took a median of 2.0 seconds after preparation.

| Source | Tables | Correctly placed numbers in 2.12.0 |
| --- | ---: | ---: |
| Digital US annual reports | 60 | 835/1,033 (80.8%) |
| Course materials | 70 | 402/1,268 (31.7%) |
| Historical paper scans | 100 | 676/2,121 (31.9%) |
| Camera photos, including five receipts | 40 | 347/550 (63.1%) |
| International digital reports | 30 | 456/702 (65.0%) |

**Check the first amount under each heading.** A missing caption can shift every amount by one row. The release got every number in place with no extra numbers in 97 of 300 tables. We deliberately included difficult layouts. These results cover images only. Copied cells and selectable PDF text use separate import paths.

**Why check the headings?** A missing title can move every amount up one row even when both readers agree on the digits. On [48 additional public tables](docs/ACCURACY-ALIGNMENT.md), 203 amounts appeared exactly one row away in the correct column. The release placed 433 of 1,166 amounts correctly. Both research readers placed 501. The latest automated caption check added no placements, so we removed it. Each test set has a different mix of sources.

<details>
<summary>Preview the experimental heading repair</summary>

On the research branch, choose **Fix headings** before editing the cells. Compare the first and last amounts with the picture. If the title is missing, type it and preview which rows will move. Choose **Reset shift** to cancel. This control is unavailable in Homebrew 2.12.0.

<a href="docs/images/heading-preview.png"><img src="docs/images/heading-preview.png" width="330" alt="Synthetic example showing Revenue by region restored above the years, moving North to row 3 and Total to row 5"></a>

[How to fix headings](docs/USAGE.md#fix-a-missing-heading) · [Fix one shifted row or column](docs/USAGE.md#fix-a-shifted-row-or-column) · [Earlier 96-image comparison](docs/ACCURACY-GEOMETRY.md)

</details>

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
