# Financial tables from public reports

This optional benchmark measures how many printed amounts become usable Excel numbers. It sends only PNG pixels to the local reader. The original PDFs, rendered images, and OCR results stay in a local work directory. Normal builds and tests fetch none of these reports.

| Input | Distinct excerpts | Amounts per pass |
| --- | ---: | ---: |
| [Apple 2023](https://s2.q4cdn.com/470004039/files/doc_earnings/2023/q4/filing/_10-K-Q4-2023-As-Filed.pdf), [Meta 2024](https://s21.q4cdn.com/399680738/files/doc_financials/2024/ar/Meta-12-31-2024-10K-ARS.pdf), [Walmart 2024](https://corporate.walmart.com/content/dam/corporate/documents/newsroom/2024/04/25/walmart-releases-2024-annual-report-and-proxy-statement/walmart-inc-2024-annual-report.pdf), and [Delta 2024](https://s2.q4cdn.com/181345880/files/doc_financials/2024/q4/DAL-12-31-2024-10K-2-11-25-Filed.pdf) Form 10-K tables | 10 | 272 at 150 dpi and the same 272 at 85 dpi |
| Scans of printed [Coca-Cola 1970](https://archive.org/download/cocacolacoannualreports/cocacola1970.pdf) and [Kellogg 2001](https://archive.org/download/kelloggcoannualreports/kellogg2001.pdf) annual reports | 6 | 129 at 150 and 200 dpi respectively |

There are **16 distinct excerpts, 401 amounts, and 26 images**. The two resolutions of each modern table overlap. Only the historical annual reports are paper scans.

## Prepare the images

From the project root, use a separate environment to render the PDFs. This step needs PyMuPDF and Poppler’s `pdftoppm`. The reference images used PyMuPDF 1.26.5 and Poppler 26.12.0. Rendering may vary with library versions. Skip dependency installation if those tools are already available.

```sh
brew install poppler python@3.13
python3.13 -m venv dist/filing-tools
dist/filing-tools/bin/python -m pip install pymupdf==1.26.5
```

The following command downloads six public PDFs and checks their [pinned digests](sources.json) before rendering. It does not upload local data.

```sh
dist/filing-tools/bin/python Tests/PublicFilings/prepare.py --work dist/filings --download
```

For an offline rerun, omit `--download`. The default cache is `dist/filings/sources`. Use `--sources PATH` for an existing directory with the six filenames in `sources.json`. A missing or changed PDF stops preparation. [Cases](cases.json) use one-based PDF pages. Modern `rect` coordinates are left, top, right, and bottom in PDF points from the top left. Historical `crop` coordinates are left, top, width, and height in pixels at the given resolution.

## Run locally

Use the [normal Mac build tools](../../docs/INSTALL.md#dependencies) and Node.js 20 or later. Run from the checkout matching the sidebar version. The following commands build the staged helper, exercise it, and score the results. After staging and preparing the images, the benchmark needs no network connection.

```sh
set -e
source Pane/python.sh
./Pane/stage.sh
"$PYTHON" -I -B -S Tests/PublicFilings/benchmark.py --work dist/filings --root dist/pane/stage
"$PYTHON" -I -B -S Tests/PublicFilings/score.py --work dist/filings --json dist/filings/scores.json
```

For the installed reader configuration, replace `--root dist/pane/stage` with `--root "$HOME/Library/Application Support/LocalTable"`. The runner verifies the image hashes from preparation. It calls the local helper code directly, then feeds each recognition result to the [sidebar test host](../../Pane/test_pane.js) twice, once in Automatic mode and once in US mode. The mock counts calls to insert at a simulated empty destination. It does not access Excel or the system clipboard. `readSeconds` covers recognition only. Use a different work directory for each run you want to keep.

## Check alignment before interpreting results

Compare `images/NAME.png` with `outputs/NAME.json` under the work directory, especially `automatic.request.cells`. The [default map](layout.json) was audited against a 1.6.0 run. For the older baseline, use `--layout Tests/PublicFilings/layout-1.5.0.json`. The scorer rejects changed dimensions, changed table splits, repeated coordinates, and mixed runs. It cannot detect semantic row shifts that preserve the same dimensions.

If a layout differs, copy `layout.json` into the work directory and update the affected entries after inspecting the image and proposed grid. Keep the reference amounts unchanged. `shape` gives the full grid height and width, and `blocks` lists those dimensions for each detected table before stacking. `rows` and `columns` map source amount rows and year columns to one-based grid positions, including any separator rows. Use `null` for a lost or merged position. Never join fragments or move an amount to improve a score. Rerun `score.py` with `--layout dist/filings/layout.json`.

- `typed` counts exact signed numeric matches without a percentage flag. `rightText` counts correctly preserved amounts held as text
- `wrongNumber` counts incorrect numeric values or percentage flags. `otherText` and `missing` count other strings and absent values. A failed scan counts all its amounts as missing
- `complete` counts images with every scored amount correct and numeric. `attempts` counts mock insert calls. `attemptsWithMisses` counts calls on images with at least one amount that was wrong, absent, or left as text
- `readFailures` counts images with no table. `fallbackImages` counts images where at least one table used two Tesseract passes without Vision. Report these alongside accuracy, since machine load and model preparation can change both
- Source dashes, headers, row labels, footnotes, and extra cells outside mapped positions do not contribute to the amount score. Even a fully correct amount score does not verify the whole worksheet

To test just the scorer without any documents or OCR, run `python3.13 -I -B -S Tests/PublicFilings/test_score.py`.
