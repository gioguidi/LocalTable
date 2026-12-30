# US annual reports, collection 46

The [eight excerpts](financial-test.json) cover **172 numeric targets in 69 rows**. Nineteen amounts are negative. Five printed dashes remain separate from zero. Four tables compare two years and four compare three.

Use **six report groups** for uncertainty estimates. Yelp and Medical Properties Trust each contribute two distinct pages. All target amounts are whole numbers, 161 with thousands separators. This small, deliberately varied set of digital filings provides little evidence about decimal values, camera photos, or damaged paper.

## Rebuild

Save the linked 2024 PDFs under `dist/filings46-reports/` using the filenames below. PDF page numbers include covers. Keep PDFs and generated images out of Git.

| Issuer | File | Pages |
| --- | --- | --- |
| [Yelp](https://companiesmarketcap.com/annual-reports/616.ar.en.2024.pdf) | `YELP.pdf` | 203, 219 |
| [Medical Properties Trust](https://companiesmarketcap.com/annual-reports/3286.ar.en.2024.pdf) | `MPT.pdf` | 77, 67 |
| [AAON](https://companiesmarketcap.com/annual-reports/3531.ar.en.2024.pdf) | `AAON.pdf` | 59 |
| [Chemung Financial](https://companiesmarketcap.com/annual-reports/141255.ar.en.2024.pdf) | `CHMG.pdf` | 117 |
| [Ramaco Resources](https://companiesmarketcap.com/annual-reports/1355.ar.en.2024.pdf) | `METC.pdf` | 88 |
| [Bristow Group](https://companiesmarketcap.com/annual-reports/7831.ar.en.2024.pdf) | `VTOL.pdf` | 94 |

Run from the repository root with a fresh output folder. We used Python 3.13.18 and Poppler 26.12.0 on macOS. The tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings46/test_filings46.py
python3.13 -IBS Tests/PublicFilings/filings46/rebuild.py \
  --sources dist/filings46-reports --work dist/filings46-test
(cd dist/filings46-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks the PDFs, grids, images, and indexes. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `10620f98ba6a1d6f0ec62da86d92e1ceec91238a75b0a737cad5d4b4cb724d9d`. Other fonts, renderer versions, or PDF revisions can change the hashes.

## Selection and validation

Seven reports previously exceeded the transfer limits in [collection 36](../filings36/README.md) or [45](../filings45/README.md). We retried with a 70 MB limit. Their order by SHA-256 of `LocalTable filings46/TICKER` was YELP, MPT, SCL, AAON, CHMG, METC, VTOL. SCL yielded no eligible excerpts. No selected report contributed earlier test cases.

We followed [collection 45’s selection rules](../filings45/README.md#selection-and-validation) with the seed `LocalTable filings46/TICKER/PAGE/START`. We took one excerpt per eligible issuer, then a different page for the first two. For second pages we favored wrapped labels within the preferred period count. We excluded extra label columns, repeated headers within the same excerpt, and units sharing a line with a section name.

[Heading and section coordinates](../filings40/README.md#heading-and-section-annotations) are zero-based. We joined a two-line unit heading on MPT page 77 and a wrapped expense label and section name on YELP page 219. We retained visible footnote markers and omitted units outside the crops.

We checked all images visually before recognition. No case repeated a name, image hash, or normalized grid within this set or against 6,003 archived images and 5,962 distinct normalized grids through collection 45. We also screened for shared amount pairs as in collection 45.

Poppler word positions and layout mode agreed. An independent PyMuPDF 1.26.5 character-position check matched all 286 populated physical entries after normalizing Unicode, spacing, and decorative leaders. Joining wrapped text left 283 populated cells. All 34 selected arithmetic checks with fully numeric terms across seven tables reconciled exactly.
