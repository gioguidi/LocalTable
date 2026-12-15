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
- LocalTable Undo clears the values and restores all original number formats, including an inherited percentage format
- A later edit causes Undo to stop, preserving the changed cell

Before each batch, the automation checks the workbook count, full file path, and a random marker in the worksheet. The command closes only its own test workbook without saving, deletes its temporary directory, and leaves Excel running. If the test is interrupted or the identity checks fail, the disposable workbook may remain open. Its name starts with `LocalTable-` followed by 32 hexadecimal characters.

## Scope

This exercises [LocalTable’s insert and Undo logic](../../Pane/public/excel.js) against real Excel for Mac. A test adapter sends values and formats via Apple Events and reads Excel’s actual cells back. It substitutes a fixed selection, simulated Office.js objects, and explicit quoting for typed strings. It cannot verify the Office.js transport, add-in registration, ribbon, or event delivery. For those checks, follow the [manual walkthrough](../../docs/DEVELOPMENT.md#test-in-excel).

To run just the safety checks on any platform without Excel, use `node --test Tests/ExcelSmoke/guards.test.cjs`.
