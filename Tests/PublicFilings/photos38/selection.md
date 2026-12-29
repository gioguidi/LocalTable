# Collection 38 sampling plan

Reserve 16 TabRecSet photographs and four CORD v2 receipts from distinct documents. Select using public annotations, the original photos, and previous reference grids. Do not inspect reader output.

- Rank the all-line photos within each group by SHA-256 of `localtable-38:` followed by the filename stem. Skip reused identifiers, reprinted tables, computer screens, sensitive material, handwriting, and uncertain text
- Seek five two-column numeric sections, four wider numeric sections, and three wider examples with negatives or percentages from the Chinese folder. Seek four labeled tables from the English folder. If one group falls short, take the next eligible examples in another
- For CORD, seek two lists of items and two summaries. Start with the test file, then validation, then training shards in numerical order. Work through unused rows in ascending order, preferring items within a receipt. Select consecutive single-line entries with a consistent layout and no obscured prices. Skip periods used to group thousands, which the scorer would mistake for decimals. If a group falls short, use distinct receipts in the other
- Require at least two printed rows containing figures and four numeric targets per photo. Keep one contiguous rectangle per photograph without enhancing perspective or contrast. Preserve signs, blanks, percentages, and printed rounding
- Verify against the photographs. Check prior hashes and grids, compare receipt orders, and exclude unresolved readings before freezing the inputs

The sample covers both short excerpts and labeled layouts. These quotas do not reflect the frequency of each type in actual use.
