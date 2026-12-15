# Independent financial tables

These 18 tables from seven additional issuers were selected and labeled before testing the 2.0 candidate and the 1.9 baseline. They cover 344 printed amounts. Keep the two sets separate when reporting results. Future changes informed by these examples should treat them as development data.

| | [Fiscal 2024 filings](filings.json) | [1970 annual report scans](scans.json) |
| --- | ---: | ---: |
| Issuers | 4 | 3 |
| Images | 12 | 6 |
| Amounts | 248 | 96 |
| Heading cells | 44 | 30 |
| Row label positions | 120 | 57 |
| Other body cells | 64 blanks, 8 dashes | 18 blanks |

## Obtain the source PDFs

Only the manifests and test code ship with the repository. Save the PDFs for the desired set in a local folder such as `dist/reports` under the names below. The [preparation script](prepare.py) reads local files and checks their SHA-256 digests before rendering. Use the pinned edition because other versions can have different pages or typesetting.

| File | Source | Income | Assets | Cash flows |
| --- | --- | ---: | ---: | ---: |
| `hd.pdf` | [Home Depot](https://ir.homedepot.com/~/media/Files/H/HomeDepot-IR/2025/HD_2024_AR_IRsite_v2.pdf) | 47 | 46 | 50 |
| `vz.pdf` | [Verizon](https://www.verizon.com/about/sites/default/files/2024-Annual-Report-on-Form-10k.pdf) | 54 | 56 | 57 |
| `cmcsa.pdf` | [Comcast, archived filing](https://www.annualreports.com/HostedData/AnnualReportArchive/c/NASDAQ_CMCSA_2024.pdf) | 65 | 68 | 67 |
| `tgt.pdf` | [Target](https://corporate.target.com/getmedia/c23bca62-1790-47bd-ad0e-6971aee4f78d/2024-Annual-Report-Target-Corporation.pdf) | 49 | 51 | 52 |
| `ford1970.pdf` | [Ford](https://www.energylawprof.com/wp-content/uploads/2015/03/Ford-Motor-Company-Annual-Report-1970.pdf) | 28 | 29 | |
| `ge1970.pdf` | [General Electric](https://archive.org/download/generalelectriccompanyannualreports/generalelectric1970.pdf) | 27 | 28 | |
| `pep1970.pdf` | [PepsiCo](https://archive.org/download/pepsicofritolayannualreports/pepsico1970.pdf) | 34 | 32 | |

The [Comcast issuer link](https://www.cmcsa.com/static-files/f353e849-8ebe-449c-a6ae-9d769b06eaa9) returned HTTP 403 during preparation, so the archived copy of the same filing is the pinned source. All four preselected filing issuers qualified. The archive search considered Ford, General Motors, IBM, General Electric, and PepsiCo in that order until three eligible issuers were found. No complete qualifying General Motors or IBM scan was located for the years searched (1970, 1960, 1980, and 1990).

## Rebuild and run

Use the [Mac build tools](../../../docs/INSTALL.md#dependencies), Node.js 20 or later, and Poppler (`brew install poppler`). The reference renders used Poppler 26.12.0 and macOS `sips` 316. Other versions can change image bytes. A different image or reference digest stops the run.

From the repository root, choose a fresh work directory for each run. Omit `--run` to verify the files and rebuild the crops and references without invoking OCR. Preparation alone needs Python 3.13 and the rendering tools. For a full run, build the local helper first.

```sh
set -e
source Pane/python.sh
./Pane/stage.sh
for group in filings scans; do
    "$PYTHON" -I -B -S Tests/PublicFilings/independent/prepare.py \
        --set "$group" --sources dist/reports \
        --work "dist/independent/$group" --run
done
```

The default helper is `dist/pane/stage`. Use `--root DIRECTORY` from the matching checkout to test an installed reader. Report whether the optional third reader was enabled. Only PNG bytes go to recognition. The [offline benchmark](../benchmark.py) replays the pane against a simulated Excel host. It makes no workbook edits and never reads the system clipboard.

Each work directory contains `images/`, `images.json`, and `references.json`. A full run adds `outputs/` and `scores.json`. To rescore saved outputs without reading the images again through OCR, run the [fixed-grid scorer](../independent.py) directly.

```sh
python3.13 -I -B -S Tests/PublicFilings/independent.py --work dist/independent/filings
python3.13 -I -B -S Tests/PublicFilings/independent.py --work dist/independent/scans
```

For manifest and scorer checks without any PDFs or models, run `python3.13 -I -B -S Tests/PublicFilings/independent/test_fixtures.py` and `python3.13 -I -B -S Tests/PublicFilings/test_independent.py`.

## Selection, references, and scoring

- PDF pages start at one. Each `crop` gives x, y, width, and height in pixels from the upper left. The digital filings use a single 110 dpi render of the audited consolidated statements. Each excerpt includes the period heading and the first ten nonempty body rows, including section labels and subtotals
- The scans use the first eight amount rows of each consolidated statement, including intervening section headings and unlabeled totals. Ford’s page stencils use their native horizontal and vertical resolutions, including highlights already present in the archived PDF. The other scans use the embedded page images at native size
- Manual annotations retain signs, currency marks, punctuation, blanks, and printed dashes. Wrapped dates and labels form one logical cell. Dotted leaders and horizontal rules are decoration. Spanning scan captions appear once in the first applicable heading cell
- To avoid reproducing report text, the first column of each digital filing row is a zero-based word range with an exclusive end. It selects the corresponding label from the local PDF page using `pdftotext -layout` and whitespace splitting. Scan labels are transcribed directly. All numeric targets are fixed in the manifests. The original references were checked visually and the digital excerpts cross-checked against embedded PDF words. The digest covers the entire rebuilt grid and source metadata in sorted, compact UTF-8 JSON
- `typed` requires a numeric Excel proposal with the expected sign, value, and percentage flag at the printed coordinate. `wrongAtPosition` includes a correct figure displaced by a shifted row or column. Numbers left as text and missing values receive no credit. Every amount stays in the denominator after a failed read
- `complete` requires matching dimensions and all amounts correct. `fullTables` additionally checks headings, labels, blanks, dashes, and currency omissions. `attemptsWithTableErrors` counts simulated automatic insertions that fail this broader check. Review the actual output grids before attributing a score change to digit recognition
