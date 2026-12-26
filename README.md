# LocalTable for Excel on Mac

**Copy a table from a screenshot and paste it into Excel as editable cells.** Open LocalTable from the Home tab to preview the table in a sidebar. It also reads images, PDF pages, and tables copied from a browser. Recognition runs on your Mac, even offline.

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

1. Select the top-left destination cell on an empty part of your sheet. Choose **Home → LocalTable**. The sidebar waits for you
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

**Start with the headings.** The right number under the wrong year can pass a digit check. If rows or columns shifted, recapture a smaller section with its headings.

**Check red figures first.** In the example, one reader saw `350` for Cash in 2025 and another saw `850`. Click **Review choices** to compare them. Orange cells also need a look.

**Check one column at a time.** Choose **Review column B (3)** to step through the three flagged figures in B. Each decision applies to a single cell.

**Check the scale.** If `6,325` means six thousand three hundred twenty-five, the proposed value should be `6325`. Change **Numbers** if the source uses decimal commas. A total can balance even when every amount is off by 1,000.

**Auto-insert is off by default.** Leave it off for financial statements, scans, and photos. The sidebar can flag conflicts, but readers can agree on the same error.

[PDF page selection](docs/USAGE.md#pdfs-and-multiple-tables) · [Formatting and corrections](docs/USAGE.md#numbers-formatting-and-corrections) · [Auto-insert and Undo](docs/USAGE.md#one-click-imports)

</td>
</tr>
</table>

*The Excel overview is a mockup. The sidebar shows simulated readings in a test workbook.*

## Accuracy and speed

On a [370-image public benchmark](docs/VALIDATION.md), 2.6.1 placed **2,947 of 4,747 numbers (62.1%)** in the right cell. It matched every amount and the grid on 133 tables. Only 45 matched completely, including headings and labels. The release check reused the test images.

**Start with a clear crop of one table.** Placement ranged from 82.0% for digital annual reports to 56.2% for paper scans and 17.2% for receipts. Check every figure on receipts.

The median scan took **1.9 seconds** on one warmed-up Mac. 95% finished within 3.5 seconds. Startup can take longer. [Compare sources, warnings, and the original blind runs](docs/VALIDATION.md#original-blind-comparison).

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
