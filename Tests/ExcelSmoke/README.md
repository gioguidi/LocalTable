# Live Excel smoke test

Run this from the repository root on an idle Mac with Excel installed and Node.js 20 or newer. Save and close your work first. Leave the test workbook alone until the command finishes.

```sh
node Tests/ExcelSmoke/run.cjs --live
```

The test opens Excel if needed. macOS may ask whether your terminal can control Excel. The command stops if Excel already has a workbook or window open. It uses a generated, macro-free workbook under `dist/`. The file may appear in Excel’s recent files. It never uses the clipboard or changes your installed add-in.

A pass requires all of the following.

- Excel stores 5,500, negative $42.50, 12.5%, and zero as numbers with the expected display formats
- Excel preserves a leading zero, a date-like string, and literal `=1+2` text without creating a formula
- A second import into occupied cells stops
- With Auto-insert enabled and Excel highlights off, a simulated missing second reading still marks 5,500 in the pane and requires **Insert anyway**. Excel stores the confirmed figure as a number. Undo restores the original cells and formats
- A simulated image and conversion exercise the sidebar’s **Shift row left** confirmation. Excel stores the shifted 5,500, negative $42.50, and 12.5% in their new cells, and Undo restores the original grid
- **Fix headings** adds a missing heading above a single scanned row only after **Insert anyway**. Excel displays the heading `=1+2` as literal text and preserves the numeric amounts, accounting format, leading zeros, and percentage one row lower. Undo restores the original range
- LocalTable Undo clears the values and restores all original number formats, including an inherited percentage format
- A later edit causes Undo to stop, preserving the changed cell

Before each batch, the automation checks the workbook count, full file path, and a random marker in the worksheet. The command closes only its own test workbook without saving, deletes its temporary directory, and leaves Excel running. If the test is interrupted or the identity checks fail, the disposable workbook may remain open. Its name starts with `LocalTable-` followed by 32 hexadecimal characters.

## Scope

This exercises [LocalTable’s insert and Undo logic](../../Pane/public/excel.js) against real Excel for Mac. A test adapter sends values and formats via Apple Events and reads Excel’s actual cells back. It substitutes a fixed selection, simulated Office.js objects, and explicit quoting for typed strings. It cannot verify the Office.js transport, add-in registration, ribbon, or event delivery. For those checks, follow the [manual walkthrough](../../docs/DEVELOPMENT.md#test-in-excel).

## Simulated workflow

On any platform with Node.js 20 or newer, run the safety checks and exercise the pane without launching Excel.

```sh
node --test Tests/ExcelSmoke/guards.test.cjs Pane/test_pane.js Pane/test_excel.js
```

The tests drive paste, review, insertion, and Undo through the actual sidebar handlers. They use synthetic clipboard events, simulated recognition and conversion, and an in-memory workbook. They also check that a change of selection during recognition stops Auto-insert.
