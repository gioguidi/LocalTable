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

**[LocalTable 2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0)** is the supported Homebrew release. On the first test below it placed 190 more numbers correctly than 2.6.1. Paper scans remain difficult, especially when titles span several columns.

The release test used 120 public images, including 60 paper scans. Of 2,155 printed amounts, 966 reached the right cell as a number with the correct sign and scale. The test simulated Excel insertion with **Numbers → Automatic**.

| First pass | 2.6.1 | 2.11 | 2.12 |
| --- | ---: | ---: | ---: |
| Correct placement | 36.0% | 40.2% | 44.8% |
| Digital annual reports | 73.9% | 75.2% | 82.8% |
| Paper scans | 13.4% | 19.8% | 26.0% |
| Correct dimensions and all target figures | 30/120 | 35/120 | 39/120 |
| Correct numbers flagged for review | 39.2% | 38.7% | 39.0% |
| Unmarked errors per 1,000 targets, including extras | 148 | 129 | 127 |
| Median warm read on the test Mac | 2.33 s | 2.57 s | 2.46 s |

Reversing the order of the readers on the same images gave 45.2% correct placement for 2.12 and 41.3% for 2.11. Timings exclude Excel insertion. These figures describe this collection of images. Copying a selectable table directly skips OCR.

**Check the first and last amounts after each heading.** Every rebuilt grid requires you to choose **Insert table**, even with Auto-insert enabled.

[Results and limitations](docs/ACCURACY-2.12.md) · [Test sources](Tests/PublicFilings/README.md#collection-35) · [First pass](docs/ACCURACY-2.12.csv) · [Repeat](docs/ACCURACY-2.12-repeat.csv) · [Earlier 2.6.1 results](docs/VALIDATION.md)

**Development preview.** The [2.13 experiment](docs/ACCURACY-2.13.md) did not improve placement on a second set of 120 public images. Both versions placed 911 of 1,857 amounts correctly. The [row and number format previews](docs/ACCURACY-2.13.md#review-in-the-sidebar) remain on the development branch.

## What stays local

The add-in processes your input in memory. A helper on `127.0.0.1:43827` serves the sidebar and Office.js locally. LocalTable reads the clipboard only when you request it. It keeps no scan history, uploads no documents, and makes no background update checks. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
