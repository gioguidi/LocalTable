# Decimal-comma financial tables, collection 48

[Eight public reports](international-test.json) provide **351 amounts across 86 body rows**. They include 315 decimal commas, 119 negatives (16 in parentheses), 37 grouped thousands, and 38 explicit percentages. Counts overlap. Two dashes and 16 blank positions remain separate from zero.

We selected one excerpt per report before recognition. The sample covers two to seven amount columns, grouped headers, wrapped labels, a section heading, and note columns. It favors digitally published European results with usable embedded text, including five Nordic issuers. Report it separately from scans and photos.

## Rebuild

Save each linked PDF under `dist/international48-reports/` with the listed name. PDF page numbers include covers.

| Issuer | File | Page | Excerpt | Amounts |
| --- | --- | ---: | --- | ---: |
| [Fiskars](https://mb.cision.com/Main/17472/4055784/3071799.pdf) | `FISKARS.pdf` | 24 | Consolidated income, Q3 2024 | 59 |
| [Scanfil](https://www.scanfil.com/wp-content/uploads/2026/06/Scanfil-tammi-maaliskuu-2025-osavuosikatsaus.pdf) | `SCANFIL.pdf` | 2 | Key figures, Q1 2025 | 37 |
| [Dürr](https://www.durr-group.com/fileadmin/durr-group.com/Media/News/2025/Files/250723-duerr-h1-2025-DE.pdf) | `DUERR.pdf` | 5 | Group performance, first half of 2025 | 30 |
| [Cairo Communication](https://www.cairocommunication.it/sites/default/files/comunicati/Comunicato%20stampa%20approvazione%20risultati%20al%2031%20dicembre%202025.pdf) | `CAIRO.pdf` | 7 | Consolidated results, 2025 | 34 |
| [NOS](https://www.nos.pt/content/dam/nos/institucional/investidores/investidores_pt/resultados-e-apresenta%C3%A7%C3%B5es/resultados/resultados-2025/4t25/NOS-Comunicado-de-resultados-4T25.pdf) | `NOS.pdf` | 10 | Consolidated balance sheet, Q4 2025 | 24 |
| [INVISIO](https://storage.mfn.se/c9deaec6-2bc5-45b8-a382-71e35368da6a/kvartalsrapport-q3-2025.pdf) | `INVISIO.pdf` | 11 | Operating cash flow, Q3 2025 | 45 |
| [Boule Diagnostics](https://storage.mfn.se/fe678542-b453-42b4-8baf-1b9f22c7913b/delarsrapport-q3-2025.pdf) | `BOULE.pdf` | 10 | Consolidated income, Q3 2025 | 66 |
| [Telia](https://mb.cision.com/Main/40/4255012/3738768.pdf) | `TELIA.pdf` | 9 | Estonian operations, Q3 2025 | 56 |

Run offline from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. Poppler may warn about a font weight.

```sh
python3.13 -IBS Tests/PublicFilings/international48/rebuild.py \
  --sources dist/international48-reports --work dist/international48-test
python3.13 -IBS Tests/PublicFilings/international48/test_international48.py \
  --work dist/international48-test
(cd dist/international48-test && shasum -a 256 -c LOCK.sha256)
```

The [shared renderer](../international47/rebuild.py) checks PDF, crop, grid, and output hashes. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `d89855b833de58e74ef5278de3f43837ea30f5dc9c564c7aa527274eb83edb4a`.

## Reference checks

- We inspected each crop visually. PyMuPDF 1.26.5 and Poppler agreed on all 507 populated cells after normalizing Unicode and spacing. Both used the same manual grid boundaries
- `printedCells` retains source punctuation. In `cells`, the [converter](../international45/rebuild.py) normalizes numeric punctuation. Only a percent sign inside a cell scales its value by 1/100
- The [tests](test_international48.py) verify 67 subtotals and 19 ratios against the displayed precision. Of the subtotals, 45 matched exactly, 21 differed by one unit in the last displayed digit, and one differed by two. All fit the rounding bounds. We kept each figure as printed
- We found no duplicate source URL, PDF hash, image hash, or normalized grid through collection 47. None of the 6,069 archived case and grid combinations met the [amount-pair overlap threshold](../filings37/README.md)
- The isolation check covers source documents and table content. Cairo consolidates RCS, which appeared separately in [collection 46](../international46/README.md). Cairo's 2024–2025 results and RCS's 2022–2023 assets and working capital use different figures and layouts
