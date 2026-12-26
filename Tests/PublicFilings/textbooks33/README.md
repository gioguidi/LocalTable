# Educational replication set, collection 33

This [separate test set](textbook.json) contains **16 public table excerpts with 241 numeric targets** from seven new source documents. It covers company valuation, farm financial statements, household spending, forest investments, quantitative literacy, mortgages, and business decisions. Keep results separate from [collection 32](../textbooks32/README.md).

| Source PDF | Tables | Numeric targets | Negative | Percentages |
| --- | ---: | ---: | ---: | ---: |
| [Investment Valuation, chapter 15](https://people.stern.nyu.edu/adamodar/pdfiles/valn2ed/ch15.pdf) (`valn.pdf`) | 3 | 76 | 0 | 5 |
| [Your Farm Income Statement](https://www.extension.iastate.edu/AGDm/wholefarm/pdf/c3-25.pdf) (`farm.pdf`) | 2 | 24 | 0 | 0 |
| [Exploring Personal Finance Choices, Teacher Guide](https://tcall.tamu.edu/docs/TGwebFinance.pdf) (`tex.pdf`) | 4 | 60 | 0 | 4 |
| [FORVAL for Windows](https://www.fwrc.msstate.edu/pubs/forval1.pdf) (`forestry.pdf`) | 1 | 9 | 2 | 0 |
| [Math 96, Intermediate Algebra in Context](https://math.bluecc.edu/parker/quantlit/mth062-092text.pdf) (`quant.pdf`) | 2 | 16 | 0 | 0 |
| [Individual Finance](https://2012books.lardbucket.org/pdfs/individual-finance.pdf) (`indiv.pdf`) | 1 | 8 | 0 | 2 |
| [An Introduction to Business](https://2012books.lardbucket.org/pdfs/an-introduction-to-business-v2.0.pdf) (`bus.pdf`) | 3 | 48 | 0 | 0 |

## Sampling and limits

We selected titles for subject coverage, availability, and usable PDF text. We screened each PDF for clusters of at least two lines with multiple spaced fields, including at least one numeric field per line and four per cluster. Up to two lines could separate successive matches. This identified 133 candidate pages across the seven documents, including some equations and prose.

We shuffled each document's sorted candidate list separately in Python 3.13 with `random.Random(33).shuffle`. We took the first eligible excerpts in that order, one per page and up to four per document. We required an identifiable grid or contiguous table excerpt with at least four numeric targets. The manifest records five skips within the reviewed prefixes. Two pages showed calculations, one had too few numeric inputs per example, one repeated consumer price index values from collection 32, and one showed a stock quote split across panels with different headings.

The [tests](test_textbooks33.py) replay the order from the recorded candidate lists. Choosing documents, setting quotas, selecting boundaries, and judging eligibility involved discretion. We used no reader results for this work. Keep the reader and [scorer](../independent.py) fixed for the initial evaluation. After tuning on the results, use these cases for regression tests.

This small sample consists of clean PDF crops. It cannot characterize photos, physical scans, or student submissions. One valuation chapter accounts for 76 targets. Only one table contains negative targets. Several excerpts share a scenario or publisher, including two documents from the same archive. Collection 29 also includes material from a different book by the valuation author. Report document and table counts alongside cell-level results.

## References and checks

- We retained printed values, blank positions, dashes, original precision, and printed discrepancies. Case `textbook33-001` has a one-cent discrepancy in the last column. In `textbook33-002` two displayed cash flows differ by one unit from subtracting the displayed inputs. In `textbook33-009` the second column of counts exceeds its heading by 7,900. The arithmetic tests preserve all three cases
- Headings, leading labels, years used as row identifiers, and ranks stay outside the numeric targets. A year listed as a measurement in `textbook33-010` counts. A range stays in the transcription. Superscripts in `textbook33-011` become plain text in the headings, including the exponent in 10⁹. In `textbook33-015` the two halves list different majors and earnings
- The 134 logical rows include 445 populated positions and 27 blanks. Five tables have joined physical lines, one lacks a leading heading, and one includes section rows. There are 102 comma-grouped targets and 123 targets with dollar signs. These categories overlap
- We reviewed every crop visually and compared Poppler text against macOS PDFKit extraction by position. The libraries agreed after whitespace and typography normalization. For four cash inflow column entries, PDFKit grouped each amount with the three adjacent dashes. We checked these eight cells as four pairs and verified the split visually. We checked the other 437 populated cells individually, word centers within each crop, and whole-crop character counts. Both libraries use the same PDF text layer, so shared encoding errors remain possible

The tests compare source hashes and URLs with 61 earlier PDFs, plus case keys and image hashes with 1,564 earlier photo and textbook cases. With the full local archive we also checked 4,410 historical image entries and 3,899 structured grids through the primary 3.10 study. No matches were found under the exact image, numeric sequence, [overlapping numeric row](../photo_checks.py), and repeated labeled amount checks. Related examples can still escape detection.

## Rebuild locally

Save the seven linked PDFs in `dist/textbooks33-sources/` with the filenames listed above. Run these commands from the repository root with Python 3.13 and Poppler 26.12.0. The first command checks the manifest, selection order, geometry, and lock with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks33/test_textbooks33.py
work=dist/textbook33-test
python3.13 -IBS Tests/PublicFilings/textbooks33/rebuild.py textbook-test \
  --sources dist/textbooks33-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks33/test_textbooks33.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive. Otherwise, numeric overlap checks use 1,272 earlier grids in repository manifests.

Use a new output directory. The [builder](rebuild.py) checks PDF hashes, [reconstructs the cells](../textbooks29/rebuild.py), and verifies the output hashes. Changes to a PDF or Poppler may prevent byte-for-byte reproduction. Poppler may print `no word list` for blank or image-only source pages. Check all 18 entries in the final lock.

Page numbers start at one. Crops give x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list gives physical lines to append to the preceding row. The `sections` list gives logical section rows after joining. Both lists use zero-based indexes.

## Credits and terms

The repository stores only metadata, hashes, and code. Keep the crops and transcriptions local. Consult source-specific terms and page-level credits before reuse.

- `valn.pdf` by Aswath Damodaran, [Investment Valuation, second edition](https://pages.stern.nyu.edu/adamodar/New_Home_Page/Inv2ed.htm), chapter 15, NYU Stern
- `farm.pdf` by Paul Martin and William Edwards, Iowa State University Extension and Outreach, Ag Decision Maker, FM 1816, April 2025 revision
- `tex.pdf` by Michigan Adult Education, Contextual Education for the GED, hosted by Texas A&M University
- `forestry.pdf` by Steven H. Bullard, Thomas J. Straka, and James L. Carpenter, Forest and Wildlife Research Center, Mississippi State University
- `quant.pdf` by Pierce College Math Department, version 5, August 2017, hosted by Blue Mountain Community College. Adapted from Quantway 1 by the Charles A. Dana Center at the University of Texas at Austin with support from the Carnegie Foundation for the Advancement of Teaching. [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). The source also offers [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) for original Pierce College lessons
- `indiv.pdf` (version 1.0) and `bus.pdf` (version 2.0) preserved by Andy Schmitz in the [2012books archive](https://2012books.lardbucket.org/) under [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). The archived editions omit original author and publisher credits by request
