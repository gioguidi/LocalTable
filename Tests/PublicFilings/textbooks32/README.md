# Textbooks and teaching material, collection 32

The [test set](textbook.json) covers **32 public table excerpts with 498 numeric targets**. Three textbooks contribute 13 cases. Four farm business teaching resources supply eight, and five public accounting practice and assessment documents supply 11. The sample includes cash flows, inventories, wages, investment returns, production costs, and economic indicators.

| Source PDF | Tables | Numeric targets | Negative | Percentages |
| --- | ---: | ---: | ---: | ---: |
| [Theory and Applications of Macroeconomics](https://2012books.lardbucket.org/pdfs/theory-and-applications-of-macroeconomics.pdf) (`macro.pdf`) | 5 | 97 | 18 | 0 |
| [Sustainable Business Cases](https://2012books.lardbucket.org/pdfs/sustainable-business-cases.pdf) (`esust.pdf`) | 4 | 67 | 22 | 0 |
| [Pop-up Retail Strategies in Omnichannel Context](https://openlibrary-repo.ecampusontario.ca/jspui/bitstream/123456789/566/2/Pop-up-Retail-Strategies-in-Omnichannel-Context-1547481804.pdf) (`pop.pdf`) | 4 | 55 | 0 | 13 |
| [Economics for Farm Management Extension](https://www.fao.org/4/i3228e/i3228e.pdf) (`eco.pdf`) | 4 | 91 | 0 | 0 |
| [Cook Islands Young Agricultural Entrepreneurs Program, Business development manual](https://www.fao.org/climatechange/38268-0c43116a3abc486890af2bdf3100904e3.pdf) (`agro.pdf`) | 1 | 5 | 1 | 0 |
| [Knowing Your Product Costs](https://svaec.ifas.ufl.edu/media/svaecifasufledu/docs/pdf/agribusiness/KnowingYourCosts_EDIS.pdf) (`costs.pdf`) | 1 | 9 | 0 | 0 |
| [FA and FFA Extra MTQs, worked examples](https://specimen.accaglobal.com/PDF/FA%20and%20FFA%20Extra%20MTQs%20exam%20answer.pdf) (`acca.pdf`) | 3 | 41 | 2 | 0 |
| [Accounting 91406, resource booklet, 2021](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2021/91406-res-2021.pdf) (`nz3.pdf`) | 3 | 39 | 0 | 0 |
| [Accounting 91174, examination booklet, 2022](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2022/91174-exm-2022.pdf) (`nz2.pdf`) | 1 | 6 | 0 | 0 |
| [Accounting 91406, resource booklet, 2024](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/exams/2024/91406-res-2024.pdf) (`zl.pdf`) | 3 | 54 | 0 | 0 |
| [Accounting 91408, assessment schedule, 2024](https://www.nzqa.govt.nz/nqfdocs/ncea-resource/schedules/2024/91408-ass-2024.pdf) (`profit.pdf`) | 1 | 18 | 0 | 0 |
| [Planning and Managing Farm Finances](https://rvs.umn.edu/Uploads/EducationalMaterials/51100671-0791-471a-a6f4-37e62c406e50..pdf) (`fin.pdf`) | 2 | 16 | 0 | 4 |

## Sampling and limits

We selected titles for subject coverage, financial layouts, availability, and usable PDF text. We screened each PDF for clusters of at least two lines with multiple spaced fields, including at least one numeric field per line and four per cluster. Up to two lines could separate successive matches. This screen identified 112 candidate pages.

For each document we shuffled its sorted candidate list with Python 3.13 and `random.Random(32).shuffle`. We took up to five eligible tables per document in that order, one per page. A contiguous excerpt had to contain at least four numeric targets. The manifest lists the six pages skipped within the reviewed prefixes. The reasons were a second excerpt from one case, a clipped column, two text verification failures, and two occurrences of a malformed currency amount. We also dropped a candidate source when its text could not be verified in PDFKit.

The [tests](test_textbooks32.py) replay selection from those lists. Selecting documents, deciding whether a table was usable, and drawing crop boundaries required judgment. We used no reader output. Evaluate a fixed reader and [scorer](../independent.py) before tuning. Treat the set as regression data after using its results for development.

These are clean PDF crops. They include illustrative transactions and historical practice exercises. They cannot establish accuracy on photos, physical scans, or student submissions. Several examples share scenarios or typography. Two resource booklets cover different years of NZQA assessment 91406. Just five tables contain negative targets, and one contains 22 of the 43 negatives. Report tables and sources alongside cell counts.

## Reference conventions

- We transcribed the printed cells, retaining signs, blank positions, original precision, and printed totals. In `textbook32-006` one ingredient appears on the previous page, so the visible amounts do not sum to the printed total. The grand total in `textbook32-010` stays blank
- We joined wrapped physical lines, kept distinct heading tiers and section rows, and omitted empty spacer rows and columns. For a heading spanning several columns, its text sits in the first covered column. The grids contain 307 logical rows and 136 blank positions. Twelve grids include joined lines, four have multiple heading tiers, eight have section labels, and four have no leading heading
- Numeric targets exclude headings, leading labels, years used as row identifiers, dates, ranks, and note identifiers. We preserve the printed numbers when a percentage or scale appears only in a header. A range or a number with a `K` suffix remains in the transcription even if it is outside the scorer's numeric definition
- There are 91 comma-grouped and 61 space-grouped numeric targets. The two sides of `textbook32-024` list different accounts, each with a separate amount. The overhead total and percentage in `textbook32-031` occupy separate rows

## Verification

We reviewed all 32 rendered crops visually and compared all 881 populated cells with an independent extraction by position using macOS PDFKit. PDFKit and Poppler agreed after whitespace and typography normalization. We checked coverage of word centers, whole-crop character counts, and selected arithmetic relationships. Both libraries use the same PDF text layer, so a shared encoding error remains possible.

The checks compare source URLs and hashes with 49 prior PDFs, plus case keys and image hashes with 1,500 earlier photo and textbook cases. With the full local archive we also checked 4,250 historical image entries and 3,739 structured grids through the 2.9 evaluation. No matches were found under the exact image, numeric sequence, [overlapping numeric row](../photo_checks.py), and repeated labeled amount checks. Revised examples may evade these checks.

## Rebuild locally

Save the 12 linked PDFs in `dist/textbooks32-sources/` with the filenames listed above. Run these commands from the repository root with Python 3.13 and Poppler 26.12.0. The first command checks the manifest, selection order, geometry, and lock with Python alone.

```sh
python3.13 -IBS Tests/PublicFilings/textbooks32/test_textbooks32.py
work=dist/textbook32-test
python3.13 -IBS Tests/PublicFilings/textbooks32/rebuild.py textbook-test \
  --sources dist/textbooks32-sources --work "$work"
(cd "$work" && shasum -a 256 -c LOCK.sha256)
python3.13 -IBS Tests/PublicFilings/textbooks32/test_textbooks32.py --work "$work"
```

Append `--prior dist/benchmarks` to the last command to check the full historical archive. Otherwise, numeric overlap checks use 1,240 earlier grids available in repository manifests.

Use a new output directory. The [builder](rebuild.py) checks PDF hashes, [reconstructs the cells](../textbooks29/rebuild.py), and verifies the output hashes. Changes to a PDF or Poppler may prevent byte-for-byte reproduction. Poppler may print `no word list` for blank or image-only source pages. Check all 34 entries in the final lock.

Page numbers start at one. Crops give x, y, width, and height from the top left at 144 dpi. Word indexes start at zero on each page. The `continuations` list gives physical lines to append to the preceding row. The `sections` list gives logical section rows after joining. Both lists use zero-based indexes.

## Credits and terms

The repository stores only metadata, hashes, and code. Keep the crops and transcriptions local. Consult source-specific terms and page-level credits before reuse.

- `macro.pdf` and `esust.pdf` are version 1.0 editions preserved by Andy Schmitz in the [2012books archive](https://2012books.lardbucket.org/) under [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/). The archived editions omit original author and publisher credits by request
- `pop.pdf` by Hong Yu, Sean Sedlezky, Ken Wong, Tony Hernandez, Pauline Larsen, and Gay Stephenson, Ryerson University. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) except where otherwise noted
- `eco.pdf` by David Kahan, Farm management extension guide 2, Food and Agriculture Organization of the United Nations, 2008, reprinted 2013
- `agro.pdf` by the Cook Islands Ministry of Agriculture, February 2009, hosted by FAO
- `costs.pdf` by Kevin Athearn, Mark Yarick, and Natasha Parks, University of Florida IFAS Extension, [FE1103](https://doi.org/10.32473/edis-FE1103-2021), 2021
- `acca.pdf` from the Association of Chartered Certified Accountants, public specimen material
- `nz3.pdf`, `nz2.pdf`, `zl.pdf`, and `profit.pdf` from the New Zealand Qualifications Authority, 2021, 2022, and 2024
- `fin.pdf` by Faith Gilbert, Letterbox Farm, class 3, hosted by the University of Minnesota
