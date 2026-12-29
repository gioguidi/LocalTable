# Can printed dates and amount alignment recover damaged statements?

**Decide whether the next reader works across publishers.** Use collections through 41 for development. Keep 2.12.0 installed and measure a frozen research build against it. Even if the trial succeeds, require independent confirmation before considering a release.

## What changes

- Give two consecutive annual headings and two distinct columns of printed amounts a chance to resolve an incomplete draft. Check each amount against the underlying ink. Keep separate section labels when the page geometry and the original grid support them. Retain the original when the rows already account for the amounts in order
- Let the ruled reader consider tables with two amount columns or no separate title. Handle a split parenthetical caption conservatively. Never fill gaps from arithmetic or change the default number format
- Keep the existing eight-second recognition budget, mask checks, and secondary verification. Require review of all new reconstructions. The experiment compares the full research branch with the supported release. It includes the earlier heading and ruled-table changes

## Freeze the inputs

The five groups in [collection 42](../Tests/PublicFilings/README.md#collection-42) contain 39 images, 780 printed numeric targets, and 31 source documents. Use no user screenshots. Paper contributes 520 targets. The bank and Canadian groups provide 16 two-period statements and 209 amounts. The seven ruled tables come from two other publishers. Digital financial statements and classroom exercises test for regressions. The selection favors specific layouts and positive numbers. No photographs, native spreadsheet imports, or new OCR predictions were used to select the inputs.

Use the [paired comparison](../Tests/Architecture/README.md) with the same Swift binary, OCR dependencies, optional PP-OCRv5, and Fin model. Freeze the code, reference grids, image hashes, and scoring first. Alternate the order by group and repeat in reverse. Keep all failures. Use warm recognition time excluding preparation and simulated Excel conversion. Measure automatic insertion requests in the simulated host. Resample whole documents 10,000 times with seed 220. Show the paper statements and the other publishers separately, and remove the largest contributing group as a sensitivity check. Treat the second run as a repeatability test.

## Decision criteria

Use the [same targets](PLAN-BODY-GRID.md#decision) in both runs. Require at least five percentage points more correctly placed values, eight points more on paper, five points more with matching context, and two more complete numeric tables out of 39. Require at least 20% fewer unmarked errors, no increase in the rate of correct numbers flagged, no new unmarked sign, period, or scale errors, and no new clean-table or automatic insertion failures. Inspect risk screen changes for actual causes. Target a median of four seconds or less and a 95th percentile of eight seconds or less. Check activation independently of success and avoid broad claims if only a few related layouts improve. Once scored, this collection becomes development data.

### Protocol amendment before the complete comparison

Static review and a synthetic case exposed a sparse second label column that the initial reader could collapse. We also added explicit checks for omitted numbers, changed separators, and shifted signs. We stopped the first comparison of 748dca3 after the digital group and part of the Canadian group. The digital baseline summary and some timings were visible at that point. The fixes used synthetic and earlier development examples only. We preserved the incomplete run separately, retained every input, and restarted both builds in both orders. The partial observations do not count as additional examples.
