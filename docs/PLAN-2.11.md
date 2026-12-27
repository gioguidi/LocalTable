# LocalTable 2.11 implementation plan

**Test whether one pass over the whole statement can keep amounts on the right row.** The 2.10 candidate remains the development baseline. The supported release is 2.6.1. These are proposed experiments and decision criteria for 2.11.

## Why start with rows

The [2.10 comparison](ACCURACY-2.10.md#where-the-missing-figures-went) found 817 of 1,001 printed amounts somewhere in the second sample. Only 599 were in the right cell. Among the 218 elsewhere, 164 were in the expected column on a different row. Printed annual reports accounted for 151 of those 164. The first sample showed a similar pattern, with 228 of 328 misplaced amounts in the right column.

A missing section title can shift several rows while leaving the values correctly paired with their labels. A wrapped label can also put a value beside the wrong item. These have different consequences. Keep the existing exact-position score and separately report matches with unique row labels and column headings. Use the answer key only for evaluation. The counts above do not predict how many amounts can be fixed.

## Implementation order

1. **Check safety and freeze the comparison.** Check open GitHub security and quality findings first. Resolve critical issues before changing recognition. Pin [2.10.0](https://github.com/gioguidi/LocalTable/tree/0768a9eb732de5a8d0343dd1d5ea6950189d0949), [2.6.1](https://github.com/gioguidi/LocalTable/tree/v2.6.1), local model files, and scoring scripts. Keep the existing eight-second recognition deadline
2. **Locate the first row that diverges.** Use prior public examples as development data. Separate missing titles, wrapped labels, split tables, genuinely missing figures, and incorrect digits. Count tables as well as affected cells. Start with one financial statement at a time
3. **Build an independent row proposal.** Use positioned words, the vertical positions of amounts, whitespace, and indentation. Reuse the amount rows detected by [table_structure.py](../Pane/table_structure.py). Keep clearly aligned amounts and their source crops fixed. Between these rows, compare possible sequences of standalone headings, single-line items, and wrapped labels while preserving reading order. Include the unchanged layout as a choice
4. **Evaluate before enabling.** Run the proposal alongside the current output after the layout checks in [second_reader.py](../Pane/second_reader.py). Measure how often any proposed layout fixes the table and how often the automatic choice selects it. If the correct layout is rarely proposed, test the existing local structure model as a second source of row boundaries. If the correct layout is usually present, focus on choosing among the layouts
5. **Protect ambiguous tables.** Keep the original result on tied proposals, insufficient time, conflicting units, incomplete evidence, redactions, or unclear column boundaries. Never manufacture a digit, change a sign, infer a blank from a total, or treat a rounded subtotal as an exact constraint. Route every accepted repair through [reviewed_grid](../Pane/statement_grid.py) and require review
6. **Reduce review only where supported.** Measure how many already-correct amounts acquire or lose warnings. Keep warnings for disputed digits, signs, years, and scaling. If the layout experiment succeeds, test a small second pass on disputed crops separately. Keep it only if it adds measurable benefit inside the time budget

## How to decide

Compare every version on the same images. Percentage points refer to the difference between paired accuracy rates. A relative reduction of 30% means 100 errors become 70 at the same denominator.

| Measure | Proposed 2.11 release requirement |
| --- | --- |
| Correct Excel numbers in the printed cells | At least +5 percentage points over 2.10 and +8 points over 2.6.1, with a positive lower bound on both paired 95% intervals |
| Paper scans | At least +10 points over 2.10, with gains in more than one archive |
| Tables with correct dimensions and all amounts in place | At least +5 points over 2.10 |
| Unmarked errors | At least 30% fewer per 1,000 targets than 2.10, counting incorrect positions and extra numbers together |
| Correct numbers flagged | No increase over either comparison build. Aim for 20% or less |
| Automatic insertion | No new incorrect writes on fresh or historical controls. No automatic writes of reconstructed tables |
| Warm recognition time | Median at most 3 seconds, 95th percentile at most 6 seconds, eight-second deadline retained |
| Setup and privacy | Same one-click workflow, local inference, no additional model download or online service |

## Validation and fallback

- Reserve at least 240 new public tables before running the final build. Aim for 120 genuine paper scans from at least three archives, 40 digital reports, 40 photographs including receipts, and 40 teaching examples. Use new issuers and documents. Screen reprints and duplicate grids as well as image hashes. Keep synthetic edge cases separate
- Freeze input hashes, references, source groups, and scoring before inspecting recognition results. Have a second reader verify a sample of the reference grids and all disputed signs, scales, and row breaks against the printed pages
- Compare the unchanged reader, row proposal alone, and any extra crop pass on development data. Freeze one candidate for the new inputs. Run full OCR, Excel conversion, and simulated insertion with all three versions. Rotate the order and repeat it in reverse. Keep both passes visible, count failed reads, and never pool repeats
- Report paired intervals by document or photograph, performance by source, numbers gained and lost, false warnings, unmarked errors, and results after removing the largest contributor. Require the gain to survive removal of that contributor. Report the number of eligible automatic writes separately
- Check both packages, installation integrity, and a disposable workbook when Excel is idle. Verify numeric types, accounting formats, overwrite protection, and Undo. Refresh the README with actual results and limitations
- If gains depend on isolated document templates, drop the extra rules. If the goals are missed, publish the evidence on a candidate branch and leave the supported build unchanged. If all checks pass, merge to main, release, update Homebrew and the installed Mac copy, and verify a local sample scan
