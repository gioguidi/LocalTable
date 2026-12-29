# Test plan for 2.15

Keep 2.12.0 as the supported release until the same candidate clears the minimums on both passes. A title can shift a whole table by one row while the labels stay attached. A missing unit can leave every digit in the expected cell and still change what the numbers mean. Test for both failures.

## What changes

Complete the 2.12 verification pass first. Compare competing layouts against the original amounts, dates, scale cues, and flagged readings. Test separately cropped unit rows, missing captions, and a reversible title break. Keep layout changes in review, count the default layout only, and never assume the user chooses the correct alternative. Compare the two standalone table models on the three development collections only. A model that breaks more correct dimensions than it fixes stays out of the reader.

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

1. Develop on collections 35, 36, and 37. Freeze the [association rules](../Tests/PublicFilings/ASSOCIATION.md), the existing [placement scorer](../Tests/PublicFilings/independent.py), preview replay, model assets, and code before testing
2. Use collection 38 with 120 new public images from at least 80 documents or photographs. Include 32 McGill, 14 FRASER, and 14 Census paper scans, 20 digital reports, 20 course tables, and 20 photos including receipts. Check image hashes, identifiers, source keys, and normalized reference grids against available earlier archives
3. Use only pixels for the reader. Rotate the first reader by group and reverse the order for the second pass. Keep every failure in the denominator. Analyze Automatic first and forced US conversion separately. Test the native PDF and copied cell paths outside the image score
4. Calculate paired intervals with 10,000 resamples of documents or individual photographs and seed 220. Check sensitivity to grouping photographs by source. Repeated reads do not increase the number of sources
5. Compare saved candidate scans in both panes, retaining layout warnings and removing the new preview metadata for 2.12. A separate randomized human study is needed to claim faster review. Target a 25% reduction in correction time with no increase in final errors

Once seen, collection 38 can serve as regression data. Further tuning needs a new independent test set.

## What better row alignment could recover

After scoring, run [the alignment diagnostic](../Tests/PublicFilings/alignment_limits.py) on each reader and pass. With access to the answers, allow one vertical shift per table, then allow gaps between entire rows while preserving order. Keep the same columns and ignore any numbers outside the scored body. Compare with the count available anywhere in that body. These are optimistic limits for the saved numbers, including possible matches by chance. They neither measure deployed accuracy nor select a layout.
