# Test plan for 2.16

Keep [2.12.0](https://github.com/gioguidi/LocalTable/releases/tag/v2.12.0) installed until a candidate passes on both runs. The [last experiment](ACCURACY-2.15.md) restored one missing title but also shifted two damaged tables. Test whether checking the numeric rows first prevents those errors and allows more damaged layouts to be recovered.

## What changes

Derive the numeric columns from repeated right edges on the page. Match the first, interior, and last complete amount rows, then check the intervening rows against the same column mapping. A section heading can separate amounts. An unexplained gap, a missing figure, or two amounts sharing a cell should prevent the change.

Use that evidence twice.

- Before verifying individual cells, recover missing periods and labels or remove an extra label or currency column only when existing headings, amounts, signs, labels, and section order survive. Recheck the new crops and require layout review
- After verification, require independent support from the body before adding a missing caption. Keep the existing checks, warnings, and crop evidence attached to their amounts

Use only bundled readers and system frameworks. Do not infer digits from arithmetic, silently join wrapped titles, or use reference labels to choose a layout. Count the initial preview, including its errors, even when a manual adjustment is available.

## Decision criteria

Changes are relative to the signed 2.12.0 baseline on the same images. Percentage points measure an absolute difference between two percentages.

| Metric | Minimum | Stretch |
| --- | ---: | ---: |
| Typed amounts with verified grid context | +5 points | +10 points |
| Typed amounts at printed positions | +3 points | +10 points |
| Placement on historical paper scans | +5 points | +15 points |
| Tables with exact dimensions, every figure correct, and no extra numbers | +3 points | +5 points |
| Unmarked wrong and extra numbers per 1,000 targets | 15% fewer | 30% fewer |
| Correctly placed figures marked for review | No higher share | 20% lower share |
| Median warm recognition time | ≤3 seconds | ≤2 seconds |
| 95th percentile warm recognition time | ≤6 seconds | ≤5 seconds |

Require a positive lower bound of the paired 95% interval for each of the first three measures. Require gains on at least two of the three paper archives and inspect the result after removing each archive. If one archive accounts for the benefit, repeat on fresh sources before shipping.

Reject any newly erroneous automatic write, any automatic write of a rebuilt or layout-review table, and any newly introduced unmarked sign, period, or scale error. Inspect possible errors in the original images. Retain the eight-second reader budget. Report incomplete verification, timeouts, failures, and fallback use. Count simulated writes separately from live Excel checks.

## Method

1. Develop on collections 35, 36, 37, and 38. Freeze the [association rules](../Tests/PublicFilings/ASSOCIATION.md), the existing [placement scorer](../Tests/PublicFilings/independent.py), preview replay, model assets, and code before testing
2. Use collection 39 with 120 new public images from at least 80 documents or photographs. Include 32 McGill, 14 FRASER, and 14 Census paper scans, 20 digital reports, 20 course tables, and 20 photos including receipts. Check image hashes, identifiers, source keys, and normalized reference grids against available earlier archives
3. Use only pixels for the reader. Rotate the first reader by group and reverse the order for the second pass. Keep every failure in the denominator. Analyze Automatic first and forced US conversion separately. Test the native PDF and copied cell paths outside the image score
4. Calculate paired intervals with 10,000 resamples of documents or individual photographs and seed 220. Check sensitivity to grouping photographs by source. Keep all pages from a McGill report in the same cluster. The [additional page rule](../Tests/PublicFilings/scans39/alternates.md) allows up to four pages per company. Repeated reads do not increase the number of sources
5. Compare saved candidate scans in both panes, retaining layout warnings and removing only the extra preview metadata for 2.12. A separate randomized human study is needed to claim faster review. Target a 25% reduction in correction time with no increase in final errors

Once seen, collection 39 can serve as regression data. Further tuning needs a new independent test set.

## What better row alignment could recover

After scoring, run [the alignment diagnostic](../Tests/PublicFilings/alignment_limits.py) on each reader and pass. With access to the answers, allow one vertical shift per table, then allow gaps between entire rows while preserving order. Keep the same columns and ignore any numbers outside the scored body. Compare with the count available anywhere in that body. These are optimistic limits for the saved numbers, including possible matches by chance. They neither measure deployed accuracy nor select a layout.
