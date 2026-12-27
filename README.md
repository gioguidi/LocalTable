# LocalTable for Excel on Mac

**Turn a screenshot into editable Excel cells on your Mac.** Copy a table, open **Home → LocalTable**, and click **From Clipboard**. Check the preview and choose **Insert table**. Your image stays on the Mac, and recognition works offline after setup.

You can also open a PDF or drop an image into the sidebar. If you can select the original table on a web page, copy the cells directly. LocalTable can then read their contents without OCR.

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

**Start with the layout.** Compare the first and last amounts with their row labels and years. A missing heading can put every correct number one row too high. If the alignment is off, capture one table at a time with complete borders and headings.

**Review red figures first.** In this example, the readers disagree on Cash for 2025 (`350` or `850`). Choose **Review choices** to compare the readings with the image. **Review column B (3)** takes you through three flagged cells individually.

**Check the scale.** A lone `5,500` can mean `5500` or `5.5`. Start with **Numbers → Automatic**. Choose **US** for comma thousands or **European** for decimal commas only if the convention fits every table in the pane. Even an exact total can be off by a factor of 1,000.

**Leave auto-insert off for financial statements, scans, and photos.** Both readers can agree on the same error. Orange cells need a look, and unmarked values can still be wrong.

[PDF page selection](docs/USAGE.md#pdfs-and-multiple-tables) · [Formatting and corrections](docs/USAGE.md#numbers-formatting-and-corrections) · [Auto-insert and Undo](docs/USAGE.md#one-click-imports)

</td>
</tr>
</table>

*The Excel overview is a mockup. The sidebar shows simulated readings in a test workbook.*

## Accuracy and speed

**Homebrew installs 2.6.1. This branch is the 2.10.0 candidate.** On two separate sets of public tables, 2.10 placed more numbers correctly than 2.6.1 and performed about the same as 2.9. Neither comparison reached the eight percentage points required for release.

| First pass | 2.6.1 | 2.9 | 2.10 |
| --- | ---: | ---: | ---: |
| 160 tables · correct number in the right cell | 59.3% | 65.1% | 65.0% |
| All numbers in place and dimensions correct | 63/160 | 77/160 | 76/160 |
| Correct numbers flagged for review | 33.6% | 32.3% | 32.1% |
| 80 additional tables · correct number in the right cell | 57.8% | 59.8% | 59.8% |
| All numbers in place and dimensions correct | 33/80 | 34/80 | 34/80 |
| Correct numbers flagged for review | 26.1% | 29.0% | 29.0% |

We revised 2.10 between comparisons, so compare versions within each group. Median recognition took 1.70 seconds on the first set and 1.60 seconds on the second for 2.10 on a warmed M1 Pro. These times exclude inserting the table into Excel.

**Check the first and last amounts under each year.** On the second set, 2.10 found 817 of 1,001 amounts somewhere in the table, but only 599 appeared in the right cell. Of the 95 incorrect numbers without a warning at expected positions, 92 were in tables with the wrong dimensions. If a column has shifted, try a tighter crop that includes the headings.

[Results and limitations](docs/ACCURACY-2.10.md) · [2.11 plan](docs/PLAN-2.11.md) · [First 160 tables](docs/ACCURACY-2.10.csv) · [Additional 80 tables](docs/ACCURACY-2.10-replication.csv) · [Stable release validation](docs/VALIDATION.md)

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
