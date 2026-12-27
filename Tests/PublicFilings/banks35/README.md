# Historical bank scans, collection 35

This [holdout](banks-test.json) has **14 scans and 230 printed amounts** from seven annual reports in the [FRASER archive](https://fraser.stlouisfed.org/). Each report contributes two pages. Seven tables show assets, six show earnings, and one compares item counts and values. The excerpts contain 94 rows of amounts, four printed zeros, and no explicitly negative figures.

These are new reports by seven banks also represented in [collection 34](../banks34/README.md). Compare versions on the same images and group results by bank. Related layouts and a shared reporting tradition limit the independence of the sample. It tests legible, upright English-language schedules. It provides little evidence about unfamiliar issuers, photos, or negative amounts. If these cases guide edits, use fresh inputs for a new independent test.

## Selection

We set the [sampling plan](selection.md) and [candidate list](order.txt) before transcription. The first six entries continue the unused portion of the previous list. We used lines 1–5, 7, and 8. Line 6 was a second Richmond report. We stopped at seven districts. The manifest uses zero-based indices.

- Each page has one original full-page raster. The [source checks](verify_sources.py) verify the PDF hash, scan dimensions, and effective resolution. Each raster covers the page within 1% in both dimensions. Ten scans have a resolution of 300 ppi, two 150 ppi, and two 400 ppi
- We kept full-width blocks of four to nine numeric rows. Every table has one label column. Ten tables have two data columns, one has three, and three have four
- We checked image hashes against 4,730 prior inputs and screened 4,219 structured references. No matching source URL, crop digest, or identical sequence of nonzero amounts surfaced. The [overlap checks](../archival/check_scans.py) also found no equal-length sequences agreeing at more than 80% of positions or two distinct shared rows of multiple nonzero magnitudes. These checks cannot rule out every similarity
- We used the archive’s search text to locate tables and check transcriptions against the scan. We used no new OCR, LocalTable outputs, or evaluation results in selection or annotation

## Printed grid

A second agent checked the initial transcription against all 14 crops. We retained title, date, and unit lines in printed order. A shared heading appears in the first column of its span. Wrapped labels and dates occupy one cell. Section labels inside the body retain separate rows. We normalized spacing, omitted decorative leaders, and treated the Richmond seal as artwork. Dates, unit captions, and numbers embedded in labels are outside the amount targets.

- Dallas 1930 reports in thousands on page 5. On page 8 each year spans two columns, one for the number of items and one for the amount
- Atlanta 1954 and San Francisco 1943 print a zero flanked by dashes. We record those cells as numeric zero. Kansas City 1921 has a subtotal without a label and seven cells containing only dot leaders. These stay blank
- In [Kansas City 1921, PDF page 21](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1921_frb_kansascity.pdf#page=21), the 1920 net charge of 1,749.90 is italicized with no printed minus sign. Gross earnings reconcile when this charge is subtracted. The [tests](test_banks35.py) check both the literal unsigned figure and its subtractive role. We do not infer a sign from arithmetic
- The archive search text lacked the digit sequences for five printed amounts. Magnified inspection confirmed Minneapolis’s 5,134, 1,355,000, and 59,630, and Kansas City’s 126,434.05 and 18,942.02

## Rebuild

Run from the repository root on macOS with Python 3.13, Poppler 26.12.0, and sips 316. The first command runs offline. The optional `--download` flag uses curl to fetch missing original PDFs from FRASER (about 33 MB total). Omit it for an offline rebuild with existing PDFs. Choose a new output directory. None of the following commands runs OCR.

```sh
(
  set -e
  python3.13 -IBS Tests/PublicFilings/banks35/test_banks35.py
  python3.13 -IBS Tests/PublicFilings/banks35/verify_sources.py \
    --sources dist/banks35-reports --download
  python3.13 -IBS Tests/PublicFilings/archival/rebuild.py \
    --set banks35-test --sources dist/banks35-reports --work dist/banks35-test
  (cd dist/banks35-test && shasum -a 256 -c LOCK.sha256)
)
```

With earlier benchmark inputs available, repeat the extended checks with `python3.13 -IBS Tests/PublicFilings/banks35/test_banks35.py --prior dist/benchmarks`.

The [builder](../archival/rebuild.py) extracts the native scan using `pdfimages` and crops it using `sips`. Crop coordinates are left, top, width, and height in original pixels. The PNGs contain no PDF search layer. We applied no enhancement, resizing, or simulated damage. The builder verifies the PNG hashes, transcription, and final lock. Keep all PDFs and images outside Git.

## Source PDFs

Pages count from the first PDF page. The manifest pins each report and each crop by SHA-256.

| Report | Local filename | Pages |
| --- | --- | --- |
| [Richmond 1967](https://fraser.stlouisfed.org/files/docs/historical/frbrich/1967_frb_richmond.pdf) | `ric1967.pdf` | 38, 39 |
| [Atlanta 1954](https://fraser.stlouisfed.org/files/docs/historical/frbatl/1954_frbatl_annualreport.pdf) | `atl1954.pdf` | 2, 3 |
| [Minneapolis 1955](https://fraser.stlouisfed.org/files/docs/historical/frbminn/1955_frb_minneapolis.pdf) | `min1955.pdf` | 29, 30 |
| [Dallas 1930](https://fraser.stlouisfed.org/files/docs/historical/frbdal/1930_frb_dallas.pdf) | `dal1930.pdf` | 5, 8 |
| [Kansas City 1921](https://fraser.stlouisfed.org/files/docs/historical/frbkc/1921_frb_kansascity.pdf) | `kc1921.pdf` | 19, 21 |
| [New York 1937](https://fraser.stlouisfed.org/files/docs/historical/frbny/1937_frb_newyork.pdf) | `ny1937.pdf` | 28, 30 |
| [San Francisco 1943](https://fraser.stlouisfed.org/files/docs/historical/frbsf/1943_frb_sanfrancisco.pdf) | `sf1943.pdf` | 2, 3 |
