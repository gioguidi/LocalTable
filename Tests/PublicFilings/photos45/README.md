# Public camera photos, collection 45

The [locked set](photos.json) contains **16 new paper photographs with 182 scored numbers**. Two agents visually checked all figures before recognition. The second transcribed the crops without seeing the references. Both readings agreed after preserving the printed grouping space in `1 000`. No human transcription audit was performed.

## Selection and limits

We ranked original TabRecSet v9 filenames by SHA-256 of `localtable-45:` plus the stem within two groups. We screened contiguous numeric sections with two or more rows and columns. We excluded apparent screens, receipts, handwritten values, personal records, unclear print, generated border variants, and repeats of earlier tables. No reader output informed selection or validation.

- Cases 001–003 contain all 16 negatives and four percentages
- Cases 004–016 include prices, payroll, measurements, and other quantities. Cases 012 and 016 exclude the first row of month and experiment numbers from scoring. The paired time and distance measurements in 006 are both data
- One crop per photo preserves skew, lighting, and bits of neighboring headings. All are ruled numeric sections from the Chinese folder. Ten have only two scored rows. This collection offers little evidence about labels, full statements, or borderless tables

The [checks](test_photos45.py) verify the lock, source identities, numeric row overlap, and printed relationships. We found no matching crop hashes among 5,907 previous images or repeated target sequences, including scaled copies, among 5,396 archived references with explicit header counts through collection 44. Earlier suites used the same public archive.

## Rebuild

Extract `TabRecSet (CurveTabSet)/image/chinese_all-line` from the [v9 ZIP](https://ndownloader.figshare.com/files/40332520) into `dist/`. Use Python 3.13 and macOS `sips` 316 from the repository root. Coordinates are x, y, width, and height from the top left. The [builder](rebuild.py) checks original JPEG and PNG hashes and requires a new output directory.

```sh
suite=Tests/PublicFilings/photos45
out=dist/benchmarks/geometry45/datasets/photos-test
python3.13 -IBS "$suite/test_photos45.py"
# Optional, with earlier local datasets
python3.13 -IBS "$suite/test_photos45.py" --prior-root dist/benchmarks
python3.13 -IBS "$suite/rebuild.py" photos-test --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256 && shasum -a 256 LOCK.sha256)
```

Two builds produced identical files. The SHA-256 of `LOCK.sha256` is `95f07ab6e39bc5bc5c4041ac1104cf56298abc78d21a63256a842e7dba95b30e`.

[TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We adapted rectangular sections and checked cell values, grouping, and symbols against the photographs. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license).
