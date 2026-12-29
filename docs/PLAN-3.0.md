# LocalTable 3.0 architecture pilot

**Keep 2.12.0 installed.** This pilot tests whether reconstructing headers from their printed spans can reduce displacement while preserving digit checks. Its 39 images are too few to authorize a release. The reader and the existing [placement](../Tests/PublicFilings/independent.py) and [association](../Tests/PublicFilings/ASSOCIATION.md) measures are frozen before the comparison.

## Design

- Diagnose boundary errors on twelve seeded development examples from collection 39 using the [same crop reader](../Tests/Architecture/geometry/README.md). Never pass manual cuts or reference answers to the candidate
- On new inputs, compare 2.12.0 with the research branch including the new source layout and independent digit verification. Both use the same local binary and model assets. Every reconstructed table requires review. Preserve the printed number, even when it conflicts with a rounded total
- Evaluate every image in collection 40, including failures. Use eight digital reports, eight Canadian scans, eight bank scans, seven Census scans, and eight course tables from 30 source documents. Use single-table images. The pilot excludes camera photos, private data, native PDF imports, and copied cells
- Alternate the first reader by group, then reverse the order. The second pass tests repeatability. Do not double the sample size. Time recognition after preparation with an eight-second service budget. Score the actual Automatic preview via the simulated Excel host. Check simulated insertion in both number modes
- Count numeric values only at the reference position with the correct sign and percentage scale. Track wrong and extra unmarked figures, flags on correct numbers, and exact dimensions with all amounts and no numeric extras. Check context with the unchanged conservative proxy, retaining unresolved values in the denominator. This cannot verify every heading span. Check changed outputs and concentrated gains by source. Group by document with 10,000 paired resamples, seed 220

## Targets versus 2.12 on identical images

| Metric | Minimum | Stretch |
| --- | ---: | ---: |
| Correct placement | +5 points | +15 points |
| Correct placement on paper | +8 points | +20 points |
| Correct with verified context | +5 points | +15 points |
| Complete numeric tables | +5 points | +15 points |
| Unmarked errors per 1,000 targets | 20% fewer | 50% fewer |
| Share of correct values flagged | No increase | 30% lower |
| Warm median | ≤4 s | ≤3 s |
| Warm 95th percentile | ≤8 s | ≤5 s |

Require no new unmarked sign, period, or scale errors, no erroneous automatic inserts, and no loss of clean-table reliability. Report timeouts, fallback reads, and incomplete verification. Confirm any promising change in a larger independent collection with broader sources and human review before shipping. Once scored, collection 40 becomes development data.
