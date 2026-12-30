# Is the current reader ready for 2.13?

Compare [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0), the [previous branch tip](https://github.com/gioguidi/LocalTable/tree/d7c0e93d505256655adaceed6819221c44b05ff1), and the [frozen candidate](https://github.com/gioguidi/LocalTable/tree/dd7853dd880be32dfc327fb36a585e68b4872999). Keep the models, primary timeout, eight-second scan budget, recognition rules, and Excel number conversion fixed relative to the previous reader.

## What changed

The helper can wait at most 0.6 seconds for an existing Vision warmup to finish, using spare time after capture. If starting the warmup fails, the next scan can still use Vision. Fallback results must be marked for review. The sidebar must identify figures without a second check in partial scans, including joined PDF pages. It must keep masks, direct cell imports, and manually restored headings separate. A busy helper must leave the previous preview intact and never retry a clipboard read by itself.

Use focused tests for those cases. Separately, exercise real recognition on the lowest image hash in each of the six **previous** groups from collection 47. Simulate an existing preparation lock released after 0.30 seconds, then one held through the scan. Count placements, fallback use, elapsed time, and simulated insertions. This deliberately creates contention, so it cannot estimate how often users see it. Keep these cases out of the main results.

## Frozen evaluation

Collection 48 has 48 new public images and 1,258 amounts from 37 source URLs. Each group has eight images. US financial tables contribute 149 targets, classroom materials 200, historical statistical scans 318, Reserve Bank scans 143, international digital reports 351, and photographs 97. The two paper groups total 461 targets. Shared textbook chapters, recurring report formats, and a single photo archive limit independence. Preserve printed figures even when rounded totals differ.

Use the [previous protocol](PLAN-GRID.md#comparison). Verify the frozen images, references, local models, Swift binary, and scoring code. Rotate reader order and run sequentially after preparation. Keep all timeouts and fallback results. Repeat the two lowest hashes per group in reverse reader order. Score signed amounts and percentage scales in their exact Excel positions with Automatic conversion and no edits. Count complete grids, correct amounts flagged, wrong or extra amounts left unmarked, strict context, and simulated write attempts. Inspect any new sign, unit, or period risks. Compare paired changes and resample source URLs 10,000 times with seed 220. Do not tune against this sample.

The primary benchmark waits for the preparation lock **between** images. It evaluates ordinary warmed recognition and regressions. Only the separate contention test exercises the new wait deliberately. Recognition time excludes warmup, conversion, and Excel interaction.

## Release decision

Keep the [existing criteria](PLAN-GRID.md#decision-fixed-before-scoring). Require at least 60% placement overall, 85% US financial, 60% classroom, 35% combined paper, 80% photos, 60% international, and 40% complete numeric grids. Fewer than 20% of correct placements may be flagged. Allow at most 100 unmarked wrong or extra amounts per 1,000 targets. Warm median must be at most four seconds and the 95th percentile below five.

Require at least two percentage points over the previous reader and positive gains against both controls after excluding the largest contributing group. Require no decline in strict context, no new unsafe writes, and no new silent sign, period, or unit mistakes. Repeat the full comparison in reverse order before release if every threshold passes. Otherwise keep 2.12.0 installed. Retain independently verified reliability fixes on the research branch without treating them as recognition gains.
