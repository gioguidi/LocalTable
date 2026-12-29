# Decimal-comma stress test, collection 43

The [ten excerpts](international-test.json) cover **291 numeric targets** in 80 populated body rows from German and Austrian publishers. Of these, 241 use decimal commas, 72 use thousands separators, 34 are negative, 30 carry a plus sign, and 31 include an explicit percent sign. The categories overlap.

Report this group separately. We deliberately selected varied digital PDF tables with visible decimal commas, financial or economic content, and unambiguous source text. The sample includes horizontal rules, banded rows, captions, grouped headings, notes, and two to five numeric columns. It does not estimate accuracy for other locales or scanned pages.

## Sources

Save each public PDF under `dist/international43-reports/` using the listed name. PDF page numbers include covers. The sources and renders have pinned SHA-256 digests.

| Publisher | Local file | Page | Table | Targets |
| --- | --- | ---: | --- | ---: |
| [Aurubis](https://www.aurubis.de/aurubis-com/dam/jcr%3A85a52301-4979-4c00-8a23-a3cf45219900/Aurubis_Geschaeftsbericht_GJ%202023_24.pdf) | `AUR.pdf` | 64 | Share statistics, 2023/24 | 50 |
| [STRABAG](https://www.strabag.com/site/strabag-company-locale/get/params_E-963645346/1127729/STRABAG-SE-Halbjahresbericht-2024-D.pdf) | `STR.pdf` | 5 | Earnings, first half of 2024 | 37 |
| [ANDRITZ](https://www.andritz.com/resource/blob/105250/c2725bb49e301a7ec46110f355dd5d6d/andritz-jahresfinanzbericht-2024-data.pdf) | `AND.pdf` | 43 | Income statement, 2025 | 16 |
| [Jenoptik](https://www.jenoptik.de/-/media/websitedocuments/ir/berichte-und-tabellen/2024/online-gb/jenoptik-konzernlagebericht-2024.pdf) | `JEN.pdf` | 28 | Return on capital employed, 2024 | 12 |
| [OMV](https://www.omv.com/downloads/2025/04/2265f9b6-ac48-7f05-d748-8c26e597f32d/Geschaeftsbericht%202024%20der%20OMV%20Aktiengesellschaft.pdf) | `OMV.pdf` | 57 | Pension plan assets, 2024 | 20 |
| [Deutsche Bundesbank](https://www.bundesbank.de/resource/blob/943842/b2227b33ca43260768fb84220694f933/mL/2024-11-12-zahlungsbilanz-anlage-data.pdf) | `BUB.pdf` | 1 | Balance of payments, September 2024 | 40 |
| [WIFO](https://www.wifo.ac.at/wp-content/uploads/upload-6894/kp_2023_01_.pdf) | `WIF.pdf` | 12 | Growth forecast, 2023 | 20 |
| [Oesterreichische Nationalbank](https://www.oenb.at/dam/jcr%3Ac28718ad-c643-4040-8b3d-03d48cc0e637/08_Konjunktur-aktuell-06_23_Wirtschaftsindikatoren.pdf) | `OEN.pdf` | 26 | Goods trade, June 2023 report | 55 |
| [Dürr](https://www.durr-group.com/fileadmin/durr-group.com/Investors/Downloads/Reports/2024/annual-report-2024-DE.pdf) | `DUR.pdf` | 70 | Noncurrent and current assets, 2024 | 33 |
| [Deutsche Börse](https://www.deutsche-boerse.com/resource/blob/4230596/4bc85406200b4835bdeb0792b5b3a44c/data/Konzernabschluss_DE_2024.pdf) | `DB2.pdf` | 152 | Cash flows, 2024 | 8 |

The ANDRITZ URL contains `2024`. Its pinned PDF cover reads 2025 and the excerpt compares 2025 with 2024. If a link changes, use the exact PDF matching the digest.

## Rebuild

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. Unit tests require only Python. The rebuild reads local files and uses `pdftotext` and `pdftoppm`.

```sh
python3.13 -IBS Tests/PublicFilings/international43/test_international43.py
python3.13 -IBS Tests/PublicFilings/international43/rebuild.py \
  --sources dist/international43-reports --work dist/international43-test
(cd dist/international43-test && shasum -a 256 -c LOCK.sha256)
```

Repeated builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `9ef663ff700f3e88c72d57aba3542bc9fe8f3282e70ec360326c5785bd61c433`. Poppler may report an invalid font weight. The script checks the exact rendered PNGs, printed grids, and output manifests.

## Reading the references

We chose crop rectangles and row and column boundaries in PDF points before running recognition. The rebuild script uses Poppler's word positions to assign each word by its center, combine wrapped lines, and anchor spanning headings in the first covered cell. The 144 dpi crops keep the original colors and typography. Excerpts may omit subsequent rows or surrounding notes.

- `printedCells` retains the source punctuation, signs, labels, and headings with spaces between words. We preserve the visible hyphen in a wrapped heading and restore the printed euro sign in the Deutsche Börse heading
- `cells` supplies the same fixed coordinates to both readers' [numeric scorer](../independent.py). Only body amounts change notation (e.g., `– 1.545,6` becomes `-1,545.6`, `1 056,2` becomes `1,056.2`, and `19,6 %` becomes `19.6%`)
- Percentages written only in a header or label stay at the displayed numeric scale. Years, units, and note indices in label columns stay as text. Three blank STRABAG changes and four blank cells beside OMV's category heading remain empty

## Validation

We inspected all ten renders. A second extraction with PyMuPDF 1.26.5 agreed on all 450 populated cells after accounting for page rotation, whitespace, and the visually verified euro sign. We checked all 291 scorer values against a separate decimal conversion. Fourteen totals from ANDRITZ, Dürr, Jenoptik, and OMV reconcile within the displayed rounding precision. We retained all figures as printed. At Dürr, one subtotal differs from the sum of its components by €0.1 million, and two percentage subtotals differ by 0.1 percentage point.

No earlier case names, image hashes, or normalized grids matched among 5,417 archived references. We also screened for repeated pairs of nonzero magnitudes in the first two amount columns, using [the prior threshold](../filings37/README.md) of 40% of the smaller set and at least two pairs. No matches met that threshold. Recognition results played no part in selection or annotation.
