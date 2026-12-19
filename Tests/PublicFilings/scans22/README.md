# Paper scans for LocalTable 2.2

These are excerpts of actual printed pages. The main set has 60 tables from 20 companies. A separate railway set adds 15 tables from five more companies, including historical notation for cents. Another three tables from a single Federal Reserve publication test printed minus signs in dense grids. A final independent set adds 40 tables from 20 other issuers.

| Group | Reports | Tables | Amounts | Negative amounts |
| --- | ---: | ---: | ---: | ---: |
| [paper-dev](paper-dev.json) | 8 | 24 | 165 | 0 |
| [paper-held](paper-held.json) | 12 | 36 | 233 | 0 |
| [rail-dev](rail-dev.json) | 2 | 6 | 47 | 0 |
| [rail-held](rail-held.json) | 3 | 9 | 76 | 0 |
| [signed-held](signed-held.json) | 1 | 3 | 248 | 5 |
| [paper-final](paper-final.json) | 20 | 40 | 287 | 0 |

Report each group separately. The historical sample emphasizes US financial statements, dot leaders, wrapped labels, and detail and total columns. The company statements span 1897–1930. Their excerpts contain deductions, decrease columns, and typographic conventions but no explicit negative signs. The three signed tables share one source and contain nearly half as many amounts as the first 75 company tables together. A pooled score would overweight that layout.

## Rebuild locally

Install Python 3.13 and Poppler (reference version 26.12.0 on macOS). Run from the repository root. The first command checks the references without PDFs. For the second, save the listed PDFs for one group in `dist/scans22-reports` using the linked filenames below and choose a new work folder.

```sh
python3.13 -IBS Tests/PublicFilings/scans22/test_scans.py
python3.13 -IBS Tests/PublicFilings/archival/rebuild.py --set paper-dev \
  --sources dist/scans22-reports --work dist/paper-dev
```

The [shared script](../archival/rebuild.py) checks SHA-256 for the local PDFs, transcription, and rendered crops. It writes `images/`, `images.json`, and `references.json` only after verification. Poppler can report PDF syntax warnings on some archived reports. Each produced repeatable PNGs with the recorded version. Keep the original PDFs unchanged. A hash mismatch stops the rebuild.

To score a staged reader, follow the [benchmark setup](../independent/README.md#rebuild-and-run) and add `--run` to a fresh rebuild. Keep the held groups unopened by the reader until the candidate is frozen. Changes informed by those results need fresh sources for the next independent comparison.

## Selection and transcription

The [selection rule](protocol.md) and [candidate list](order.txt) were fixed before transcription. The divider separates companies from the railway group. Each list entry is an Internet Archive collection prefix followed by `annualreports`. Indices start at zero and count the divider. Each block of five eligible issuers assigns the first and fourth to development. All three excerpts from a report stay together. For cross-set analysis, count historical AT&T and the modern [US filing](../filings22/us-held.json) together. Both are held out.

- City Stores, Marshall Field, Northern Ohio Telephone, and Central Railroad of New Jersey had no matching edition. Baltimore and Ohio exceeded the file limit
- Baldwin Piano, Baker Raulang, Crompton & Knowles, and Mercantile Stores lacked separate eligible tables. Baldwin Locomotive required rotation. Nash uses the company's own 1929 annual report in place of the same-year research volume
- Central of Georgia's rotated statement is replaced by comparative property and earnings schedules alongside its income account
- The [signed supplement](signed-protocol.md) was chosen separately after the absence of printed signs became apparent. It uses the January 1970 Federal Reserve Bulletin, PDF pages 120, 122, and 126. Pages 121 and 123 exceeded 12 columns. The first two excerpts have periods on the right. The last has two matching subgrids side by side

Crops use 1-based PDF pages and `[x, y, width, height]` in pixels from the upper left at 160 dpi. There is no added noise or enhancement. Reference grids were transcribed visually and checked against the original scans before recognition. The [offline tests](test_scans.py) verify group assignments, non-overlap, counts, company subtotals, comparative changes, and reserve arithmetic. Rounded Fed totals can differ by up to two printed units in these checks. The [scorer](../independent.py) always uses the figures as printed.

Wrapped text stays in one cell. Spanning headers start in their first cell. Rules, dot leaders, and line-break hyphenation are decoration. Amounts omit detached footnote marks. On the Boston and Maine and Central of Georgia pages, a space separates dollar and cent fields. References use the corresponding decimal point. Hart Schaffner & Marx prints `4,396,086,97`, retained as text. Bethlehem's amounts ending in `Inc.` also remain text. The Belt Railway income statement keeps its separate increase/decrease letters.

## Final validation after a revision

The [final rule](final-protocol.md) and [new issuer order](final-order.txt) were fixed separately for a fresh comparison after revising the candidate. All 20 issuers are held out. Evaluate this group independently of any tables used to choose the revision. The 40 crops share 20 sources, so use issuer-level comparisons. Several years and issuers have very similar typography.

- G. C. Murphy's pages required rotation. Lake Shore & Michigan Southern's sideways balance sheet was replaced with upright capital and earnings schedules. The remaining 38 crops show assets or liabilities
- The cutoff refers to publication, and archive filenames sometimes differ from dates on the scans. Packard's file labeled 1929 contains later statements, and its 1929a file is a research report. The file labeled 1928 contains the company's October 1929 report. United Stores uses the report for June 1930 since the annual report is dated 1931
- Bond Stores' current liabilities and Lake Shore's capital schedule each end after three rows. Bond Stores omits the first thousands separator on two figures. Their reference values restore standard grouping without changing digits. Lake Shore prints a space before cents
- Bessemer and First National use asterisks to indicate decreases. The eight marked cells stay as printed text. Arithmetic checks verify the direction of each change. Share counts printed with units also remain text

## Source PDFs

Click a filename to open the original. The links below use the filenames expected by the rebuild command.

| Group | Local filename | PDF pages |
| --- | --- | --- |
| paper-dev | [americanmultigraph1929.pdf](https://archive.org/download/americanmultigraphcoannualreports/americanmultigraph1929.pdf) | 8, 8, 7 |
| paper-dev | [babcockandwilcox1929.pdf](https://archive.org/download/babcockandwilcoxannualreports/babcockandwilcox1929.pdf) | 10, 11, 12 |
| paper-dev | [bethlehemsteel1929.pdf](https://archive.org/download/bethlehemsteelcompanyannualreports/bethlehemsteel1929.pdf) | 16, 17, 18 |
| paper-dev | [fisherbodyohio1926.pdf](https://archive.org/download/fisherbodycorporationannualreports/fisherbodyohio1926.pdf) | 5, 5, 7 |
| paper-dev | [internationalshoe1929.pdf](https://archive.org/download/internationalshoeintercofurniturebrandsannualreports/internationalshoe1929.pdf) | 6, 7, 8 |
| paper-dev | [kresge1929.pdf](https://archive.org/download/kresgekmartannualreports/kresge1929.pdf) | 5, 6, 7 |
| paper-dev | [nationalbiscuit1929.pdf](https://archive.org/download/nationalbiscuitcompanynabiscoannualreports/nationalbiscuit1929.pdf) | 4, 5, 6 |
| paper-dev | [newyorkdock1929.pdf](https://archive.org/download/newyorkdockcompanyannualreports/newyorkdock1929.pdf) | 16, 17, 18 |
| paper-held | [americanlocomotive1929.pdf](https://archive.org/download/americanlocomotivecompanyannualreports/americanlocomotive1929.pdf) | 16, 17, 12 |
| paper-held | [att1929.pdf](https://archive.org/download/americantelephoneandtelegraphannualreports/att1929.pdf) | 22, 23, 24 |
| paper-held | [americanstores1929.pdf](https://archive.org/download/americanstoresacmeannualreports/americanstores1929.pdf) | 3, 3, 4 |
| paper-held | [bostonelevatedrailway1929.pdf](https://archive.org/download/bostonelevatedrailwayannualreports/bostonelevatedrailway1929.pdf) | 18, 19, 22 |
| paper-held | [cincinnatisuburbanbell1929.pdf](https://archive.org/download/cincinnatisuburbanbellannualreports/cincinnatisuburbanbell1929.pdf) | 12, 12, 13 |
| paper-held | [hartschaffnermarx1929.pdf](https://archive.org/download/hartschaffnermarxhartmarxannualreports/hartschaffnermarx1929.pdf) | 4, 5, 6 |
| paper-held | [jeweltea1929b.pdf](https://archive.org/download/jewelteacoannualreports/jeweltea1929b.pdf) | 16, 17, 18 |
| paper-held | [jjnewberry1929.pdf](https://archive.org/download/jjnewberrycoannualreports/jjnewberry1929.pdf) | 5, 4, 5 |
| paper-held | [nashmotors1929.pdf](https://archive.org/download/nashmotorscompanyannualreports/nashmotors1929.pdf) | 2, 2, 3 |
| paper-held | [nationaldairy1929.pdf](https://archive.org/download/nationaldairykraftcounitedrexalldrugdartannualreports/nationaldairy1929.pdf) | 6, 7, 8 |
| paper-held | [nationaltea1928.pdf](https://archive.org/download/nationalteacoannualreports/nationaltea1928.pdf) | 3, 3, 4 |
| paper-held | [northernohiopower1928.pdf](https://archive.org/download/northernohiotractionpowerlightannualreports/northernohiopower1928.pdf) | 14, 15, 16 |
| rail-dev | [bostonandmaine1929.pdf](https://archive.org/download/bostonandmainerailroadannualreports/bostonandmaine1929.pdf) | 12, 13, 14 |
| rail-dev | [carolinaclinchfieldohio1929.pdf](https://archive.org/download/carolinaclinchfieldohiorailroadannualreports/carolinaclinchfieldohio1929.pdf) | 10, 10, 9 |
| rail-held | [centralgeorgiarailway1897.pdf](https://archive.org/download/centralofgeorgiarailwaycompanyannualreports/centralgeorgiarailway1897.pdf) | 14, 15, 13 |
| rail-held | [chicagoburlingtonquincy1922.pdf](https://archive.org/download/chicagoburlingtonquincyrailroadannualreports/chicagoburlingtonquincy1922.pdf) | 32, 33, 34 |
| rail-held | [beltrailway1921.pdf](https://archive.org/download/beltrailwaycompanyofchicagoannualreports/beltrailway1921.pdf) | 10, 11, 5 |
| signed-held | [frb011970.pdf](https://fraser.stlouisfed.org/files/docs/publications/FRB/1970s/frb_011970.pdf) | 120, 122, 126 |
| paper-final | [packardmotorcar1928.pdf](https://archive.org/download/packardmotorcarannualreports/packardmotorcar1928.pdf) | 6, 7 |
| paper-final | [peerlessmotor1929.pdf](https://archive.org/download/peerlesscorporationannualreports/peerlessmotor1929.pdf) | 5, 5 |
| paper-final | [quakeroats1929.pdf](https://archive.org/download/quakeroatscompanyannualreports/quakeroats1929.pdf) | 6, 7 |
| paper-final | [rjreynolds1929.pdf](https://archive.org/download/rjreynoldstobaccoannualreports/rjreynolds1929.pdf) | 3, 3 |
| paper-final | [wtgrant1929.pdf](https://archive.org/download/wtgrantcoannualreports/wtgrant1929.pdf) | 11, 11 |
| paper-final | [bondstores1928.pdf](https://archive.org/download/bondstoresincannualreports/bondstores1928.pdf) | 1, 1 |
| paper-final | [apexelectric1928.pdf](https://archive.org/download/apexelectricalmanufacturingcoannualreports/apexelectric1928.pdf) | 3, 3 |
| paper-final | [aviationcorp1929.pdf](https://archive.org/download/aviationcorporationannualreports/aviationcorp1929.pdf) | 4, 5 |
| paper-final | [bankersguarantee1926.pdf](https://archive.org/download/bankersguaranteetitleandtrustannualreports/bankersguarantee1926.pdf) | 2, 3 |
| paper-final | [broadview1926.pdf](https://archive.org/download/broadviewfinancialannualreports/broadview1926.pdf) | 2, 2 |
| paper-final | [cca1929.pdf](https://archive.org/download/MARCORMWCCAannualreports/cca1929.pdf) | 7, 8 |
| paper-final | [mississippicentral1929.pdf](https://archive.org/download/mississippicentralrailroadannualreports/mississippicentral1929.pdf) | 12, 12 |
| paper-final | [bessemerlakeerie1929.pdf](https://archive.org/download/bessemerlakeerierailroadannualreports/bessemerlakeerie1929.pdf) | 6, 7 |
| paper-final | [lakeshoremichigansouthern1903.pdf](https://archive.org/download/lakeshoremichigansouthernrailroadannualreports/lakeshoremichigansouthern1903.pdf) | 8, 16 |
| paper-final | [economygrocery1929.pdf](https://archive.org/download/economygrocerystopandshopannualreports/economygrocery1929.pdf) | 5, 5 |
| paper-final | [firstnational1929.pdf](https://archive.org/download/firstnationalstoresannualreports/firstnational1929.pdf) | 12, 13 |
| paper-final | [interstatestores1929.pdf](https://archive.org/download/interstatestorestoysrusannualreports/interstatestores1929.pdf) | 3, 3 |
| paper-final | [grandunion1929.pdf](https://archive.org/download/jonesbrothersgrandunionteaannualreports/grandunion1929.pdf) | 4, 5 |
| paper-final | [rhmacy1929.pdf](https://archive.org/download/macysfederatedalliedmayannualreports/rhmacy1929.pdf) | 6, 7 |
| paper-final | [unitedstores1930q2.pdf](https://archive.org/download/mccroryrapidamericanannualreports/unitedstores1930q2.pdf) | 4, 5 |
