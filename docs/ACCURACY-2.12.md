# LocalTable 2.12 evaluation

## Release criteria

We set these limits before testing collection 35, carrying forward the [previous release objectives](PLAN-2.11.md) and moving the comparison forward one version. Both runs must support promotion. This is a joint decision. A gain in one category cannot compensate for more unsafe writes.

- Gain at least five percentage points on 2.11 and eight on 2.6.1 for exact numeric placement in Automatic mode. Both paired 95% intervals must exclude zero on the positive side
- Gain at least ten points on 2.11 across the three paper collections combined, with improvement in at least two archives
- Improve the share of tables with correct dimensions and all target figures in place by at least five points over 2.11
- Reduce unmarked incorrect and extra numbers per 1,000 targets by at least 30% from 2.11, with no increase over either reader in the share of correct numbers flagged
- Allow no new incorrect automatic writes and no automatic writes of reconstructed tables
- Keep the median warm read at or below three seconds and the 95th percentile at or below six, retaining the eight-second recognition budget and existing local workflow

## What changed

The [new grid detector](../Pane/ink_grid.py) looks at the pixels before it assigns words. It measures the horizontal strips of print in two ways. One counts rows across the whole page. The other finds the centers of short lines in narrow vertical slices, so slightly tilted rows can still be separated. Gaps that repeat across several rows suggest column boundaries. A caption can span those boundaries. There is no requirement for years in the heading.

The detector competes with the existing layout. It must recover missing content, keep at least as many apparent figures, and give every observed line one destination. It leaves an equally supported but conflicting result alone. The selected crops go to the existing second reader. An ink pattern can still be ambiguous, especially when headings are stacked or labels wrap. Every rebuilt table requires manual insertion. LocalTable does not derive values from a total.

### What we left out

We tested two alternative local structure models on the 240 previous images in [collection 34](../Tests/PublicFilings/README.md#collection-34). A shape match means the row and column counts agree, including captions. This is a prerequisite for exact placement of the whole grid. It says nothing about whether the digits are right.

| Development measure | [SLANet_plus](https://huggingface.co/PaddlePaddle/SLANet_plus_onnx/tree/7dbe640e127602bf506815e822c09758de73c482) | [RT-DETR-L wireless](https://huggingface.co/PaddlePaddle/RT-DETR-L_wireless_table_cell_det_onnx/tree/94c021be206064f0136ef1383fbd4b68b168fa61) |
| --- | ---: | ---: |
| Valid grid with correct dimensions | 94/240 | 100/240 |
| Shapes fixed / broken if every valid proposal replaced the preview | 12 / 51 | 13 / 22 |
| Fixed / broken after confidence and text coverage checks | 1 / 5 | 4 / 4 |
| Warm median CPU inference | 109 ms | 1,427 ms |
| Model size, decimal MB | 7.8 | 129.4 |

The existing 2.11 preview matched 138 shapes. The model experiment compared boundaries against saved text positions without rerunning recognition on those model crops. The larger model also exceeds the 120 MB limit for a single model. Neither model ships in the add-in. There are no new production dependencies, downloads, or network calls.

We also screened a warning rule using agreement between a value, a second crop, and a third reader on 4,668 archived cases. Removing 40 warnings would have hidden four wrong figures and two numbers on blank cells. A stricter follow-up removed only eight warnings across four images. We designed it after seeing those failures, so it has no independent validation. We kept the existing warning policy.

### Development checks

A trial on 41 deliberately selected older tables with difficult layouts went from 16 to 429 correct placements out of 918. The new reader gained 421 positions and lost eight. Unmarked wrong numbers at target positions fell from 143 to 100. Some new mistakes were unmarked even though the total fell. Neither build automatically inserted any of these tables. Selection depended on proposed changes, so these numbers cannot estimate the benefit on new documents.

On a separate set of 67 earlier safety cases both versions placed 836 of 845 amounts correctly and produced the same 60 simulated writes. There were no incorrect numeric writes. One existing label used `x` for `×`. All seven rebuilt tables remained in review. The live Excel test on a disposable workbook checked numeric types, visible formats, protection against overwrites, Undo, and preservation of edited cells. It exercised the Excel adapter separately from the image benchmark.
