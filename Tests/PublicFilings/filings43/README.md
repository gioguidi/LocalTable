# Public annual reports, collection 43

The [30 excerpts](financial-test.json) come from 30 new issuer reports. They contain **456 numeric targets in 181 rows**, including 96 negatives, eight percentages, and two zeros. The 19 printed dashes remain separate from zeros. Twelve tables have two years of data and 18 have three.

Use these results for digital financial tables with regular US-style columns. Source availability and the need for readable native PDF text limit generalization to photographed and scanned pages.

## Rebuild

Save the linked 2024 annual reports under `dist/filings43-reports/` using the filenames below. CompaniesMarketCap hosts the copies. Some index tickers have changed since publication, so the issuer names below follow the reports. PDF page numbers include covers.

| Report | Local file | Page | Numeric targets |
| --- | --- | ---: | ---: |
| [Benchmark Electronics](https://companiesmarketcap.com/annual-reports/7900.ar.en.2024.pdf) | `BHE.pdf` | 63 | 8 |
| [SEI Investments](https://companiesmarketcap.com/annual-reports/1222.ar.en.2024.pdf) | `SEIC.pdf` | 85 | 9 |
| [Knight-Swift Transportation](https://companiesmarketcap.com/annual-reports/7322.ar.en.2024.pdf) | `KNX.pdf` | 186 | 7 |
| [Owens Corning](https://companiesmarketcap.com/annual-reports/7094.ar.en.2024.pdf) | `OC.pdf` | 107 | 18 |
| [Aehr Test Systems](https://companiesmarketcap.com/annual-reports/2729.ar.en.2024.pdf) | `AEHR.pdf` | 58 | 9 |
| [Flowserve](https://companiesmarketcap.com/annual-reports/480.ar.en.2024.pdf) | `FLS.pdf` | 99 | 12 |
| [MicroStrategy](https://companiesmarketcap.com/annual-reports/1741.ar.en.2024.pdf) | `MSTR.pdf` | 109 | 24 |
| [Huntington Bancshares](https://companiesmarketcap.com/annual-reports/242.ar.en.2024.pdf) | `HBAN.pdf` | 10 | 27 |
| [Getty Realty](https://companiesmarketcap.com/annual-reports/3185.ar.en.2024.pdf) | `GTY.pdf` | 63 | 10 |
| [Lamar Advertising](https://companiesmarketcap.com/annual-reports/1924.ar.en.2024.pdf) | `LAMR.pdf` | 94 | 29 |
| [H&R Block](https://companiesmarketcap.com/annual-reports/227.ar.en.2024.pdf) | `HRB.pdf` | 37 | 10 |
| [Sunrun](https://companiesmarketcap.com/annual-reports/1059.ar.en.2024.pdf) | `RUN.pdf` | 118 | 20 |
| [Republic Bancorp](https://companiesmarketcap.com/annual-reports/1314.ar.en.2024.pdf) | `RBCAA.pdf` | 141 | 9 |
| [WEX](https://companiesmarketcap.com/annual-reports/642.ar.en.2024.pdf) | `WEX.pdf` | 133 | 8 |
| [BJ's Restaurants](https://companiesmarketcap.com/annual-reports/6530.ar.en.2024.pdf) | `BJRI.pdf` | 57 | 20 |
| [Vertex](https://companiesmarketcap.com/annual-reports/52260.ar.en.2024.pdf) | `VERX.pdf` | 88 | 15 |
| [Macy's](https://companiesmarketcap.com/annual-reports/498.ar.en.2024.pdf) | `M.pdf` | 66 | 15 |
| [Central Securities](https://companiesmarketcap.com/annual-reports/3502.ar.en.2024.pdf) | `CET.pdf` | 5 | 6 |
| [Cabot Corporation](https://companiesmarketcap.com/annual-reports/3039.ar.en.2024.pdf) | `CBT.pdf` | 86 | 12 |
| [Kontoor Brands](https://companiesmarketcap.com/annual-reports/7317.ar.en.2024.pdf) | `KTB.pdf` | 81 | 12 |
| [IBM](https://companiesmarketcap.com/annual-reports/48.ar.en.2024.pdf) | `IBM.pdf` | 83 | 18 |
| [Baldwin Insurance Group](https://companiesmarketcap.com/annual-reports/94954.ar.en.2024.pdf) | `BWIN.pdf` | 117 | 29 |
| [American Homes 4 Rent](https://companiesmarketcap.com/annual-reports/2946.ar.en.2024.pdf) | `AMH.pdf` | 91 | 14 |
| [TowneBank](https://companiesmarketcap.com/annual-reports/928.ar.en.2024.pdf) | `TOWN.pdf` | 48 | 24 |
| [Ondas Holdings](https://companiesmarketcap.com/annual-reports/36951.ar.en.2024.pdf) | `ONDS.pdf` | 79 | 6 |
| [Taboola.com](https://companiesmarketcap.com/annual-reports/72149.ar.en.2024.pdf) | `TBLA.pdf` | 105 | 11 |
| [Daily Journal](https://companiesmarketcap.com/annual-reports/2383.ar.en.2024.pdf) | `DJCO.pdf` | 41 | 20 |
| [Global Medical REIT](https://companiesmarketcap.com/annual-reports/3192.ar.en.2024.pdf) | `XRN.pdf` | 83 | 12 |
| [Gannett](https://companiesmarketcap.com/annual-reports/140570.ar.en.2024.pdf) | `TDAY.pdf` | 100 | 15 |
| [GoodRx](https://companiesmarketcap.com/annual-reports/52103.ar.en.2024.pdf) | `GDRX.pdf` | 87 | 27 |

Run from the repository root with a fresh output directory. We used Python 3.13.18 and Poppler 26.12.0. The offline unit tests need only Python.

```sh
python3.13 -IBS Tests/PublicFilings/filings43/test_filings43.py
python3.13 -IBS Tests/PublicFilings/filings43/rebuild.py \
  --sources dist/filings43-reports --work dist/filings43-test
(cd dist/filings43-test && shasum -a 256 -c LOCK.sha256)
```

The [shared extractor](../filings23/rebuild.py) checks every PDF, crop, grid, and output index. Poppler may report PDF structure warnings for HRB and RBCAA. Both builds matched byte for byte, including those two crops. The SHA-256 of `LOCK.sha256` is `62498ed8567c96133a7e44d8f194aaf846b731582e0b613d8136f98bb7253e24`. PDF revisions, fonts, and renderer versions can affect hashes.

## Selection and validation

We screened the 94 remaining candidates from [collection 42](../filings42/README.md#selection-and-validation). We then checked the first 160 of 493 additional candidates from pages 19–23 of the [US index](https://companiesmarketcap.com/usa/largest-companies-in-the-usa-by-market-cap/?page=19), excluding earlier issuer and report IDs. We sorted each pool by SHA-256 of `LocalTable filings43/TICKER`. Download limits for the three batches were 90 seconds and 21 MB, 35 seconds and 8 MB, and 85 seconds and 6.5 MB. Through candidate 187, we obtained 37 PDFs and accepted the first 30 with an eligible table.

<details>
<summary>Screened tickers in order, with the final 67 after the cutoff</summary>

ALB, COO, EQPT, PRVA, STGW, EPRT, A, BHE, SIGI, AMKR, LH, SEIC, ALHC, KNX, IOND, MAZE, OC, AEHR, WOR, UWMC, ACM, INVA, OSIS, FLS, SLG, HNI, MSTR, GFS, CTS, BKD, MUSA, SCHW, UDR, UMH, IIPR, HBAN, GTY, RDN, LAMR, HRB, UNF, LDOS, ENS, CDP, ZBIO, RMBS, LAD, RKLB, KMPR, PD, HALO, AAOI, RDDT, AGYS, RRC, RUN, OCFC, SFBS, ENOV, TXNM, PB, GBCI, BMRN, DNLI, AXTA, FCPT, LB, ESI, RBCAA, DKL, WEX, NMRK, AVAH, BJRI, VERX, M, CET, BC, CTSH, IBRX, CBT, DUOL, KTB, IBM, PLPC, CTOS, BWIN, CLOV, RYZ, CRUS, AMH, TOWN, RXO, ONDS

INR, MCBS, GPRE, VISN, CURLF, FPH, JBI, CCS, WRLD, MBWM, NAVI, ABUS, KOP, BDN, WBTN, ACIC, FMC, SMBC, PROK, YSWY, TRIP, GTN, INBX, IIIV, MYGN, CTBI, OLMA, DLX, CWH, NMFC, PUBM, CSV, CIM, CEVA, MDXG, VEL, TNDM, DSGN, GDOT, NABL, UNIT, BBDC, PGC, PSTL, SMP, APEI, LYEL, AURA, ROOT, LADR, RH, LXU, GMRS, EVER, TBLA, SFST, KURA, BFST, SWRD, EQBK, NXDR, FBRT, DNUT, ROCK, RCEL, KRNY, EPC, VHI, OCSL, FVR, UVSP, PFIS, EVC, AMBQ, JCAP, MLYS, IAUX, NRGV, BFS, AVO

PSEC, FMBH, MLR, SMC, ARDX, CFFN, DJCO, XRN, COUR, XPEL, VTS, TDAY, GDRX

TRNS, NKTR, THFF, ASBH, LPTH, MLKN, WGO, DCTH, MPB, ORIC, TKNO, CCBG, NSSC, AI, CBIO, PZZA, SGHT, SCSC, GSBC, SGMT, EOSE, AMTB, PRTH, RPC, ELMT, MITK, UTL, OSBC, CBLL, FTK, OOMA, MSEX, ASTE, GIII, AORT, GTM, ANGX, KODK, AKTS, BOW, NRC, IBCP, WLKP, SHBI, ALEC, HPK, HTLD, HIFS, DJT, MMI, MBC, SAFE, LGIH, PACB, CBAN, NVCT, IRMD, CVLG, SIBN, NMAX, MATV, ANGO, SHEN, WHK, GHM, ANDG, UMAC

</details>

Within each report, we ranked eligible excerpts by SHA-256 of `LocalTable filings43/TICKER/PAGE/START` using the one-based PDF page and zero-based year line. We required one label column, two or three consecutive years ending in 2024, three to ten populated rows, five or more amounts, and a dollar sign. IBM’s first candidate had a separate notes column. Cabot’s first candidate failed the earlier amount-pair exclusion. Both use the next qualifying excerpt.

The [heading annotations](../filings40/README.md#heading-and-section-annotations) use zero-based positions. CET repeats its date above each column. `periodCell` points to the first. RBCAA combines scale and date in one cell. Titles, units outside the crop, and later rows may be omitted. Repeated labels such as TowneBank’s tax effects can remain ambiguous under the [association score](../ASSOCIATION.md).

We checked for duplicates within this set and against 5,447 archived images and 5,406 distinct reference grids. No accepted case repeated a name, image hash, or normalized grid. We also rejected tables sharing at least two pairs of absolute nonzero amounts in the first two years when the overlap reached 40% of the smaller set.

We visually checked all 30 crops and compared two Poppler extraction modes. PyMuPDF 1.26.5 independently matched all 794 populated physical entries by character position after normalizing Unicode, spacing, and decorative leaders. Joining wrapped labels left 789 populated reference cells. No recognition results informed preparation.

Of 61 checks of fully numeric sums in 20 reports, 60 reconciled exactly. On IBM’s page 83, the 2022 amounts sum to 8,727 while the report prints 8,728. The one-unit gap is consistent with rounding. The reference keeps the printed 8,728.
