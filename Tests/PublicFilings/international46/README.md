# Decimal-comma financial tables, collection 46

The [eight excerpts](international-test.json) contain **286 amounts in 88 rows**. They include 248 decimal commas, 72 negative figures (eight in parentheses), 40 grouped thousands, and 21 explicit percentages. Counts overlap. Seven dashes and five blank amount cells remain distinct from the one printed zero.

We selected a different public report for each table before running any recognition. The tables span two to six amount columns and include wrapped labels, notes, section titles, and stacked headings. This small, deliberately varied sample favors digitally published European financial results with usable embedded text. Report it separately from scans and photographs.

## Rebuild

Save the linked PDFs in `dist/international46-reports/` with the names below. PDF page numbers include covers.

| Issuer | File | Page | Excerpt | Amounts |
| --- | --- | ---: | --- | ---: |
| [DHL Group](https://group.dhl.com/content/dam/deutschepostdhl/de/media-center/investors/documents/zwischenberichte/2024/DHL-Group-Quartalsmitteilung-Q3-2024.pdf) | `DHL.pdf` | 3 | Express performance, Q3 2024 | 52 |
| [KION Group](https://berichte.kiongroup.com/2024/zb/3/_assets/downloads/2024-Q3_Quartalsmitteilung_KION_Group.pdf?h=r8q7i_Cr) | `KION.pdf` | 22 | Consolidated income, Q3 2024 | 40 |
| [Freelance.com](https://investors.freelance.com/wp-content/uploads/2024/10/CP-Freelance-S1-Results_FR.pdf) | `FREELANCE.pdf` | 4 | Equity and liabilities, June 2024 | 24 |
| [Gaumont](https://www.gaumont.com/sites/com/files/2024-09/R%C3%A9sultats%20semestriels%20consolid%C3%A9s%20au%2030%20juin%202024.pdf) | `GAUMONT.pdf` | 4 | Revenue by business, first half of 2024 | 26 |
| [RCS MediaGroup](https://italia-informa.com/public/italiainforma/ComunicatiStampa/RCS/RCS_27_MARZO.pdf) | `RCS.pdf` | 24 | Reclassified assets and working capital, 2023 | 44 |
| [Elisa](https://static.elisa.com/v2/image/2tqybbhjs47b/5QWtrdGlbVdkynIlvOdv5Z/Osavuosikatsaus%20Q1%202024.pdf) | `ELISA.pdf` | 12 | Consolidated income, Q1 2024 | 42 |
| [Purmo Group](https://purmogroup.com/wp-content/uploads/2024/04/Purmo_Group_Q1_2024_osavuosikatsaus_24042024_FINAL.pdf) | `PURMO.pdf` | 40 | Key figures, Q1 2024 | 39 |
| [Kemira](https://www.kemira.com/app/uploads/2024/04/kemira-tammi-maaliskuun-2024-osavuosikatsaus.pdf) | `KEMIRA.pdf` | 32 | Tangible assets, Q1 2024 | 19 |

From the repository root, choose a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. These steps run offline.

```sh
python3.13 -IBS Tests/PublicFilings/international46/rebuild.py \
  --sources dist/international46-reports --work dist/international46-test
python3.13 -IBS Tests/PublicFilings/international46/test_international46.py \
  --work dist/international46-test
(cd dist/international46-test && shasum -a 256 -c LOCK.sha256)
```

The [rebuild](rebuild.py) checks PDF, grid, image, and output hashes. Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `100856103d1be6ecd6cdd8523d34df0f8373f0d443669490ac0d6bec8507a6aa`.

## Reference checks

- We checked every crop visually. PyMuPDF 1.26.5 and Poppler agreed on all 431 populated cells after normalizing Unicode and spacing. Both used the same manually selected cell boundaries
- We kept each wrapped KION label with its amount row, treated the two lines of each RCS date as one heading, and excluded Elisa's note column from amounts. Blank spacer rows carry no reference values
- `printedCells` retains source punctuation. The [shared converter](../international45/rebuild.py) normalizes numeric punctuation in `cells`. Only a percentage sign in the cell scales a value by 1/100. A percentage in a column heading alone leaves the printed magnitude unchanged
- The [tests](test_international46.py) verify scale and sign independently. Of 38 subtotals checked, 29 matched exactly and nine differed by one unit in the last displayed digit. All figures remain as printed
- We found no matching source URL, PDF hash, image hash, or normalized grid in earlier collections through 45. No earlier reference met the [amount-pair overlap threshold](../filings37/README.md)
