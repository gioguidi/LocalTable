# Import and review tables

[Install on Mac](INSTALL.md) · [Try the sample](../README.md#your-first-import) · [Measured accuracy](ACCURACY-2.12.md)

## Capture the whole table

Include the column headings, units, minus signs, and rightmost digits. Leave a small border and avoid surrounding paragraphs. For detailed statements, capture one section at a time. A single clear screenshot can work better than a dense full page.

Use **From Clipboard** for images and copied tables. A copied web table may include hidden cells. LocalTable checks the selected fragment, leaves hidden positions blank, and falls back to an image or asks for a screenshot when visibility is uncertain. **⌘V** works only if Excel passes the table or picture to the pane. If it does not, click **From Clipboard**.

If the paste includes a PDF and a text copy, the sidebar opens the PDF so you can check the pages. While editing, press **Enter** or **Shift+Enter** to move between editable cells. Both skip redactions. **Escape** returns focus to **From Clipboard** without reading it.

## PDFs and multiple tables

Open or drop a PDF of up to 80 MB that allows copying. A single page opens directly. For a longer document, select up to 20 pages (e.g., `2, 4-6`) and choose **Read pages**. Text and scanned pages can share a file. Opening a PDF file always stops at the preview. Use **Open file** for page selection, since a PDF on the clipboard can fall back to scanning only page one.

Select a table in the picker or use **Stack all tables** to separate blocks by a blank row. **Join matching tables** combines compatible tables on consecutive pages and keeps the first header. Different headings, uncertain boundaries, a gap, or a change between text and scanned input can keep blocks separate. Check the original for skipped pages, repeated headers, subtotals, and page breaks before inserting.

## One-click imports

While LocalTable reads a table, a moving bar and elapsed time show that the scan is running. The bar does not estimate completion. The sidebar stops waiting for recognition after eight seconds per image or selected PDF page. Checking the destination, converting numbers, and writing to Excel can take additional time. You can cancel until Excel starts the write.

Choose a single empty cell and turn on **Auto-insert** before clicking **From Clipboard**. The option resets when you reopen the pane. It also turns on **Stack all tables**, which you can turn off. Opening the ribbon button never starts a scan.

Auto-insert stops when the reader reconstructs the grid. Compare each column with its heading and choose **Insert table** when the preview looks right. The sidebar can require this check even when no individual cells are marked.

LocalTable checks the destination again before writing. It stops if the selection changes or the target includes occupied, hidden, filtered-out, merged, or protected cells. An inherited number format that could hide a label or misrepresent an amount also pauses Auto-insert. Choose a visible, empty area with General formatting, or insert manually to reset conflicting formats to General. Undo includes those format changes. On a shared sheet, another edit can still land between Excel’s last check and the write.

The version printed below **Insert table** identifies the sidebar loaded in this Excel pane. After an update, reopen Excel to load the new version. Displaying it needs no network request.

## When to review

<table>
<tr><th>Compare two readings</th><th>Choose how much to automate</th></tr>
<tr>
<td width="50%" valign="top" align="center"><a href="images/compare.png"><img src="images/compare.png" width="320" alt="The sidebar prioritizes a red cell where Vision read 350 and Tesseract read 850"></a></td>
<td width="50%" valign="top" align="center"><a href="images/preferences.png"><img src="images/preferences.png" width="320" alt="Dark-mode sidebar with Auto-insert, Keep formatting, Stack all tables, and Import preferences"></a></td>
</tr>
<tr><td>In this example, the readers disagree on the first digit. Check the original before choosing 350 or 850.</td><td>Even with Auto-insert enabled, the conflict pauses the write. Open <b>Import preferences</b> to control highlights and saved corrections.</td></tr>
</table>

These examples show the 2.6.1 sidebar with simulated readings. Auto-insert starts off.

| Status | With Auto-insert enabled | What to check |
| --- | --- | --- |
| 🟢 **Ready** | Can insert | No unresolved conflicts were detected. Verify critical figures |
| 🟡 **Check** | Can insert | Inspect yellow cells, headings, and column alignment |
| 🔴 **Review needed** | Waits for you | Inspect conflicting figures, failed checks, and incomplete scans. Opened PDFs always pause for manual review |

**Check the year above each column.** LocalTable can rebuild rows around wrapped labels or split a combined column of figures. It asks you to review these repairs even when individual readings agree. A number can have the right digits and still sit in the wrong year. A dotted mark on a column heading points to a possible joined value or a disagreement about a year, currency, percentage, or scale. Compare the entire column with the original. If much of the grid is shifted, capture a smaller section with its headings.

**Review one column.** When three or more figures need attention in the same column, choose **Review column**. LocalTable offers the column with the most red figures first. The number in parentheses counts the figures still to check. Compare each with the original. Choose **Show all choices** to return to the full list. Finishing the column takes you to any remaining issues.

**Start with the red ! cells.** They can indicate conflicting numbers, a failed check, or a figure that only the second reader saw. **Review choices** shows the available crop and alternate readings. Use **Figures** or **Labels** to focus on one kind of uncertainty when both occur. **View resolved** lets you inspect or change readings that LocalTable settled automatically.

**Check cells with only one reading.** In 2.12.0, a dotted line may be the only indication that an individual number missed its check. In the 2.13 research build, an unchecked figure also turns orange and requires confirmation, even on a later page of a joined PDF. Compare it with the original, edit it if needed, or choose **Insert anyway** to keep it. There is no alternate value to choose. A numbered caption above a recovered table can stay dotted while the entire layout requires review.

By default, Excel highlights unresolved figures and number warnings in yellow. A green result cannot rule out an error shared by both readers.

For example, one reader might see `6,341` and another `6.341`. In **Automatic** mode, LocalTable can resolve that difference when Apple Vision and [PP-OCRv5](INSTALL.md#optional-third-reader) agree on the comma, other amounts in the column support it, and conversion confirms the exact signed integer. A disagreement about the digits or sign still needs review.

A table border can look like a vertical bar beside a number. When the only difference is a detached bar, another reading agrees, and Excel conversion confirms the value, **View resolved** may show the decision. Check the alignment before inserting. If two crops include a possible border and the original number is restored from the full image, the cell stays highlighted for review.

If two readers give different plausible numbers (e.g., `14` and `(14)`), the pane suggests a value and waits for you. Unresolved separators, mixed percentage conventions, and unexpected numbers stored as text also pause Auto-insert. For stacked tables, check every flagged table. Choose **Insert anyway** only if you want to keep the flagged values. You can edit the draft without scanning again.

A wrapped date or a caption split across columns can move every amount into the wrong period. On a photo, a clipped border can also look like a blank row. Look for an unexpected gap above the first item, then compare the last row with the original. Rebuilt grids require manual insertion. Check rebuilt dates, missing rows, and table boundaries. Disputed amounts cannot confirm one another. A spelling change can also pause insertion, even in a short heading or a middle column.

### Experimental review controls

These controls are limited to the research branch. The supported Homebrew release remains 2.12.0.

When several disagreements involve the same kind of change, **Review choices** can narrow the list (e.g., **Review 3 separator differences**). Compare the crop with the row label, cell address, and period. Check that the column uses the same convention throughout. Choose **Show all** to return to the remaining issues.

When a **Keep** button is visible, focus the comparison panel and press **K** to keep that one proposed reading. If part of the comparison is offscreen, the first press scrolls to it. When a caution blocks the shortcut, compare the two readings directly or edit the cell. Grouping differences never approves a group of figures.

### Fix a missing heading

Use **Fix headings** on the research branch when the picture has a caption above the grid that the preview missed. A single missing line can leave all the numbers one row too high. If only one value is in the wrong place, edit the cell instead.

1. Open **Fix headings** before editing any cells. Compare the first and last amounts with the picture. The panel shows their proposed row numbers and includes close-ups when available
2. Set **Insert above row** to the first row that should move down. Leave it at 1 for a title above the whole table. For a missing line of units below two rows of headings, enter 3. Type the exact missing text and choose **Preview new heading**. The text goes in column A of the preview as literal text. Rows above your choice stay in place
3. If the preview instead has an extra empty row before the amounts, leave the caption box empty. Choose **Preview removing blank row** only when that row is missing from the picture. This option is available only for an empty row without conflicting readings, marks, or source formatting
4. Compare the proposed first and last positions again. **Reset shift** cancels the change. To accept it, choose **Insert table**, then **Insert anyway**. Use **Undo** in the sidebar to reverse the last insertion before making further changes in Excel

In this synthetic example, both readers agree on every cell they found. They still missed **Revenue by region** at the top. Restoring it moves North from row 2 to row 3 and Total from row 4 to row 5. The editable grid below shows the original positions so you can compare them.

<a href="images/heading-preview.png"><img src="images/heading-preview.png" width="374" alt="Research sidebar with a synthetic Revenue by region image, the proposed heading in A1, first and last row moves, and Reset shift"></a>

This control is for a single, unedited image with numeric data. Masked cells, alternate title choices, or a previous correction can make it unavailable. The original grid and its arithmetic checks keep their original row numbers. Verify totals against the picture and apply only one layout change per import.

### Fix a shifted row or column

On the **research branch**, you can preview one shift on an unedited image containing a single table. Use it only when the picture confirms a misplaced gap. Blank cells can be intentional (e.g., a heading above several years).

1. Select the empty cell where the first value should go. Choose **Shift row left** or **Shift column up**. Press **Shift+Tab** from the cell to reach the controls by keyboard
2. Read the list of moves. For example, if B3 is blank and the amount in C3 belongs in B3, a left shift moves C3 into B3, D3 into C3, and so on. The last cell becomes blank. The addresses refer to the preview
3. Check labels, years, and totals against the image. The source grid and arithmetic checks stay in their original positions. **Reset shift** cancels the preview. Editing or changing the number format also cancels it
4. Choose **Insert table**, then **Insert anyway** after checking the preview. The moved amounts retain their numeric types, percentage settings, and cell warnings

You cannot combine a shift with a masked cell, a manual format override, a changed reading, or another shift. For a missing column or several misaligned rows, crop the table again.

## Numbers, formatting, and corrections

**In 2.12**, the reader can restore a caption above the table or separate amount columns even when there are no year headings. Check the first amount after every heading. If “Expenses” is above “Freight” in the image, the shipping cost belongs beside “Freight”. Check the last amount in each column too. Rebuilt grids still require review.

Confirm the scale and decimal separator before accepting suggestions. A missing quantity stays blank. If the printed subtotal differs from the sum, compare each figure with the source before changing it. The source may contain rounded amounts or an error.

In a financial statement, check that a shared title sits above the correct groups of years. If the years appear twice (e.g., under Sales and Income), compare the first and last figures in **each** group. If a number appears with a dollar sign on each side, check whether the second sign belongs to the next column. LocalTable keeps the printed reading available for comparison.

- **Numbers → Automatic** interprets separators within each table and separates evidence by currency and unit. A lone `1,234` can remain text. Choose **US** for `1,234.56`, **European** for `1.234,56`, or **Keep as text** for identifiers. You can choose before or after scanning. The choice applies to all tables in the pane until you change it or close the sidebar
- **Thousands separators** can be ambiguous even when the totals agree. For example, both `1,250 + 2,500 = 3,750` and `1.25 + 2.5 = 3.75` balance. For some annual statements, debit and credit tables, and payment schedules, LocalTable proposes grouped amounts and asks you to check the scale. It never creates a missing figure from the total
- **Quantities and hours** can use the thousands separator in a product comparison when several products show grouped unit counts and consistent dollar prices. Per-unit measurements and rates stay separate. For an ambiguous entry, check the source before choosing a convention
- **Keep formatting** approximates headers, fills, rules, indentation, and number formats. With this option off, numbers in General cells still retain printed grouping, decimal places, and parentheses for negatives. Compatible number templates keep their own formatting. Recognized currencies and percentages keep their units in either mode. **Fit widths** resizes entire worksheet columns and may affect data outside the inserted range
- **Remember corrected labels** reuses an edited label after a manual insert when the original label, heading, and column match. It excludes numbers and recognized currency and scale labels. Click **Forget corrections**, turn the option off, or close the pane to forget the edits
- **Redactions** detected as solid bars are left blank. Never rely on OCR to sanitize a document. Inspect the source before sharing the resulting sheet

**Fractions and stray vertical lines.** When reading an image, LocalTable pauses auto-insert for a fraction or short date (e.g., `12/7`) and for a vertical bar at a cell edge. Check the row against the original. In particular, OCR can collapse the space between a whole number and a fraction.

**Rounded figures are allowed.** Three items printed as `33` can legitimately total `100`. LocalTable allows half a unit in the last displayed place for each term and for the total. It never fills in a missing value by subtracting the other rows. Editing a value or changing the number format reruns the checks on the values Excel would receive, without repeating OCR.

**Check separators** shows the original text and the proposed Excel value (e.g., `B2  6,325 → 6325`). A scanner may leave a gap after a decimal point. If other numbers clearly establish the convention, Automatic can also suggest `7.3%` for `7. 3%`. The preview keeps the original text editable. Both kinds of proposal require your confirmation before insertion.

**A separator can change the amount by 1,000×.** If a column mixes `12,345` and `12.345`, compare the flagged cells with the image before selecting a convention. An explicit number setting can change the scale of every table in the import. If you see **Image fallback**, Tesseract supplied the initial table without Apple Vision. Check the draft carefully or retry when Vision is ready. If the sidebar says Vision is still preparing, wait a few minutes and start a new scan. LocalTable will only read the clipboard again when you ask. Auto-insert waits on fallback scans and on tables with potentially missing or shifted columns.
