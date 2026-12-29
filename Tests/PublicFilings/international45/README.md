# Decimal-comma financial tables, collection 45

The [16 excerpts](international-test.json) cover **472 amounts in 128 rows** from 16 issuers. They include 371 decimal commas, 140 negative values, 38 parenthesized negatives, 69 grouped thousands, and 105 explicit percentages. Counts overlap. Eight printed dashes and one blank remain separate from zero.

We selected legible financial tables from different public PDFs before recognition. The sample spans seven languages and two to six amount columns. It favors digitally published European results with usable embedded text. Report it separately from scans and photographs.

## Rebuild

Save each linked PDF under `dist/international45-reports/` with the listed name. Page numbers include covers.

| Issuer | File | Page | Excerpt | Amounts |
| --- | --- | ---: | --- | ---: |
| [DEUTZ](https://www.deutz.com/fileadmin/contents/global/investoren/financial_reports/2025/20250430_DEUTZ_QM_Q1_2025_de_sec.pdf) | `DEUTZ.pdf` | 19 | Cash flow, Q1 2025 | 20 |
| [Hermès](https://assets-finance.hermes.com/s3fs-public/node/pdf_file/2026-02/1770841502/hermes_20260212_cp_resultatsannuels2025_vf.pdf) | `HERMES.pdf` | 7 | Revenue by business, Q4 2025 | 32 |
| [TF1](https://groupe-tf1.fr/sites/default/files/communiques/CP%20TF1%20R%C3%A9sultats%20FY25.pdf) | `TFONE.pdf` | 1 | Quarterly and annual revenue, 2025 | 36 |
| [NRJ Group](https://www.nrjgroup.fr/files/2026/03/nrj-group-avis-resultats-annuels-2025.pdf) | `NRJ.pdf` | 6 | Restated results, 2024 | 29 |
| [Thales](https://live.euronext.com/sites/default/files/company_press_releases/attachments/2026/03/03/cpr03_lesechos_16165_1392195_Thales_publie_ses_rsultats_annuels_2025__communiqu_de_presse__3_mars_2026.pdf?VersionId=UiQZFhAKMpr5kgXXshMXUzNRVzK7mAhK) | `THALES.pdf` | 7 | Revenue by segment, 2025 | 32 |
| [CSP International](https://cspinternational.it/files/comunicati-2026/Comunicato%20Stampa%2024_04_2026%20ore%2021_33%20-%20Approvazione%20progetto%20Bilancio%202025.pdf) | `CSPIT.pdf` | 8 | Consolidated income, 2025 | 34 |
| [CTEK](https://mb.cision.com/Main/8516/4303644/3920595.pdf) | `CTEK.pdf` | 16 | Parent company income, 2025 | 36 |
| [DistIT](https://storage.mfn.se/17a270be-c655-43ce-8c49-cc8ed2e3dce3/distit-delarsrapport-q1-2025.pdf) | `DISTIT.pdf` | 16 | Currency effects, Q1 2025 | 30 |
| [Fasadgruppen](https://storage.mfn.se/32c4af44-d983-4fc5-a9b3-b1de95de4353/delarsrapport-2025-q1-250506-final.pdf) | `FASAD.pdf` | 15 | Parent company income, Q1 2025 | 35 |
| [Elis](https://fr.elis.com/sites/fr.elis.com/files/2024/03/06/Elis%20-%20R%C3%A9sultats%20annuels%202023%20-%20Communiqu%C3%A9%20de%20presse.pdf) | `ELIS.pdf` | 2 | Regional revenue growth, 2023 | 43 |
| [Banco Montepio](https://www.bancomontepio.pt/content/dam/montepio/pdf/institucional/investor-relations/relatorios-comunicados-e-informacao-financeira/2025/informacao-anual/banco-montepio-resultados-consolidados-2025.pdf) | `MONTEPIO.pdf` | 26 | Consolidated earnings, 2025 | 20 |
| [FNM](https://www.fnmgroup.it/wp-content/uploads/2024/08/20240801-Comunicato-stampa-risultati-IH-2024_IT-clean-final.pdf) | `FNMIT.pdf` | 11 | Consolidated income, first half of 2024 | 24 |
| [I Grandi Viaggi](https://euroborsa.it/public/euroborsa/Comunicati_Stampa/I_Grandi_Viaggi/20250317_162123_1_.pdf) | `VIAGGI.pdf` | 9 | Reclassified income, January 2025 | 40 |
| [Metsä Group](https://www.metsagroup.com/globalassets/metsa-group/documents/investors/financial-reporting/results/2025/q1/metsa-group-tammi-maaliskuu-2025-osavuosikatsaus.pdf) | `METSA.pdf` | 30 | Cash flow adjustments, Q1 2025 | 27 |
| [Hedeselskabet](https://www.hedeselskabet.dk/Files/Files/Hedeselskabet/DK/Resultater/%C3%85rsrapport/2025/Hedeselskabets%20a%CC%8Arsrapport%202025.pdf) | `HEDE.pdf` | 10 | Five-year highlights, 2025 | 20 |
| [Medios](https://medios.group/fileadmin/IR_Download/Hauptversammlung/2026/03-Medios_GB_2025_DE_gesch%C3%BCtzt.pdf) | `MEDIOS.pdf` | 21 | Share statistics, 2025 | 14 |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. These steps run offline once the PDFs are available.

```sh
python3.13 -IBS Tests/PublicFilings/international45/rebuild.py \
  --sources dist/international45-reports --work dist/international45-test
python3.13 -IBS Tests/PublicFilings/international45/test_international45.py \
  --work dist/international45-test
(cd dist/international45-test && shasum -a 256 -c LOCK.sha256)
```

Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `14be1f9e653ed07552b904be10970254a17b56f9528d258f2a85fb2428a75be9`. Poppler may warn about font weights. The rebuild checks all source, crop, grid, and output hashes.

## Validation

- We inspected every crop. PyMuPDF 1.26.5 agreed with Poppler on all 715 populated cells after normalizing Unicode and spacing. Both extractions used the same manually selected grid boundaries
- `printedCells` retains source punctuation. The [converter](rebuild.py) extends the [prior recipe](../international43/rebuild.py) to handle accounting parentheses. In `cells`, both `(4,3) %` and `(4,3 %)` become `-4.3%`. The [checks](test_international45.py) verify all amounts and percentage scales independently
- Of 70 selected subtotals, 54 matched exactly and 16 differed by one unit in the last displayed digit. We kept figures as printed, including a separate inconsistency in Fasadgruppen's first column, where a 5,0 adjustment leaves the displayed result unchanged at -24,5
- No prior source URL or digest matched. Across 5,877 archived references, we found no duplicate case name, image, normalized grid, or overlap meeting the [prior amount-pair threshold](../filings37/README.md)
