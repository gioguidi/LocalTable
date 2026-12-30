# Decimal-comma financial tables, collection 47

The [eight excerpts](international-test.json) cover **375 amounts in 104 rows**. They include 354 decimal commas, 131 negatives (44 in parentheses), 43 grouped thousands, and 69 explicit percentages. Counts overlap. Another 35 amount cells are blank.

Each public report contributed one table. We chose the excerpts before recognition to vary row labels, headers, and the number of amount columns (two to seven). This small sample favors digital European financial reports with usable embedded text. Report results separately from scans and photographs.

## Rebuild

Save the linked PDFs in `dist/international47-reports/` with the names below. PDF page numbers include covers.

| Issuer | File | Page | Excerpt | Amounts |
| --- | --- | ---: | --- | ---: |
| [Krones](https://www.krones.com/media/downloads/Q3_2025_d.pdf) | `KRONES.pdf` | 18 | Cash flow, first nine months of 2025 | 28 |
| [Ebro Foods](https://www.ebrofoods.es/wp-content/uploads/informe_anual/informeanual2025/pdf/1-4-0-areas-de-negocio.pdf) | `EBRO.pdf` | 8 | Consolidated income, 2023–2025 | 61 |
| [Alma Media](https://mb.cision.com/Public/11209/4259193/92a5a21858a4b9a8.pdf) | `ALMA.pdf` | 16 | Alma News Media key figures, Q3 2025 | 59 |
| [Nexity](https://echanges.dila.gouv.fr/OPENDATA/AMF/349/2025/07/FC349590326_20250724.pdf) | `NEXITY.pdf` | 15 | Consolidated net debt, June 2025 | 26 |
| [Manitou Group](https://www.manitou-group.com/wp-content/uploads/2025/07/250730_CP_Resultats_S1_2025_FR.pdf) | `MANITOU.pdf` | 2 | Divisional results, first half of 2025 | 49 |
| [Mondadori](https://www.gruppomondadori.it/content/uploads/2025/03/CS-Bilancio-2024_ITA.pdf) | `MONDADORI.pdf` | 16 | Consolidated cash flow, 2024 | 32 |
| [Karnell](https://storage.mfn.se/f482d62d-2847-47b3-be71-fb831f5eb571/karnell-q4-2024.pdf) | `KARNELL.pdf` | 10 | Consolidated income, Q4 2024 | 60 |
| [Rejlers](https://mb.cision.com/Main/6235/4303029/3918614.pdf) | `REJLERS.pdf` | 13 | Consolidated income, Q4 2025 | 60 |

From the repository root, choose a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. These steps run offline.

```sh
python3.13 -IBS Tests/PublicFilings/international47/rebuild.py \
  --sources dist/international47-reports --work dist/international47-test
python3.13 -IBS Tests/PublicFilings/international47/test_international47.py \
  --work dist/international47-test
(cd dist/international47-test && shasum -a 256 -c LOCK.sha256)
```

The [rebuild](rebuild.py) checks PDF, grid, image, and output hashes. Poppler may warn about a font weight. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `8849f1416c281e9eab33b7bceef8b1e824a075dfef57729cba40f376f115e845`.

## Reference checks

- We checked every crop visually. PyMuPDF 1.26.5 and Poppler agreed on all 543 populated cells after normalizing Unicode and spacing. Both used the same manually selected cell boundaries
- Karnell's grouped headings occupy the first column of each span. Its note numbers stay with the labels. We kept Nexity's repeated rows and Ebro's right-aligned percentage labels
- `printedCells` retains source punctuation. The [shared converter](../international45/rebuild.py) normalizes numeric punctuation in `cells`. A percent sign inside a cell scales the value by 1/100. A percentage in a heading alone leaves the printed magnitude unchanged
- The [tests](test_international47.py) check all amounts and 78 subtotals. Of those subtotals, 63 matched exactly and 14 differed by one unit in the last displayed digit. For Ebro's 2024 result, we kept the printed `228.289` even though `308.883 − 80.054 = 228.829`. A second visual check at 300 dpi confirmed the discrepancy
- No earlier collection through 46 matched a source URL, PDF hash, image hash, or normalized grid. None of the 6,021 archived case and grid combinations met the [amount-pair overlap threshold](../filings37/README.md)
