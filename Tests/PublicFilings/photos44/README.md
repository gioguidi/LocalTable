# Public camera photos, collection 44

This [locked set](photos.json) contains **40 new photographs with 550 numeric targets**. Two agents visually checked all figures before any reader run. The second worked from the crops without access to the references. Both readings agreed on the retained numbers. A third agent checked cases 001, 014, 027, and 040 (49 targets). There was no separate human review.

| Cases | Content | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–026 | Ruled tables with quantities, measurements, prices, and totals | 26 | 409 |
| 027–033 | Ruled tables with negatives or percentages | 7 | 85 |
| 034–035 | Printed production and maintenance schedules | 2 | 36 |
| 036–040 | Unruled receipts, four summaries and one item list | 5 | 20 |

Report the **530 table values and 20 receipt values separately**. Include counts of documents alongside cell counts. Twenty-two excerpts have just two scored rows. Five photos contain all 15 negative numbers and two contain all three explicit percentages. The receipts provide limited evidence about borderless layouts. This mix favors short numeric sections in educational material. Results cannot establish accuracy on full financial statements or the prevalence of each layout in Excel. The public archives have appeared in earlier collections and may be familiar to pretrained readers.

## How we chose and read the photos

We followed the [sampling plan](selection.md) using the source annotations and photographs. We reviewed candidate sections in hash order within each TabRecSet group, favoring consecutive rows with multiple numeric columns. We judged paper capture visually, excluded apparent screens and generated border variants, and retained shadows, skew, blur, and page folds. For CORD we screened the unused validation rows in ascending order. We skipped ambiguous amounts, periods used as thousands separators, split item descriptions, and suspected duplicates.

- Cases 001–033 use excerpts from the Chinese folder. In 003, 004, 010, and 015 the first row contains month, time, or temperature headings. In 005 and 024 the first column numbers the observations. These headers and labels are excluded from the numeric score
- Preserve numbers in paired observations (e.g., prices and sales in 018). Ignore bits of text beyond the crop boundary, including the header fragment in 014. In 020 the first value is 62 with a raised footnote letter. In 028 preserve the plus signs. In 032 the last column reads 63, 68, and 81% as printed
- Cases 034–035 use the English folder. In 034 use just the printed employee and output columns. In 035 the rows give paired service intervals in months and thousands of kilometers
- Cases 036–040 correspond to zero-based CORD validation rows 8, 47, 61, 87, and 92. In 037 score each quantity and price, including the zero-price option. In 038 and 039 stop before obscured lines. In 040 start below an obscured line. Tax rates embedded in receipt labels are excluded from the amounts

## Validation

The [offline checks](test_photos44.py) compare original identifiers, source hashes, row overlap, and printed relationships. For example, the points in 023 and 025 equal two per win plus one per loss. In 040 the subtotal above the crop plus the tax equals the total. We excluded one receipt that repeated two rows of photo27-127. The final crops had no matching hashes among 5,607 earlier images. No identical or proportionally scaled target sequences were found among 5,096 earlier references with explicit header counts through collection 43.

The [order comparison](../photos28/test_photos28.py) uses sorted, normalized item names from the full receipts, including items outside each crop. All 195 orders are distinct. The maximum similarity involving a new order was 0.3334 or less for item lists and 0.6897 or less for concatenated names, below cutoffs of 0.50 and 0.84. We verified the complete validation file and read the ground-truth columns of the five other pinned files by byte range. The optional full-file test below also checks all six file hashes.

## Rebuild locally

Run from the repository root with Python 3.13. The manifest tests require only the standard library.

```sh
suite=Tests/PublicFilings/photos44
python3.13 -IBS "$suite/test_photos44.py"
# Optional, with the archived local datasets through collection 43
python3.13 -IBS "$suite/test_photos44.py" --prior-root dist/benchmarks
```

For the offline [builder](rebuild.py), extract the `image/chinese_all-line` and `image/english_all-line` folders from the [TabRecSet v9 ZIP](https://ndownloader.figshare.com/files/40332520) under `dist/TabRecSet (CurveTabSet)/`. Put the [CORD v2 validation file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet) in the same `image` directory. Use a fresh output directory. We used macOS `sips` 316, and other versions may produce different PNG bytes.

```sh
base=dist/benchmarks/anchors44
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [receipt extractor](../photos27/rebuild.py) and [image builder](../photo_source.py) verify the sources before cropping. Each rectangle gives x, y, width, and height from the top left in original pixels. Two independent builds produced the same SHA-256 for `LOCK.sha256`, `d45152a4f06c74b35b7569edc52935d208d8af168932b8729542c12a4fb874d4`. Keep source images, generated inputs, and dependencies outside version control.

To validate complete receipt files, add the test and four training files linked from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos44.py" --cord "$sources"
```

## Credits and adaptations

- [TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We selected rectangular sections and corrected cell text, symbols, and footnotes against the photographs. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA’s [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and checked the transcriptions against the original images. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
