# Independent rows and columns for ruled tables

**Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed.** The new local reader improves placement on a subset of ruled Census tables. The broader comparison still misses the [release criteria](PLAN-BODY-GRID.md). All testing used public images or synthetic grids and a simulated Excel host.

[Per-image scores](ACCURACY-BODY-GRID.csv) · [Frozen source](https://github.com/gioguidi/LocalTable/tree/4f620db83ab7cda9e1367dcf879f66e7eedfefc4) · [Public sources](../Tests/PublicFilings/README.md#collection-41) · [Reproduce the comparison](../Tests/Architecture/README.md)

## What changed

The [reader](../Pane/body_grid.py) estimates tilt from long lines across the page, then measures the vertical dividers and horizontal bands of ink in the numeric area. It follows partial rules through the headings to distinguish a shared heading from separate years underneath. It assigns the OCR observations to those regions before checking the figures against the original pixels. It does not derive amounts from totals. The Excel workflow, local models, and eight-second service budget stay the same.

This route targets a single ruled table with a visible title and at least three numeric columns. It requires three dense rows, a change in dimensions, and one destination for each positioned observation. Redaction checks can veto the change. Every accepted reconstruction goes to review. Where evidence is insufficient the existing readers run. This comparison tests the whole research branch against 2.12.0, including changes from [earlier experiments](ACCURACY-3.0.md).

## Results

The same 39 images supplied 740 numeric targets from 30 source documents. Both builds used the same Swift binary, OCR assets, and optional models. Within each group the first reader alternated, then the order reversed on the repeat. A repeated reading does not create another independent example. Times exclude initial preparation, preview conversion, and the simulated insert. The Mac was busy during the first pass, particularly during the digital and Canadian report groups. We retained the slow reads and failures.

| Measure | 2.12 first | New first | 2.12 repeat | New repeat |
| --- | ---: | ---: | ---: | ---: |
| Correct typed values in place | 224/740 (30.3%) | 324/740 (43.8%) | 229/740 (30.9%) | 324/740 (43.8%) |
| Correct on paper | 46/481 (9.6%) | 145/481 (30.1%) | 50/481 (10.4%) | 145/481 (30.1%) |
| Correct with verified context | 76/740 (10.3%) | 82/740 (11.1%) | 76/740 (10.3%) | 104/740 (14.1%) |
| Complete numeric tables out of 39 | 8 | 10 | 9 | 10 |
| Complete including text and headings | 1 | 0 | 1 | 1 |
| Wrong or extra numbers without cell warnings | 74 | 60 | 75 | 60 |
| Correct values flagged | 28/224 (12.5%) | 86/324 (26.5%) | 30/229 (13.1%) | 61/324 (18.8%) |
| Images with full secondary checks | 22 | 22 | 23 | 23 |
| Read failures | 0 | 1 | 0 | 0 |
| Median recognition | 3.720 s | 4.774 s | 3.027 s | 2.905 s |
| 95th percentile | 7.623 s | 7.770 s | 6.386 s | 6.537 s |

| Measure | 2.12 first | New first | 2.12 repeat | New repeat |
| --- | ---: | ---: | ---: | ---: |
| Digital reports | 106/117 (90.6%) | 107/117 (91.5%) | 107/117 (91.5%) | 107/117 (91.5%) |
| Canadian reports | 29/109 (26.6%) | 33/109 (30.3%) | 33/109 (30.3%) | 33/109 (30.3%) |
| Bank reports | 13/88 (14.8%) | 13/88 (14.8%) | 13/88 (14.8%) | 13/88 (14.8%) |
| Census scans | 4/284 (1.4%) | 99/284 (34.9%) | 4/284 (1.4%) | 99/284 (34.9%) |
| Classroom tables | 72/142 (50.7%) | 72/142 (50.7%) | 72/142 (50.7%) | 72/142 (50.7%) |
| All except Census | 220/456 (48.2%) | 225/456 (49.3%) | 225/456 (49.3%) | 225/456 (49.3%) |

The two placement gains were **13.51 and 12.84 percentage points**, exceeding the five-point target. On paper they were **20.58 and 19.75 points**, exceeding the eight-point target. The 95% paired intervals for overall placement were +0.85 to +28.38 points and 0 to +27.78 points. We resampled the 30 documents 10,000 times with seed 220. Shared publishers and recurring layouts limit the independence of these observations. Removing the Census group leaves a gain of five numbers on the first pass and zero on the repeat.

The gains in verified context were only 0.81 and 3.78 points. The context check could establish a unique link for 105 targets in each release run and 111 and 133 targets in the candidate runs. A low count can indicate either lost information or an ambiguous match. The unmarked error reduction reached 18.9% and 20.0%. The correct-value flag rate rose in both runs. Complete numeric tables increased by two on the first pass and one on the repeat. This missed the requirement of two additional complete tables in both orders. The first median also exceeded four seconds.

Every returned Automatic preview required review. No simulated insert occurred in either mode, so these results cannot quantify the safety of unattended writes or time saved editing in Excel.

## Did the detector find the right cells?

We marked the numeric regions on the seven Census scans after freezing the reader and before inspecting their predictions. The [boundary comparison](../Tests/Architecture/geometry/README.md#supplemental-comparison-on-ruled-scans) checks pre-verification regions in a separate run with the optional model disabled. A physical match must cover more than half the manual region with a unique destination. The stricter overlap test requires the intersection to cover at least half the combined area.

| Seven Census scans, 284 targets | 2.12 | New reader |
| --- | ---: | ---: |
| Physical matches | 158 | 210 |
| Also in the correct column | 158 | 210 |
| Also in the correct row | 2 | 108 |
| Correct row and column with stricter overlap | 0 | 108 |

The [per-image measurements](../Tests/Architecture/geometry/boxes41.csv) show the independent detector supplied the grid for three scans, containing 108 amounts. On those three scans alone, the end-to-end numeric score rose from 4 to **99/108** in both passes. These are selected successes, so the appropriate Census result remains **99/284**. All nine remaining amounts on the three were text in Automatic mode. In a separate check of the stored previews, choosing US separators recovered eight of them. Across all 39 candidate images US mode also increased unmarked errors from 60 to 66 on both passes. The default stays Automatic.

Why did the other four scans keep the existing grid? Two images triggered the solid-bar precaution. On two others the detector could not confidently distinguish widely separated caption fragments from independent headings. Those last two scans already had 102 unique physical matches in the correct columns, all at the wrong row indices. On the [12 older development images](../Tests/Architecture/geometry/boxes39.csv) the detector declined all replacements. Both readers matched 149/319 physical regions, with 72 in the correct row and column.

## What changed in the preview

- **[Silgan](../Tests/PublicFilings/filings41/README.md)**. The first candidate read took 7.77 seconds. It put the units in a different column and marked 22 more correctly placed amounts. All 22 lost context credit. On the repeat the same units and correct amounts matched in both readers
- **[Canada Southern Petroleum](../Tests/PublicFilings/scans41/README.md)**. In the first income statement comparison, the candidate retained 1981, 1980, and 1979 but omitted the Canadian-dollar and June 30 headings. Thirteen positions triggered both the scale and period risk screens. Both readers made this omission on the repeat. On the funds statement the candidate combined the title and currency, displacing a row. We could not isolate the cause of the timing variation
- **[André Perry Group](../Tests/PublicFilings/scans41/README.md)**. One candidate read failed while Apple Vision was preparing. Both builds returned a preview on the repeat. The failed attempt stays in the scores
- **[Planet Fitness](../Tests/PublicFilings/filings41/README.md)**. The heading “Years Ended December 31” appeared in the label column. The newly exposed period risk for 1,071,326 was a header mismatch. The amount was correct under 2023
- **[Census table H](../Tests/PublicFilings/history41/README.md)**. The release dropped the first title line. The new reader restored the title and placed all 24 numbers in their expected cells. Four positions triggered period risks on the first pass and five on the repeat. The amounts match, but the row label 1971 became `1.9 71.` and the footnote on 1959 became an apostrophe. This table passes the numeric test but fails the whole-table test

The risk screens can overlap. They compare evidence at a reference position, including when a different row occupies that position. They are separate from Excel preview warnings. A match with verified context requires a unique label and a matching heading path, unit, and signed amount under the [conservative scorer](../Tests/PublicFilings/ASSOCIATION.md). Missing context remains in the denominator.

## Next experiment

Test ruled statements from unrelated publishers, including two-column reports and examples without titles. Measure coverage separately from correctness where the detector activates. Keep a separate set of redacted examples to ensure a genuine mask always blocks a reconstruction. Check whether a page-wide title can be kept as a separate row without combining distinct units or dates. Evaluate ambiguous commas and decimals on a different set with both US and European conventions. Retain the original number when there is insufficient evidence to convert it.
