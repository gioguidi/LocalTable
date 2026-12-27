# Public camera photos, collection 32

The [manifest](photos.json) pins **32 new photographs with 315 numeric targets**. We reserved every crop for testing. We used public images and annotations from two previously sampled archives. We did not run OCR, view LocalTable results, or use reader performance to select cases or set references.

| Cases | Source and layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–008 | TabRecSet, two numeric columns | 8 | 34 |
| 009–014 | TabRecSet, wider numeric sections | 6 | 51 |
| 015–018 | TabRecSet, wider sections with negative numbers | 4 | 56 |
| 019–024 | TabRecSet, labeled tables | 6 | 91 |
| 025–032 | CORD v2, item lists and totals | 8 | 83 |

The [sampling plan](selection.md) gives several layouts a place in a small test. Seventeen tables have only two rows. Thirty crops have no complete header. One long order (031) supplies 42 of the 83 receipt targets. Report photo counts alongside target counts, and separate receipts from tables. The four signed cases include 13 negative numbers. No target is an explicit percentage. These results tell us little about whole pages or business documents in general. Pretrained models may have seen the source data.

## Selection and reference conventions

We used original paper images from [TabRecSet v9](https://github.com/MaxKinny/TabRecSet) and excluded generated border variants. We screened annotated document images for legible rectangular sections and reviewed candidates within each group in hash order. We skipped screens, handwriting in place of printed values, sensitive records, and ambiguous or clipped grids. Capture method is a visual judgment. We dropped one possible flatbed scan and one scoring table where a disputed digit could not be verified.

Cases 001–018 use numeric regions from the Chinese folder. Cases 019–024 use the English folder, which also includes Indonesian frequency tables (020, 021, and 023). These crops test numeric grids. They offer little evidence about language recognition.

CORD contributes four item lists and four summaries from Indonesian receipts. We considered unused orders from the second training file in ascending zero-based row order. For each eligible order we preferred items, then selected the first longest run of at least three consecutive single-line rows and four numeric targets. The selected rows were 21, 29, 31, 36, 38, 60, 103, and 165. The crops retain faint digits in 025, skew and edge redactions in 031, and a partial order in 032.

- Retain merged text in its top-left cell and leave empty positions blank, including the unfinished trial in 012. Ignore fragments outside the grid
- Use `headerRows` and `labelColumns` to exclude headings, serial numbers, and leading labels from the [numeric score](../independent.py). Both rows of a paired measurement or frequency table count as data. In 021, the unknown `x` stays text
- Preserve the blank debit or credit position in each account row of 022. In 024, the two descriptive columns precede the points and empty score columns
- Include quantities as well as line totals on item receipts. The `10%` in 026 is part of the tax label

## Reference checks

We inspected every final crop. A second agent independently transcribed the table crops from the images alone. After aligning by reading order, 231 of 232 numeric targets in the retained tables agreed initially. For the damaged digit in 015, the original annotation and a [second copy of the same exercise](https://www.1010jiajiao.com/gzdl/shiti_id_f53aa084ae50b9a49f536a60b12dae57) both support 161.5. We checked blank positions separately. A second visual review covered all eight receipts. All four summaries reconcile. The line totals in 025, 030, and 031 sum to the amounts printed outside their crops.

The [tests](test_photos32.py) check printed relationships, the lock, and overlaps with 1,240 earlier photo and textbook grids. They reject repeated photo IDs, filenames, original and crop hashes, numeric sequences, and excerpts sharing at least two rows and 65% of the smaller set of distinct numeric rows. Only rows with two or more numbers count toward this last check. For equally long sequences of ten or more targets, we also reject 90% or more positional agreement. The tests compare image hashes for newer textbook releases and image and grid hashes for scans and filings.

During preparation we also compared the new cases with all 4,250 prior image names through collection 31, including 4,256 known PNG hashes (six names had two versions). We checked numeric sequences and similar rows, then reviewed close matches based on image and text similarity. Publishers, recurring formats, and individual figures can overlap. For example, 026 shares a subtotal, tax, and total with an earlier receipt, but the orders and cash payments differ.

For receipts we compared complete orders, including items outside the crop. We sorted item names after uppercasing and retaining only English letters and digits. Across 158 distinct lists, the largest `SequenceMatcher` ratios involving a new order were 0.286 on lists and 0.417 on concatenated names, below cutoffs of 0.50 and 0.84. We used the complete pinned second file and ground-truth columns for five other files. The optional test below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [second CORD training file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00001-of-00004-7dbbe248962764c5.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-210
suite=Tests/PublicFilings/photos32
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos32.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five other CORD files from [collection 27](../photos27/README.md#rebuild-offline), [collection 28](../photos28/README.md#rebuild-locally), and [collection 29](../photos29/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos32.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
