# US annual reports, collection 45

The [16 excerpts](financial-test.json) cover **315 numeric targets in 129 rows**, including 47 negatives and 10 percentages. Another 13 entries are printed dashes. Eight excerpts compare two years and eight compare three.

Use **eight independent report groups**. Each issuer contributes two tables on distinct pages. Four are banks. These public, digitally generated reports favor regular columns and readable native text. They provide little evidence about photographed tables, paper scans, or less structured layouts.

## Rebuild

Save the linked 2024 PDFs under `dist/filings45-reports/` using the filenames below. PDF page numbers include covers. Keep source PDFs and generated images out of Git.

| Issuer | File | Pages |
| --- | --- | --- |
| [Southside Bancshares](https://companiesmarketcap.com/annual-reports/1121.ar.en.2024.pdf) | `SBSI.pdf` | 7, 91 |
| [Grocery Outlet](https://companiesmarketcap.com/annual-reports/6269.ar.en.2024.pdf) | `GO.pdf` | 84, 90 |
| [Northeast Bank](https://companiesmarketcap.com/annual-reports/1650.ar.en.2024.pdf) | `NBN.pdf` | 63, 89 |
| [REX American Resources](https://companiesmarketcap.com/annual-reports/3402.ar.en.2024.pdf) | `REX.pdf` | 32, 58 |
| [Oil-Dri Corporation of America](https://companiesmarketcap.com/annual-reports/7120.ar.en.2024.pdf) | `ODC.pdf` | 49, 70 |
| [SmartFinancial (SmartBank)](https://companiesmarketcap.com/annual-reports/1154.ar.en.2024.pdf) | `SMBK.pdf` | 110, 91 |
| [JBG SMITH](https://companiesmarketcap.com/annual-reports/7362.ar.en.2024.pdf) | `JBGS.pdf` | 117, 104 |
| [Trustco Bank](https://companiesmarketcap.com/annual-reports/895.ar.en.2024.pdf) | `TRST.pdf` | 53, 49 |

Run from the repository root with a fresh output folder. We used Python 3.13.18 and Poppler 26.12.0 on macOS. The tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings45/test_filings45.py
python3.13 -IBS Tests/PublicFilings/filings45/rebuild.py \
  --sources dist/filings45-reports --work dist/filings45-test
(cd dist/filings45-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) verifies the PDFs, grids, images, and indexes. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `e345830db736d184d86bc7bc7f23a75715e43e2c0dab93619bebacfc2d5be38d`. Other fonts, renderer versions, or source revisions can change the hashes.

## Selection and validation

The first 400 attempts from pages 28–35 of the [US issuer index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/?page=28) returned no PDFs. We retried 14 issuers whose reports were unavailable in [collection 44](../filings44/README.md), allowing 175 seconds and 22 MB each. Nine PDFs downloaded, and eight contained eligible tables. The order by SHA-256 of `LocalTable filings45/TICKER` was SBSI, MPT, GO, NBN, REX, ODC, SMBK, YELP, FSBC, CHMG, VTOL, JBGS, METC, TRST.

We ranked excerpts by SHA-256 of `LocalTable filings45/TICKER/PAGE/START`, using one-based pages and zero-based year lines. Eligible tables have one label column, two or three years ending in 2024, four to ten populated rows, at least nine amounts, and a dollar sign. We alternated preferred column counts by issuer rank and reversed the preference for second pages. We skipped a continuation and two candidates repeating net income from the same issuer’s first table.

[Heading and section coordinates](../filings40/README.md#heading-and-section-annotations) are zero-based. For multiple date captions, `periodCell` marks the first. Each caption stays over its own column. Units outside the excerpt are excluded. We preserved visible footnote markers and joined one wrapped label.

No name, image hash, or normalized grid repeated within this set or against 5,907 archived images and 5,866 distinct normalized grids through collection 44. We also screened for two or more shared pairs of absolute nonzero values in the first two years covering at least 40% of the smaller set.

We visually checked all crops before OCR. Poppler word positions and layout mode agreed. An independent PyMuPDF 1.26.5 character-position check matched all 540 populated physical entries after normalizing spacing, Unicode, and decorative leaders. Joining the wrapped label left 539 populated cells. All 42 selected arithmetic checks with fully numeric terms across 13 tables and eight reports reconciled exactly.
