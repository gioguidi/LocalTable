import Foundation

public enum Transfer {
    // Keep row delimiters separate from cell values, even after manual edits.
    static func clean(_ raw: String) -> String {
        raw.components(separatedBy: .controlCharacters.union(.newlines)).joined(separator: " ")
    }

    /// Strict frame, typed cells, and an end marker. VBA rejects incomplete replies.
    public static func excel(_ rows: [[String]], numbers: Workbook.Numbers) throws -> String {
        let width = rows.first?.count ?? 0
        guard width > 0, width <= 16_384, rows.count <= 1_048_576, rows.allSatisfy({ $0.count == width })
        else { throw Workbook.ExportError.invalidDimensions }
        var lines = ["LT1"]
        for (r, row) in rows.enumerated() {
            lines.append(try row.enumerated().map { c, raw in
                let value = clean(raw)
                if value.isEmpty { return "B" }
                if let number = Workbook.numericValue(value, numbers: numbers) {
                    return (number.percent ? "P" : "N") + String(number.value)
                }
                guard value.utf16.count <= 32_766 else {
                    throw Workbook.ExportError.longCell("\(column(c))\(r + 1)")
                }
                return "T" + value
            }.joined(separator: "\t"))
        }
        lines.append("END")
        return lines.joined(separator: "\n")
    }

    /// Standalone clipboard mode. Escape formula-like text and Excel's quoted TSV cells.
    public static func clipboard(_ rows: [[String]]) -> String {
        rows.map { row in
            row.map { raw in
                let value = clean(raw)
                let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines.union(.init(charactersIn: "\u{FEFF}")))
                if let first = trimmed.first, "=+-@＝＋－＠".contains(first),
                   // Excel reparses clipboard text. A signed code or quoted
                   // thousands group is only safe in the typed transfer.
                   (trimmed.contains(where: { $0.isLetter || "'’＇".contains($0) }) ||
                    Workbook.numericValue(trimmed, numbers: .automatic) == nil) {
                    return "'" + value
                }
                if value.hasPrefix("\"") {
                    return "\"" + value.replacingOccurrences(of: "\"", with: "\"\"") + "\""
                }
                return value
            }.joined(separator: "\t")
        }.joined(separator: "\n")
    }

    public static func column(_ offset: Int) -> String {
        var n = offset + 1, name = ""
        while n > 0 {
            n -= 1
            name = String(UnicodeScalar(65 + (n % 26))!) + name
            n /= 26
        }
        return name
    }
}
