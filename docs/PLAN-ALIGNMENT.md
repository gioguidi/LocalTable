# Collection 46 experiment

The [previous comparison](ACCURACY-GEOMETRY.md) found 366 amounts one row away from the correct cell. This study tests a specific cause. A caption can sit entirely above the grid produced by the native reader. Restoring it should move every amount by one row without changing the amount, its printed box, or its review flags.

## Changes under test

- **Automatic.** On an unchanged native grid already marked for layout review, verify a single isolated caption independently with local Tesseract. Keep the original text, retain both readings, require review, and abstain if they disagree on a digit, word, or punctuation. Case and accent differences may pass. No extra scan time is allocated
- **Manual.** On one eligible unedited image, let the user compare the first and last amounts with the picture and choose whether to add a heading or remove a completely empty row before the data. Keep the original positions for verification and require a second click before writing to Excel. Never count a manual change as a recognition gain
- **Development.** Use collections 44 and 45 to investigate failures. A targeted screen found four eligible native drafts. Re-reading these four recovered a net 94 correct placements. Those selected cases are excluded from evaluation

## Locked test

Use eight fresh public images per group from US annual reports, historical government scans, classroom material, Reserve Bank reports, international reports, and ruled photographs. Include all 1,166 amounts from 35 source URLs. Do not select or correct references based on predictions. Count failures, fallback reads, missing tables, and extra numbers. Keep the primary results even if a repeat does better.

Use the [collection 45 protocol](PLAN-GEOMETRY.md) with the same binary and local model assets for 2.12.0, [the previous branch](https://github.com/gioguidi/LocalTable/tree/3b7890ec73c96c4f411514db5f6fc52aa8bd0bb7), and the frozen candidate. Run sequentially, rotate order by group, then reverse order on the two smallest image digests per group. Resample whole source URLs with seed 220. Check the effect of excluding the leading group and source. Report changes on cases where all three readers succeeded without fallback.

Apply the same [release thresholds](PLAN-ANCHORS.md#release-gates) and the minimum two percentage point improvement over the previous research build. Require positive placement gains after excluding the largest contributor group and no newly unsafe writes, sign, period, or unit mistakes. Keep 2.12.0 if any gate fails. Do not retain automatic changes without positive evidence on new data. No changes to the reader based on these results.

After scoring, exercise every available heading action in a simulated sidebar using saved results, before loading references. Report the highest possible numeric benefit with perfect choices and the cost of wrong choices separately. Do not use a placeholder heading as evidence of correct text or context. Check real insertion and Undo only in a guarded disposable workbook. No human performance claim.
