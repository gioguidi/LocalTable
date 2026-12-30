# Public camera photos, collection 48

[Eight photographs](photos.json) contain **97 scored numbers in 27 body rows**, including **13 negatives**. Two agents visually checked all figures before recognition. The second transcribed the photographs without the references. Both readings agreed on the retained values. There was no human audit.

| Case | Printed section | Body rows | Numbers | Negatives |
| --- | --- | ---: | ---: | ---: |
| 001 | Grain inventory movements | 1 | 5 | 2 |
| 002 | Watch timing errors | 2 | 18 | 9 |
| 003 | Component measurement errors | 1 | 6 | 2 |
| 004 | Exam marks | 4 | 12 | 0 |
| 005 | Material density | 4 | 12 | 0 |
| 006 | Football standings | 5 | 15 | 0 |
| 007 | Power lines | 7 | 14 | 0 |
| 008 | Power supply specifications | 3 | 15 | 0 |

## Selection and limits

We screened TabRecSet v9 annotations for rectangular numeric sections with row labels. Within each language and layout group we reviewed candidates in SHA-256 order of `localtable-48:` plus the original filename stem. We deliberately included three signed tables and five other layouts. We rejected screens, personal records, handwriting, repeated tables, and ambiguous digits. No reader output or user screenshots informed the selection.

- Each crop preserves the photographed print, including shadows, tilt, curvature, and edge fragments. Case 002 stops after the ninth watch. Cases 006 and 007 omit columns on the left. Case 008 covers the DC output section
- Each grid excludes one header row and one label column from numeric scoring. Dates in 001 and serial numbers in 003 are headings. We normalized signs, joined wrapped labels, and transcribed the density fraction in 005 with a slash
- All eight photographs have ruled grids and Chinese headings. Case 002 contains nine of the 13 negatives. This small, deliberately selected sample cannot establish typical camera accuracy or performance on unruled tables

The [checks](test_photos48.py) verify the input lock, printed arithmetic, source identities, and overlap through collection 47. No crop matched any of 6,099 earlier image hashes. No sequence of target values matched any of 5,588 prior references with explicit header counts, including proportional rescalings. We also screened repeated rows and checked the two single-row cases separately. Earlier collections used the same public archive.

## Rebuild

Extract the `image/chinese_all-line` folder from the [TabRecSet v9 ZIP](https://ndownloader.figshare.com/files/40332520) under `dist/TabRecSet (CurveTabSet)/`. Crop rectangles give x, y, width, and height from the top left. Run from the repository root with Python 3.13 and macOS `sips` 316. The [builder](rebuild.py) checks JPEG and PNG hashes and requires a fresh output directory.

```sh
suite=Tests/PublicFilings/photos48
out=dist/benchmarks/ready48/datasets/photos-test
python3.13 -IBS "$suite/test_photos48.py"
# Optional, with the earlier local datasets
python3.13 -IBS "$suite/test_photos48.py" --prior-root dist/benchmarks
python3.13 -IBS "$suite/rebuild.py" photos-test --sources 'dist/TabRecSet (CurveTabSet)/image' --work "$out"
(cd "$out" && shasum -a 256 -c LOCK.sha256 && shasum -a 256 LOCK.sha256)
```

Two builds produced identical files. The SHA-256 of `LOCK.sha256` is `6ef58fffc1358ca9dc6faea702daee65c8b72dd0e5370fa1788f819e3a00305c`.

[TabRecSet v9](https://doi.org/10.6084/m9.figshare.20647788.v9) by Fan Yang, Lei Hu, Xinwu Liu, Shuangping Huang, and Zhenghui Gu ([2023 paper](https://doi.org/10.1038/s41597-023-01985-8)). We adapted rectangular sections and checked printed values and labels against the photographs. Adapted annotations are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) under the [authors’ license](https://github.com/MaxKinny/TabRecSet#license).
