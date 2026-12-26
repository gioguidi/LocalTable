# Business textbook replication, collection 30

The [replication set](textbook.json) contains **30 public table excerpts with 498 numeric targets**. We deliberately sought quantities, prices, and cash flows with comma grouping. Twenty-seven tables have a grouped value, and 17 show dollar signs on amounts. The 309 grouped targets include 105 with a dollar sign and two percentages. There are 174 dollar amounts, 74 negative values, and 25 percentages in the full set. These categories overlap.

| Source PDF | Tables | Numeric targets | With commas |
| --- | ---: | ---: | ---: |
| [Operations Management](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/2473/1/Operations-Management-1762261500.pdf) (`ops.pdf`) | 10 | 107 | 43 |
| [Sales Leadership Management](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/1880/1/Sales-Leadership-Management-1689794971._print.pdf) (`sale.pdf`) | 4 | 84 | 61 |
| [Fundamentals of Business: Canadian Edition](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/504/16/Fundamentals-of-Business-Canadian-Edition-1565098089%20%283%29.pdf) (`funda.pdf`) | 3 | 28 | 9 |
| [Project Management](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/299/9/Project-Management-1600365270.pdf) (`pro.pdf`) | 1 | 6 | 6 |
| [Financial Empowerment, second edition](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/2354/3/Financial-Empowerment-2nd-Edition-1740188281._print.pdf) (`empower.pdf`) | 9 | 210 | 136 |
| [Money Smart for Small Business, Module 10](https://www.fdic.gov/consumer-resource-center/mssb-m10-pg.pdf) (`fdic.pdf`) | 2 | 56 | 48 |
| [Building a Sustainable Business](https://www.uvm.edu/extension/newfarmerproject/resources/sites/default/files/resource-files/Building_a_Sustainable_Business_%20Guide_for_Farms_and_Rural_Businesses.pdf) (`rural.pdf`) | 1 | 7 | 6 |

## Scope and limits

This follow-up uses seven titles absent from the primary set and earlier collections. Five Canadian textbooks contribute 27 tables. Two US educational guides contribute the other three. The excerpts include published examples, exercises, and historical data. Many examples use hypothetical transactions. There is one crop per selected page. Nine grids include wrapped text, three have section labels, and one has two header tiers.

Keep these results separate from the [primary sample](../textbooks29/). The selection favors a specific numeric format. One personal finance book supplies 210 targets, and some examples within a book share layouts or scenarios. Treat the book, table, and cell counts separately. Clean PDF crops say little about handheld photos, paper scans, or the mix of tables people encounter in practice. No recognition results informed selection or transcription. Freeze the reader and [scorer](../independent.py) before testing. Once results influence changes, use this set for regression checks.

## Verification

We visually checked all 30 crops and mapped the published words to cells. Poppler and macOS PDFKit agreed on all 811 filled cells after normalizing whitespace and typography. We verified word coverage and full-crop character counts. Both libraries use the same PDF text layer, which can contain transcription errors. No OCR was run to construct the references.

The grids preserve 86 blank positions. A spanning heading occupies the first cell of its span. Wrapped lines form a single cell, and isolated accounting symbols stay with their amounts. The [numeric scorer](../independent.py) excludes headings and designated label columns, including month and age identifiers. Printed dashes and formulas within prose remain text. Case `textbook30-002` retains a printed total that exceeds its components by 23,000. Case `textbook30-013` preserves an extra space after a grouping comma.

We checked the seven PDF hashes and URLs against 33 earlier sources. The [tests](test_textbooks30.py) compare keys and image hashes against 1,360 previous photo and textbook cases. With the local references they also check [numeric sequences and shared rows](../photo_checks.py), including pairs of labeled amounts. During selection, we compared the excerpts against 3,930 local benchmark image hash entries and 3,419 structured references through the primary sample. These checks can miss reuse with changed labels or numbers.

## Rebuild locally

Save the seven linked PDFs under the filenames shown above in `dist/textbooks30-sources/`. Run from the repository root with Python 3.13 and Poppler 26.12.0. The first command checks the metadata and lock using Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks30/test_textbooks30.py
work=dist/textbook30-test
python3.13 -IBS Tests/PublicFilings/textbooks30/rebuild.py textbook-test \
  --sources dist/textbooks30-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks30/test_textbooks30.py --work "$work"
```

The last command checks the reconstructed grids and compares numeric targets with 1,170 earlier cases. Append `--prior dist/benchmarks` to include all 1,360 if the [collection 28](../textbooks28/) and [collection 29](../textbooks29/) references are available under `accuracy-27/datasets/textbook-test/` and `accuracy-28/datasets/textbook-test/`, respectively.

Use a new output directory. The [builder](rebuild.py) checks the PDF hashes, then uses the [existing word extraction and line joining routines](../textbooks29/rebuild.py). A new publisher snapshot or a different Poppler version may fail the hash checks. Poppler can report `no word list` for blank or image-only pages elsewhere in the source files. Verify the final lock.

PDF pages start at one. Crop coordinates use x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list marks physical lines to append to the preceding row. The `sections` list marks logical section rows after joining. Both use zero-based indexes.

## Credits and terms

The repository contains only code, metadata, and hashes for this collection. Keep the cropped images and normalized transcriptions local. Consult the page-level terms and third-party credits for each source before reuse.

- `ops.pdf` by Azim Abbas and Seyed Goosheh, Fanshawe College, 2024. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `sale.pdf` by Dhaval Motwani, Fanshawe College. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `funda.pdf` by Business Faculty from Ontario Colleges and eCampusOntario Program Managers, adapted from the Pamplin College of Business and Virginia Tech Libraries. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `pro.pdf` by Adrienne Watt, BCcampus, 2014. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Download this book for free at [http://open.bccampus.ca](http://open.bccampus.ca)
- `empower.pdf` by Bettina Schneider and Saylor Academy, University of Regina, 2024. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- `fdic.pdf` by FDIC and the U.S. Small Business Administration, *Managing Cash Flow*, participant guide FDIC-029-2025
- `rural.pdf` by the Minnesota Institute for Sustainable Agriculture, published by SARE, third printing, 2010. The excerpt is from Figure 19, sourced from the University of Minnesota Center for Farm Financial Management’s FINBIN data
