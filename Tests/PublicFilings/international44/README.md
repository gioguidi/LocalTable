# Decimal-comma stress test, collection 44

The [30 excerpts](international-test.json) contain **702 numeric targets in 195 populated body rows**, drawn from 30 public PDFs and 23 publishers or reporting entities. We selected one excerpt per document before running any recognition. Each includes at least one decimal comma.

| Printed feature | Count |
| --- | ---: |
| Decimal comma | 599 |
| Grouped thousands | 141 |
| Both thousands grouping and a decimal comma | 58 |
| Negative value | 95 |
| Explicit plus sign | 49 |
| Explicit percent sign | 53 |
| Zero | 7 |

Counts overlap. Spaces group 88 numbers and dots group 53. One of the seven zeros is printed as `−0,0` and scores as zero.

## What this measures

We selected corporate reports, earnings releases, central bank publications, and government statistics with legible embedded text. The sample covers French and German (seven excerpts each), Italian (five), Spanish (four), Danish, Finnish, and Swedish (two each), and Portuguese (one). It includes two to eight amount columns, split signs, grouped headings, short and long decimals, colored backgrounds, and units printed outside the amounts.

Report this group separately. These are digital PDF crops at 144 dpi. The selection favors tables with clearly readable numeric cells, sometimes only part of a statement. Some publishers recur, including four reports from INE Spain and three from Statistics Austria. Documents differ from collection 43, but publishers and styles can overlap. Scores cannot establish general accuracy for other languages, physical scans, or camera photos.

## Rebuild

Save the linked PDFs under `dist/international44-reports/` with the listed filenames. Page numbers include covers. The [manifest](international-test.json) pins file hashes, PDF coordinates, and output hashes. Only the recipe and public metadata are tracked.

| Publisher or entity | File | Page | Table | Targets |
| --- | --- | ---: | --- | ---: |
| [INE Spain](https://www.ine.es/dyngs/Prensa/IAT2023.pdf) | `INEHT.pdf` | 3 | High-tech output, 2023 | 33 |
| [Istat](https://www.istat.it/wp-content/uploads/2025/09/Conti-economici-nazionali-Anni-2023-2024.pdf) | `ISTATNA.pdf` | 6 | Public accounts, 2021–24 | 32 |
| [Altarea](https://www.altarea.com/wp-content/uploads/publications-financieres/1740501900-ALTAREA%20Resultats%20annuels%202024%20Communique%20et%20rapport%20d%20activite%2025022025.pdf) | `ALTAREA.pdf` | 38 | Consolidated assets, 2024 | 24 |
| [Econocom](https://www.exaprobe.com/ecmedia/news/cp-econocom-ra-2024_fr.pdf) | `ECONOCOM.pdf` | 5 | Income statement, 2024 | 22 |
| [Statistics Finland](https://stat.fi/til/tyti/2021/12/tyti_2021_12_2022-01-25_fi.pdf) | `FITY.pdf` | 14 | Employment contracts, December 2021 | 21 |
| [Statistics Austria](https://www.statistik.at/fileadmin/announcement/2026/03/20260330KonjunkturDezember2025.pdf) | `ATIND.pdf` | 2 | Industry sales, December 2025 | 12 |
| [Österreichische Post](https://assets.post.at/-/media/Dokumente/De/Investor-Relations/Geschaefts--und-Nachhaltigkeitsberichte/Jahresfinanzbericht-Oesterreichische-Post-AG-2024.pdf?rev=3cb7601e-c428-4945-a0c0-35c9854e98c5) | `ATPOST.pdf` | 325 | Cash flow, 2024 | 33 |
| [INE Spain](https://ine.es/dyngs/Prensa/CNA2024.pdf) | `INEGDP.pdf` | 6 | National accounts revisions | 26 |
| [SOL Group](https://www.solgroup.com/it/comunicatostampabilancio2024italianoconallegati.pdf) | `SOLS.pdf` | 3 | Consolidated revenue, 2024 | 20 |
| [A1 Telekom Austria](https://a1.com/wp-content/uploads/sites/6/2024/07/Halbjahresfinanzbericht-2024.pdf) | `A1AT.pdf` | 10 | Interim revenue, 2024 | 24 |
| [Planisware](https://fr.planisware.com/sites/default/files/2025-02/Planisware%20-%20Re%CC%81sultats%20annuels%202024%20-%20CP.pdf) | `PLANIS.pdf` | 8 | Adjusted free cash flow, 2024 | 10 |
| [Cremonini](https://www.cremonini.com/wp-content/uploads/2025/07/Bilancio-annuale-2024.pdf) | `CREMO.pdf` | 119 | Exchange rates, 2024 | 32 |
| [Banque de France](https://www.banque-france.fr/index.php/system/files/2025-07/ER-2024_Rapport.pdf) | `BDF.pdf` | 16 | Household investments, 2024 | 24 |
| [VINCI](https://www.vinci.com/sites/default/files/medias/communiques/file/2025-02/2024-vinci-resultats-annuels.pdf) | `VINCI.pdf` | 22 | Airport traffic, 2024 | 24 |
| [Klarsen](https://www.klarsen.com/wp-content/uploads/2025/04/alkla-communique-du-24-AVRIL-2025.pdf) | `KLARSEN.pdf` | 1 | Consolidated data, 2024 | 21 |
| [Statistics Austria](https://www.statistik.at/fileadmin/announcement/2025/01/20250131AnkuenfteNaechtigungenDez2024.pdf) | `ATTOUR.pdf` | 3 | Overnight stays, 2024 | 24 |
| [Insee](https://www.insee.fr/fr/statistiques/fichier/9166324/IA127.pdf) | `INSEE.pdf` | 8 | Investment rates by firm size | 28 |
| [INE Spain](https://www.ine.es/dyngs/Prensa/EEPG2023.pdf) | `INEAFF.pdf` | 4 | Foreign affiliates, 2023 | 24 |
| [Istat](https://www.istat.it/wp-content/uploads/2025/03/NotaInformativa_PPI_PPC_10_marzo_2025-1.pdf) | `ISTATPI.pdf` | 6 | Industrial producer price weights | 30 |
| [Statistical Office of Saxony](https://www.statistik.sachsen.de/download/presse-2025/mi_statistik-sachsen-038-2025_bruttoinlandsprodukt-2024.pdf) | `SAXGDP.pdf` | 3 | Regional GDP, 2024 | 25 |
| [Statistics Austria](https://www.statistik.at/fileadmin/announcement/2025/03/20250307Aussenhandel2024.pdf) | `ATTRADE.pdf` | 3 | Monthly trade, 2024 | 25 |
| [Statistik Nord](https://www.statistik-nord.de/fileadmin/Dokumente/G_IV_1-m_26-04_SH.pdf) | `SHTOUR.pdf` | 10 | Tourism by municipality type, April 2026 | 24 |
| [Statistics Finland](https://www.stat.fi/til/khi/2021/12/khi_2021_12_2022-01-14_fi.pdf) | `FICPI.pdf` | 4 | Consumer prices, December 2021 | 18 |
| [Statistics Sweden](https://www.scb.se/contentassets/9b5c97d4ae9a4b6fa28141d97000f8bc/nv0117_2023a01_br_x105br2502.pdf) | `SCB.pdf` | 38 | Civil society, 2023 | 30 |
| [Swedish National Institute of Economic Research](https://www.konj.se/media/xshhzjte/konjunkturlaget-mars-2023.pdf) | `KONJ.pdf` | 55 | Consumer price outlook, March 2023 | 32 |
| [INE Spain](https://www.ine.es/dyngs/Prensa/ETCL4T24.pdf) | `INEPAY.pdf` | 3 | Labor costs, fourth quarter of 2024 | 18 |
| [Danish Ministry of Economic Affairs](https://www.nationalbanken.dk/media/w0mkz4qh/oekonomisk-redegoerelse-august-2023-webtilgaengelig.pdf) | `DKMIN.pdf` | 210 | Interest rate outlook, August 2023 | 30 |
| [Danmarks Nationalbank](https://www.nationalbanken.dk/media/rsdd5dyu/aarsrapport-2024.pdf) | `DKBANK.pdf` | 22 | Annual results, 2024 | 16 |
| [Jerónimo Martins](https://reports.jeronimomartins.com/relatorio-contas/2024/_assets/downloads/fs-financial-statements-jeronimomartins-rc24.pdf) | `JMART.pdf` | 12 | Exchange rates, 2024 | 8 |
| [CIR](https://media.cirgroup.it/wp-content/uploads/2025/04/Fascicolo-Bilancio-CIR-2024.pdf) | `CIRSPA.pdf` | 18 | Group results, 2024 | 12 |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. The commands below work offline with local source PDFs. Run the tests without `--work` to check the metadata without rebuilding.

```sh
python3.13 -IBS Tests/PublicFilings/international44/rebuild.py \
  --sources dist/international44-reports --work dist/international44-test
python3.13 -IBS Tests/PublicFilings/international44/test_international44.py \
  --work dist/international44-test
(cd dist/international44-test && shasum -a 256 -c LOCK.sha256)
```

Two builds matched byte for byte. The SHA-256 of `LOCK.sha256` is `3004f0d94ef158f5a6051df37f60b0dae0031f0f75fc3f860c263e40785bc665`. Source or renderer changes can break reproducibility.

## Validation

- The [shared extractor](../international43/rebuild.py) places native PDF words into manually chosen rows and columns. We inspected every crop. A separate PyMuPDF 1.26.5 text extraction agreed on all 1,104 populated cells after normalizing Unicode and spacing and applying the same grid boundaries. This checks transcription. The grid boundaries still rely on visual judgment
- An independent visual review of sorted positions 1, 11, 20, and 30 confirmed all 110 numeric targets and their header and label placement
- `printedCells` retains source punctuation. Both readers use `cells` for scoring. The converter changes only numeric body notation (e.g., `4.580,6700` becomes `4,580.6700`). Labels and headings remain text. Only explicit percent signs in body cells produce fractional values
- The [checks](test_international44.py) compare all 702 numeric targets against a separate decimal conversion. Of 61 selected totals and differences, 45 reconcile exactly and 16 differ by one unit in the last displayed digit. All printed numbers are preserved
- We found no prior document URL or digest match. We also screened for duplicate names, image hashes, normalized grids, and overlapping pairs of nonzero magnitudes in the first two amount columns among 5,577 archived references. No pair overlap reached [the earlier threshold](../filings37/README.md) of 40% of the smaller set and at least two pairs
