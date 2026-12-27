# Public camera photos, collection 33

The [replication manifest](photos.json) pins **16 new photographs with 120 numeric targets**. We reserved every crop for testing. We used the same two public archives as [collection 32](../photos32/README.md), with different source images, a fresh ordering, and half as many cases in each group. We did not run OCR, view LocalTable results, or use reader performance to select cases or set references.

| Cases | Source and layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–004 | TabRecSet, two numeric columns | 4 | 26 |
| 005–007 | TabRecSet, wider numeric sections | 3 | 30 |
| 008–009 | TabRecSet, wider sections with negatives or percentages | 2 | 20 |
| 010–012 | TabRecSet, labeled tables | 3 | 21 |
| 013–016 | CORD v2, item lists and totals | 4 | 23 |

Report this small replication separately from the primary test. Six tables have just two rows and 13 images have no complete header. Two examples contain all four negatives, and two contain all 11 percentages. The [sampling plan](selection.md) covers several layouts but offers little evidence about entire pages, business documents in general, or the frequency of different formats in real use. Publishers and layouts can recur. Pretrained models may have seen these public sources.

## Selection and reference conventions

We used original paper images from [TabRecSet v9](https://github.com/MaxKinny/TabRecSet), excluding generated border variants. We screened annotated documents for readable numeric sections and reviewed candidates within each group in hash order. We skipped screens, handwriting in place of printed values, sensitive records, and ambiguous or clipped grids. Capture method is a visual judgment. Cases 001–009 use numeric sections of the Chinese folder. Cases 010–012 use labeled tables from the English folder. The crops retain shadows, perspective, and small print, including the 120 × 45 pixel table in 008.

CORD contributes two summaries and two item lists. We took the first training file with enough unused, eligible receipts of each kind. The first two files offered one and zero eligible item lists, respectively. Within the third file we reviewed orders in ascending zero-based row order, preferring items over summaries. We kept the first longest run with at least three consecutive single-line rows and four numeric targets. We excluded row 29 because a beverage subtotal interrupted the items. The selected rows were 7, 11, 100, and 121.

- Preserve blank cells in 007 and 010, and merged text in its top-left cell. Ignore fragments outside the grid. Read the five aligned entries above each total in 001 as separate rows
- `headerRows` and `labelColumns` exclude headings, serial numbers, and descriptive text from the [numeric score](../independent.py). Paired rows of observations both count as data. In 011 and 012 only the rightmost column supplies numeric targets
- Keep the explicit plus signs in 011 and leading zeros in the two `05%` entries in 012. Each represents 0.05
- Include quantities, unit prices where printed, and line amounts. In 015 a stamp partly overlaps the amounts. In 016 the bottom edge includes a fragment of an unpriced subitem

## Reference checks

Two agents inspected the final images. One independently transcribed the table crops from the images alone. All 97 numeric targets in the retained tables agreed in reading order. We checked blank positions separately. Both receipt summaries reconcile. The two item lists sum to the amounts printed outside their crops. The [tests](test_photos33.py) verify these relationships along with the lock, sample sizes, and exclusions.

We screened against **4,410 prior image names** through collection 32, including all 4,416 known PNG hashes (six names had two versions). We checked numeric sequences, overlapping rows, and similar images and text. This excluded a different photograph of a familiar textbook page and a trial balance that matched 33 of 41 numbers in an earlier exercise. To catch such variants automatically we tightened the positional match threshold from 90% to 80% for equally long sequences of ten or more targets.

The offline tests reject repeated photograph IDs, original files, crop hashes, and numeric sequences against 1,272 earlier photo and textbook grids. Two excerpts also fail if they share two or more rows and at least 65% of the smaller set of distinct numeric rows. This check uses rows with at least two numbers. The tests compare crop hashes for the 292 newer textbook cases and crop and grid hashes for 1,037 filing and 1,092 scan entries.

For receipts we sorted the complete item names after uppercasing and retaining only English letters and digits. Across 162 distinct lists, the largest `SequenceMatcher` ratios involving a new order were 0.333 on lists and 0.561 on concatenated names, below cutoffs of 0.50 and 0.84. We used the complete pinned third file and ground-truth columns for five other files. The optional test below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [third CORD training file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00002-of-00004-688fe1305a55e5cc.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-210
suite=Tests/PublicFilings/photos33
out="$base/replication/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos33.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos33.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
