# Test the independent row and column detector

**Decide whether reconstructing ruled tables merits a larger trial.** Keep 2.12.0 as the supported release during the experiment. Keep processing local and the eight-second recognition budget. Preserve redaction checks. Require review of every reconstructed grid.

## Freeze before recognition

- Use [the previous pilot](ACCURACY-3.0.md) and older public tables for development. Exclude all private screenshots. Test the interaction between deskewing, printed rules, and heading spans on synthetic grids
- Compare [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0) with the full branch, including the previous pilot’s safeguards. Use the same binary and model assets, with the Fin and optional PP-OCRv5 models available in both builds. Use the [paired procedure](../Tests/Architecture/README.md). Alternate order by group and reverse it once. Freeze code, public inputs, and scoring first. Retain all failures
- Use 39 images and 740 numeric targets from 30 new public documents. The 23 paper scans include seven Census tables, eight Reserve Bank tables, and eight Canadian financial tables. The digital controls include eight annual report tables and eight classroom exercises. Some publishers and layouts recur. No camera photographs or native PDF imports are in this trial
- Use the existing placement, context, completeness, and risk definitions. Measure the warm time to a recognition result, excluding preparation and simulated Excel conversion. Report changes by group and with the most influential publisher removed. Pair by document for 10,000 bootstrap resamples with seed 220. The second pass is a repeatability check, never extra independent data
- Confirm which layouts actually select the new grid and inspect changed cases. Separately compare the 12 archived development examples with manually annotated boxes. The detector can abstain on a redaction, weak rules, short tables, missing titles, insufficient numeric columns, or ambiguous observations. Record abstentions, including when both readers miss the same targets

## Decision

Use the [previously published targets](PLAN-3.0.md#targets-versus-212-on-identical-images) for both orders. Seek at least five percentage points more correctly placed figures overall, eight points more on paper, five points more verified placements, and five points more complete numeric tables. Require at least 20% fewer unmarked errors, no increase in the share of correct numbers flagged, no new unmarked sign, period, or scale errors, and no new clean-table or automatic insertion failures. Target a warm median within four seconds and a 95th percentile within eight.

An improvement confined to one publisher calls for a new cross-publisher sample of ruled scans. Even a strong result here needs independent confirmation before release. After the first comparison, collection 41 becomes development data.
