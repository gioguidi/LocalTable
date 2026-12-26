# LocalTable for Excel on Mac

**Copy a table from a screenshot into Excel without uploading the image.** Open **Home → LocalTable**, click **From Clipboard**, and check the rows and numbers in the sidebar. Choose **Insert table** to write them at the selected cell. Recognition works offline after installation.

LocalTable also reads image files, PDF pages, and copied web tables. If you can select the original cells, copy them directly to avoid recognition errors.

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

**Check the first and last amounts against their labels and years.** A missing heading can shift an entire column. If the rows or columns moved, capture a smaller section with its headings, units, and complete borders.

**Check red figures first.** In the example, one reader saw `350` for Cash in 2025 and another saw `850`. Click **Review choices** to compare them. Orange cells also need a look.

**Check one column at a time.** Choose **Review column B (3)** to step through the three flagged figures in B. Each decision applies to a single cell.

**Check the scale.** A lone `5,500` can mean `5500` or `5.5`. Start with **Numbers → Automatic**. If the figure stays as text, choose **US** for comma thousands or **European** for decimal commas only when the convention fits every table in the pane. Even an exact total can be off by a factor of 1,000.

**Auto-insert is off by default.** Leave it off for financial statements, scans, and photos. The sidebar can flag conflicts, but readers can agree on the same error.

[PDF page selection](docs/USAGE.md#pdfs-and-multiple-tables) · [Formatting and corrections](docs/USAGE.md#numbers-formatting-and-corrections) · [Auto-insert and Undo](docs/USAGE.md#one-click-imports)

</td>
</tr>
</table>

*The Excel overview is a mockup. The sidebar shows simulated readings in a test workbook.*

## Accuracy and speed

**Homebrew installs 2.6.1.** It placed 69.1% of the numbers correctly on [650 public images](docs/ACCURACY.md) and 53.3% on [240 harder examples](docs/ACCURACY-2.8.md#primary-comparison-on-240-reserved-tables). The samples differ in difficulty. Check labels and years carefully on scanned statements, especially when dates span several rows.

**2.8 is a research build.** On [120 additional tables](docs/ACCURACY-2.8.md), it placed 1,109 of 2,002 numbers correctly (55.4%), compared with 1,104 (55.1%) for 2.6.1. The difference was too small to establish an improvement. The median scan took 2.11 seconds on a warmed Mac. Just 33 of the 120 tables had both the correct dimensions and every figure in place.

[What changed and where it failed](docs/ACCURACY-2.8.md) · [Published release validation](docs/VALIDATION.md)

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
