# Collection 43 experiment

Compare the supported 2.12.0 release with [ea92df7](https://github.com/gioguidi/LocalTable/tree/ea92df7) on 160 previously unused public excerpts. The staged Swift binary and OCR assets are identical. Use Automatic conversion and the same eight-second service deadline. Never send these reference tables to the reader. Registration and input locks precede the first scan.

## Development decision

On the 237 known images in collections 39–42 compare the final pre-verification layout against the best single intermediate grid using the reference convention. Below three percentage points potential, stop. Between three and eight, use a small comparison based on physical evidence. Above eight consider a dedicated selector. The diagnostic found 2,407 placements out of 4,746 before verification and 2,613 with the best available layout, a 4.34 point difference. That supports the lightweight comparison. These counts exclude later crop recognition and Excel conversion.

## Primary comparison

Run both builds on all seven groups, reverse reader order for the repeat, and keep every failure. Two worker processes may run concurrently across different groups. Report elapsed recognition under load, separately from preparation and Excel conversion. Freeze both staged readers, evaluation scripts, and dataset hashes. Count a correct amount only with the right sign, percentage scale, and Excel position. Score unmarked wrong or extra numbers even when insertion is blocked, verified context, complete tables, correct numbers flagged, and simulated writes separately. Automatic results exclude all manual choices. Resample whole source URLs with replacement 10,000 times using seed 220. Group the photographs from the shared archive conservatively. Publishers, recurring designs, and textbook series can correlate across URLs.

Treat the 30 digital filing tables and 40 classroom examples as the everyday group for this exercise. Treat the 60 archival scans, 20 photos, and 10 international tables as stress cases. Preserve printed sources and normalize only the international numeric key for scoring. This mix is targeted and does not estimate usage prevalence.

## Release decision

Require gains of five percentage points overall, eight on paper, five with verified context, and five for complete numeric tables, plus 20% fewer unmarked errors and a 15% relative drop in the correct-number warning rate. Require both passes, no new unsafe inserts, no new silent sign, period, or unit mistakes, and a positive placement gain after excluding the largest contributing group. Target median recognition at most four seconds and p95 at most eight. If the evidence falls short, keep 2.12.0 installed and publish the findings on a research branch. Inspect interventions in separate development tests. Do not mix them into automatic scores.
