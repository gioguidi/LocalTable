# Collection 44 experiment

Test whether locating the first amount row and repairing a heading improves correct placements on new tables. Compare the supported [2.12.0](https://github.com/gioguidi/LocalTable/tree/v2.12.0), the preceding [research build](https://github.com/gioguidi/LocalTable/tree/44ff1576353f07c21566219ac651ac2168097da5), and the [frozen candidate](https://github.com/gioguidi/LocalTable/tree/be6369bc44b3745e2b59f261f2c5f85282d00585). Keep the Excel add-in and models local. Do not change the default release without passing the gates.

## Development

Use collection 43 for development only. Stop expanding the layout rules below a net three-point improvement on the 2,956 known positions. Keep the candidate small even above that threshold. Require printed support in two recurring amount columns across at least three rows. Try a single missing caption, unit, or wrapped phrase when earlier strategies have no verified revision. Abstain on conflicts. Carry forward cell decisions and masks, require review, and allow eligible joined titles to be split again.

Check OCR agreement, layout evidence, and numeric ambiguity separately before considering fewer flags. A development trial with up to six additional crop reads per image must preserve every previously correct position. No changes to the warning thresholds, insertion policy, or recognition models qualified. Evaluate the new keyboard and grouped review controls separately using synthetic UI tests.

## Primary comparison

- Freeze the three staged readers, scoring code, and [300 previously unused public images](../Tests/PublicFilings/README.md#collection-44) before the first holdout read. Pass only pixels to the recognizer. Use the same native binary, optional PP-OCRv5, Fin model, and Automatic conversion. No learned edits or user choices
- Run one reader at a time and rotate their order by group. Include all 5,674 targets, timeouts, missing tables, and fallback outputs. Report warmed recognition separately from process preparation, recovery waits, conversion, and Excel interaction. If every gate passes, require a second full comparison in reverse order before release. Otherwise check repeatability separately on the two lowest SHA-256 image digests per group, reversing build order. Never substitute repeats
- Compare each build on the same images. Count correct signed and percentage-scaled numbers at the required Excel positions. Separately report matching values anywhere in the numeric body with multiplicity, answer-key row shifts, correct numbers with a matching row label, strict context including headings and units, and complete tables. The last three answer different questions. Keep missing axes in the primary denominator
- Report wrong and extra numbers without an OCR cell flag per 1,000 targets, correct numbers flagged, and results including numeric warnings. Count distinct marked cells as a proxy for review effort. It cannot measure clicks or time saved. Report simulated automatic writes and screen for new sign, scale, and period risks against both controls
- Resample whole source URLs with replacement 10,000 times using seed 220. The photos share two archive URLs. Also check the effect of excluding the strongest group and strongest source. Split the receipt cases from photographed tables and the bank cases containing recurring years from the others. Repeated layouts or overlapping financial periods can correlate across reports. This purposive sample does not estimate everyday accuracy

## Release gates

Require at least 50% correct placements overall, 85% for digital financial reports, 60% for classroom tables, 35% for paper (Canadian reports, Reserve Banks, and historical statistics combined), 80% for photos, and 60% for international tables. Require at least 40% of grids with complete numeric placement and no extra numbers. Require no more than 25% of correct placements flagged and at most 100 unflagged wrong or extra numbers per 1,000 targets. Target warmed median at most four seconds and p95 at most eight seconds.

Require positive overall gains against both controls beyond the largest contributing group, no new unsafe automatic writes or silent sign, period, or unit mistakes, and no loss of strict context accuracy. Risk screens can reflect misplaced rows. Treat unresolved new risks as blockers. If any gate fails, keep 2.12.0 installed, publish research separately, and do not adjust the reader on these tables.
