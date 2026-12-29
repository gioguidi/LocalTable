# Collection 43 photo selection

Use 20 distinct public photographs of printed tables from TabRecSet v9. Keep camera blur, shadow, skew, and perspective. Do not include private records, handwriting in place of printed values, screenshots, receipts, or synthetic degradations. Select from the source annotations and images before any reader run.

- Exclude prior source files and shared parent identifiers. Reject repeated tables or uncertain transcriptions on visual inspection
- Prefer at least three data rows, multiple numeric columns, and quantities rather than serial numbers. Include negatives or percentages and short numeric grids where available. Seek English labels when legible. Retain at least two rows of data and four printed numeric targets per photo
- Rank candidates within each group by SHA-256 of `localtable-43:` followed by the filename stem. Keep one contiguous rectangular excerpt per source. Skip regions that slice a number, require a perspective correction, or would omit explanatory text necessary to distinguish values
- Record the original image hash and the pixel bounds of the selected rectangle. Preserve printed signs, significant zeros, and repeated amounts. Freeze reference grids and output hashes before the first recognition run

These are targeted examples. Their distribution does not estimate the mix of photos people paste into Excel.
