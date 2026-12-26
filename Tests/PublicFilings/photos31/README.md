# Public camera photos, collection 31

The [manifest](photos.json) pins 40 previously unused photos and 416 numeric targets. We held out all 40 for testing and used no product readings or OCR to choose examples or create references. We selected new originals from two previously used public archives.

| Cases | Source and layout | Photos | Numeric targets |
| --- | --- | ---: | ---: |
| 001–010 | TabRecSet, two-column numeric sections | 10 | 58 |
| 011–022 | TabRecSet, wider numeric sections | 12 | 115 |
| 023–030 | TabRecSet, labeled tables | 8 | 186 |
| 031–040 | CORD v2, item lists and totals | 10 | 57 |

The [sampling plan](selection.md) gives several layouts a place in a small test. Treat the results as specific to these crops. Thirteen have only two rows and 32 lack headers. Two long tables (024 and 028) account for 126 numeric targets. Report photo counts alongside target counts, and separate receipts from tables. Only one target is negative, and no numeric target includes a percent sign. This sample offers little evidence about those formats, unruled documents, or whole pages. Pretrained models may have seen the public sources.

## Selection and reference conventions

We used the original paper images from the [TabRecSet archive](https://github.com/MaxKinny/TabRecSet) and excluded its generated border variants. We screened the document annotations, inspected candidate photographs in hash order, and retained readable rectangular sections. We skipped apparent screens, handwritten answers, sensitive or personal material, and ambiguous or clipped grids. Visual judgments about capture method can be imperfect. The first 22 cases use numeric regions of the Chinese folder. The eight labeled cases use the English folder. They do not measure Chinese language recognition.

CORD contributes five item lists and five totals from Indonesian receipts. We considered unused orders from the fourth training file by ascending zero-based row, preferring items when both sections qualified. We kept one contiguous section of at least three printed rows and four numeric targets per photo. The selected rows were 1, 6, 9, 12, 15, 24, 35, 80, 102, and 109. The inputs retain faded print, shadows, stamps, and source redactions. In 034, we omitted a fully redacted line from the reference.

- Use the top-left cell for a merged heading or value. Leave empty positions blank, including missing answers in printed exercises. Count visible section titles as rows. Ignore fragments outside the grid
- `headerRows` and `labelColumns` exclude headings, serial numbers, and leading labels from the [numeric score](../independent.py). Paired rows of measurements or frequencies both count as data. In 028, the first column contains quantities
- A percent sign in a heading does not change the printed values beneath it. The pass rate `99.77` in 023 remains 99.77. In 027, pack count `01` represents one unit. Prices with `/-`, volumes ending in `cl`, and expressions with superscript exponents remain text under the scorer's conventions

## Reference checks

We inspected all final images. A second agent independently transcribed the table crops from the images alone. After aligning entries by reading order, 358 of the 359 numeric targets agreed initially. For the one disputed digit in 019, the enlarged print, TabRecSet annotation, [same textbook exercise](https://www.yeyulingfeng.com/wendang/515515.html), and the gains in the question support 13.5. We also checked 023 against the [exam board's published figures](https://www.cbse.gov.in/CBSENew/documents/Press%20Release-%20Class%20X.pdf#page=3). Reading-order agreement does not test blank-cell positions. We inspected those separately. A separate visual check covered all ten receipts and all five summaries reconcile.

The [tests](test_photos31.py) check printed relationships, the lock, and overlaps with 1,200 earlier photo and textbook grids. They reject repeated photo IDs, filenames, original and crop hashes, numeric sequences, and excerpts sharing at least two rows and 65% of the smaller set of distinct numeric rows. Only rows with two or more numbers count toward this last check. For sequences of equal length with at least ten targets, we also reject 90% or more positional agreement. This extra check caught a reprinted exercise with two changed numbers. The offline checks compare image hashes for newer textbook releases and image and grid hashes for scans and filings.

During preparation we also compared against the local archive of 4,050 previous image names, including both collection 29 and collection 30. We checked all 4,056 known PNG hashes (six names had two versions), numeric sequences, and similar rows. We inspected close matches using image and text similarity. Publishers and layouts can recur.

For receipts we compared complete orders, including items outside the crop. We sorted item names after uppercasing and retaining only English letters and digits. Across 150 distinct lists, the largest `SequenceMatcher` ratio involving a new order was 0.333 on lists and 0.72 on concatenated names, below cutoffs of 0.50 and 0.84. We used the complete pinned fourth file and the ground-truth columns of five older files. The optional test below verifies all six full downloads.

## Rebuild locally

Use a fresh output directory and keep source files, generated crops, and the Python environment outside version control. The manifest tests need only Python. To rebuild with Python 3.13 and macOS `sips` 316, extract `english_all-line` and `chinese_all-line` from [TabRecSet v9](https://ndownloader.figshare.com/files/40332520) into `dist/TabRecSet (CurveTabSet)/image/`. Put the [fourth CORD training file](https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/7f0115a4b758a71d6473b8d085751692da2fef98/data/train-00003-of-00004-2d0cd200555ed7fd.parquet) in the same folder. Run from the repository root.

```sh
base=dist/benchmarks/accuracy-29
suite=Tests/PublicFilings/photos31
out="$base/datasets/photos-test"
sources='dist/TabRecSet (CurveTabSet)/image'
python3.13 -IBS "$suite/test_photos31.py"
python3.13 -m venv "$base/photo-env"
python="$base/photo-env/bin/python"
"$python" -m pip install pyarrow==27.0.0 numpy==2.5.5
"$python" -IB "$suite/rebuild.py" photos-test --sources "$sources" --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256)
```

The [builder](rebuild.py) reuses the [receipt extractor](../photos27/rebuild.py) and [image checks](../photo_source.py). Crops give x, y, width, and height in pixels from the top left. Other renderer versions can change PNG bytes.

To repeat the full-order comparison, add the five earlier CORD files from [collection 27](../photos27/README.md#rebuild-offline) and [collection 28](../photos28/README.md#rebuild-locally) to the same folder.

```sh
"$python" -IB "$suite/test_photos31.py" --cord "$sources"
```

## Credits and changes

- [TabRecSet](https://doi.org/10.6084/m9.figshare.20647788.v9), Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu (2023). We corrected and normalized cell text, line breaks, symbols, and merged cells. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors' license](https://github.com/MaxKinny/TabRecSet#license)
- [CORD](https://github.com/clovaai/cord), Seunghyun Park, Seung Shin, Bado Lee, Junyeop Lee, Jaeheung Surh, Minjoon Seo, and Hwalsuk Lee (2019). We adapted NAVER CLOVA's [v2 data](https://huggingface.co/datasets/naver-clova-ix/cord-v2) into receipt grids and corrected the transcriptions against the photos. Adapted annotations are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
