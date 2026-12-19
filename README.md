# LocalTable for Excel on Mac

Turn a screenshot, a copied table, or a PDF into editable Excel cells. **Home → LocalTable** opens a sidebar and waits for your click. Recognition and number checks run on your Mac, including when you’re offline.

[Install](#install-on-mac) · [First import](#your-first-import) · [PDFs](#pdfs-and-multiple-tables) · [Accuracy](#accuracy-and-speed) · [Troubleshooting](docs/INSTALL.md#troubleshooting)

![Excel mockup showing the LocalTable button on Home, the sidebar, and the imported sample at C3:F7](docs/images/workflow.svg)

## Install on Mac

You need an **Apple silicon Mac with macOS 26 or later**, desktop **Excel for Mac** with local add-ins and ExcelApi 1.16 enabled, and Apple’s developer tools with Swift 6.2+. Windows, Intel Macs, and Excel for the web are unsupported.

Save your work, quit Excel with **⌘Q**, and run this in Terminal with [Homebrew](https://brew.sh) installed.

```sh
brew install gioguidi/tap/localtable && localtable install
```

Setup installs Python 3.13 and the local recognition models. New Homebrew installations include both the financial layout model and the extra number reader. No separate model setup or account is needed. If prompted, approve the LocalTable certificate for `localhost`. Reopen Excel. If the button is missing, choose **Home → Add-ins → Developer Add-ins → LocalTable** once.

<details>
<summary>Update, check, or repair an installation</summary>

Quit Excel before an update. Run both steps to update the package and the registered sidebar.

```sh
brew update
brew upgrade gioguidi/tap/localtable && localtable install
```

Reopen Excel and check the version below **Insert table**. Run `localtable doctor` to diagnose setup or `localtable check` for a sample scan. If the diagnosis recommends `localtable repair`, quit Excel and run it.

</details>

[Dependencies](docs/INSTALL.md#dependencies) · [Manual installation](docs/INSTALL.md#build-and-install) · [Local models and controls](docs/INSTALL.md#optional-third-reader) · [Remove](docs/INSTALL.md#remove)

## Your first import

1. Select **C3** on a blank sheet and open **Home → LocalTable**
2. Click **Try a sample table**. Compare the image with the editable preview
3. Click **Insert table**. Check that **D4** contains `1250` and **F4** displays `40%`
4. Click **Undo** in the sidebar to restore the range. If you changed an imported value, Undo stops to protect your edits

| Choose a source | Review the sample | Pick PDF pages |
| --- | --- | --- |
| <img src="docs/images/idle.png" width="275" alt="From Clipboard, Open file, and the sample link"> | <img src="docs/images/preview.png" width="275" alt="Original sample image above its editable preview"> | <img src="docs/images/pages.png" width="275" alt="Pages 3 to 5 selected with Join matching tables checked"> |

*The Excel view above is a mockup. The sidebar screenshots use synthetic data and a simulated workbook.*

## Import your own table

- **Screenshot** Press **⌃⇧⌘4** (Control + Shift + Command + 4), drag around the whole table, then click **From Clipboard**
- **Copied cells or web tables** Copy the selection and click **From Clipboard**. LocalTable uses the table data directly when possible
- **Image file** Click **Open file** or drop the image onto the sidebar

### PDFs and multiple tables

Open a PDF, enter up to 20 pages (e.g., `2, 4-6`), and choose **Read pages**. Select **Join matching tables** for a table that continues across consecutive pages. Check skipped pages against the document. [PDF limits and examples](docs/USAGE.md#pdfs-and-multiple-tables)

### When to review

Check headings, units, signs, and totals before using the result. **Review choices** lets you focus on figures or labels and compare readings with a close-up. Edit a cell directly or change **Numbers** if the separators look wrong. [Formats, rounding, and Undo](docs/USAGE.md)

**Auto-insert is optional and off by default.** An unmarked amount can still be under the wrong year. Keep it off for financial statements, dense pages, and scans.

## Accuracy and speed

**Check the rows and columns even when there are no orange marks.** Two readers can agree on a number in the wrong row. Version 2.5 repairs some shifted annual statements and asks before applying a proposed thousands separator.

On [150 previously tested tables](docs/VALIDATION.md), correct placement rose from 68.0% to 78.2%. Only 12 tables improved. On 130 new development tables, placement rose from 73.8% to 74.0%. Both sets helped develop these changes. See the [release notes](https://github.com/gioguidi/LocalTable/releases) for independent comparisons on unseen tables.

The median on the 150 earlier tables was **2.20 seconds** after warm-up on an M1 Pro. The slowest took 4.44 seconds. First-time preparation can take longer.

## What stays local

LocalTable processes scans in memory using a helper on `127.0.0.1:43827`. It serves Office.js locally. It does not poll the clipboard, upload documents, keep a scan history, or check for updates in the background. Excel, cloud storage, and Universal Clipboard have their own sync settings.

[Security](SECURITY.md) · [How it works](docs/DEVELOPMENT.md) · [Contribute](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
