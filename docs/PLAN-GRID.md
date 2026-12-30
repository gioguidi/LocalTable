# Can visible spacing put more numbers in the right Excel cells?

Compare [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0), [the previous reader](https://github.com/gioguidi/LocalTable/tree/16872651ff77ec11957e726e824518d4ad6d8497), and [the frozen trial](https://github.com/gioguidi/LocalTable/tree/8133620cb36e67fc10d79798be21d14f4c410280) on 48 new public images. The main question is whether more amounts land at their exact Excel positions than in the previous reader.

## Intervention

The trial independently finds horizontal strips and repeated right edges from the pixels. It compares these to the current single-table draft before final verification. It can recover a compressed heading, a unit line, or an indented first label, or remove an interior spacer with evidence of blank paper. It leaves the original amount strings and their verification crops intact. It samples up to six additional physical crops with local Tesseract. At least three matches across two columns are required. The additional pass has a 0.4 second soft budget. Changed layouts require review. The trial does not lower warning thresholds or change the models, Excel conversion, or write policy.

Development used previous examples, including five deliberately selected failures in collection 46. They cannot establish accuracy. Freeze the code, sample, and references before any recognition on collection 47. Do not select, relabel, or adjust the reader in light of its predictions.

## Comparison

Eight images per group give 1,282 amounts across 36 source URLs. The groups cover US financial reports (120), historical statistics (279), classroom material (201), Reserve Bank scans (130), international reports (375), and photos (177). Two paper groups give 409 targets. Repeated layouts, a shared photo archive, and textbook series reduce independence. This selected sample cannot measure average user performance.

Use the [collection 45 protocol](PLAN-GEOMETRY.md). Verify input hashes, identical local models and Swift binary, and matching scorers. Run sequentially with rotating reader order. Preserve all primary outputs, including failures and fallbacks. Repeat the two lowest image hashes per group in reverse order. Time warmed recognition separately from preparation, conversion, and Excel interaction.

Measure signed numbers with correct percentage scale in the exact reference positions. Count every target. Compare gains, losses, correct placements flagged, wrong or extra numbers left unflagged, strict context, and complete grids. Separate newly placed numbers already available elsewhere from additional typed copies. Count duplicates once per available copy. Use 10,000 resamples of source URLs with replacement and seed 220. Check the effect of excluding the leading group and source. Report automatic insertion eligibility separately from actual Excel usage.

## Decision fixed before scoring

Require at least 60% correct placement overall, 85% US financial, 60% classroom, 35% combined paper, 80% photos, 60% international, and 40% complete numeric grids. Fewer than 20% of correct placements may be flagged. Allow at most 100 unflagged wrong or extra numbers per 1,000 targets. Warm median must be at most four seconds and the 95th percentile below five.

Require at least two percentage points over the previous reader, positive gains versus both controls after excluding the largest contributing group, no lower strict context accuracy, and no new unsafe writes or silent sign, period, or unit mistakes. Investigate risk screens individually. If every threshold passes, repeat the full comparison in reverse order before release. Otherwise keep 2.12.0 installed. Keep the trial available at its frozen commit and remove it from the branch tip if it provides no demonstrated general improvement.
