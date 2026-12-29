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

We tested the release and the [2.16 research build](docs/ACCURACY-2.16.md) on the same 120 public images. Both placed **694 of 2,311 figures** in the expected Excel cells. Median recognition took about 2.2 seconds after startup. Both matched all numbers, dimensions, and labels on 13 tables.

| Source | Images | Correct numbers in the expected cells |
| --- | ---: | ---: |
| Digital annual reports | 20 | 176/290 (60.7%) |
| Course tables | 20 | 201/303 (66.3%) |
| Photos and receipts | 20 | 100/160 (62.5%) |
| Historical paper scans | 60 | 217/1,558 (13.9%) |

**A correct digit can still land in the wrong row.** In one Census scan, all 40 amounts appeared four rows too low because the column headings wrapped. Check the first amount under each heading before inserting. On this sample, both readers also left 386 wrong or extra numbers without an individual warning.

These results describe a deliberately difficult mix of images. Copied cells and PDFs with selectable text follow different paths. [See the comparison and its limits](docs/ACCURACY-2.16.md) or [reproduce the results](Tests/PublicFilings/README.md#collection-39).

**Research update.** The [latest study](docs/ACCURACY-ROW-LAYOUT.md) tested two-period statements and ruled tables on 39 more public images. The release placed 275 of 780 numbers correctly. The experimental reader placed 277 and flagged two more correct numbers. Both completed 11 numeric tables. Gains from the [earlier Census scans](docs/ACCURACY-BODY-GRID.md) did not carry over to the new ruled tables.

**Keep dates and units in the picture.** Check that each year has a separate column. Trimming a title helped some statements and hurt others. If two years appear in one cell, review the whole column before inserting.

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
