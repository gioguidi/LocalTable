# Automatic recognition holdout

These five synthetic screenshots contain 199 cells, including labels, headers, and deliberate blanks. They were generated independently of recognition output and contain no personal or workbook data.

| Image | Contents | Shape |
| --- | --- | --- |
| budget | US currency, signed changes, and accounting negatives | 8 × 5 |
| invoices | Italian euro amounts, taxes, and identifiers with leading zeros | 8 × 5 |
| financing | Cash flow schedule with zeros, blanks, and parentheses | 9 × 5 |
| trains | Nonfinancial timetable with times, empty fields, and a dark header | 7 × 6 |
| spreads | Borderless rates and signed changes in basis points | 8 × 4 |

Each matching JSON file stores the expected text as a two-dimensional array named `cells`. Compare exact strings in the original positions before converting them to numbers in Excel. Keep the expected answers separate from any recognition request.

Run `swift generate.swift` in this folder on macOS to regenerate the files. The renderer verifies each string fits within its cell and checks the decoded image for visible ink, blank cells, and margins. The inputs and styles are fixed. Font rendering may differ across macOS versions.
