import Foundation
import zlib

/// Writes a single worksheet in memory. Only the caller chooses where to save the bytes.
public enum Workbook {
    public enum Numbers: String, CaseIterable, Decodable, Sendable {
        case automatic, us, italian, text
    }

    public enum ExportError: LocalizedError {
        case invalidDimensions, longCell(String), tooLarge

        public var errorDescription: String? {
            switch self {
            case .invalidDimensions: "Select a nonempty table with at most 1,048,576 rows and 16,384 columns."
            case .longCell(let ref): "Cell \(ref) exceeds Excel’s 32,767-character limit."
            case .tooLarge: "This table is too large to export. Try a smaller selection."
            }
        }
    }

    /// Shares the worksheet parser with direct insertion. Percent values are fractions.
    public static func numericValue(_ raw: String, numbers: Numbers, columnHint: Numbers = .automatic)
        -> (value: Double, percent: Bool, percentDigits: Int)? {
        guard let number = numeric(raw, mode: numbers, columnHint: columnHint),
              let value = Double(number.value) else { return nil }
        return (value, number.format.hasSuffix("%"), number.percentDigits)
    }

    public static func data(for cells: [[String]], numbers: Numbers = .automatic) throws -> Data {
        let width = cells.map(\.count).max() ?? 0
        guard (1...16_384).contains(width), cells.count <= 1_048_576 else {
            throw ExportError.invalidDimensions
        }

        var widths = [Int](repeating: 10, count: width)
        let columns = (0..<width).map(column)
        var formats: [String] = []
        var rows = ""
        for (r, row) in cells.enumerated() {
            rows += "<row r=\"\(r + 1)\">"
            for (c, value) in row.enumerated() where !value.isEmpty {
                let ref = "\(columns[c])\(r + 1)"
                guard value.utf16.count <= 32_767 else { throw ExportError.longCell(ref) }
                widths[c] = max(widths[c], min(64, value.count + 4))
                if let number = numeric(value, mode: numbers) {
                    if !formats.contains(number.format) { formats.append(number.format) }
                    let style = formats.firstIndex(of: number.format)! + 1
                    rows += "<c r=\"\(ref)\" s=\"\(style)\"><v>\(number.value)</v></c>"
                } else {
                    // Inline strings, including any text starting with "=" or "+", are never formulas.
                    rows += "<c r=\"\(ref)\" t=\"inlineStr\"><is><t xml:space=\"preserve\">\(xml(value))</t></is></c>"
                }
            }
            rows += "</row>"
        }

        let sizes = widths.enumerated().map { c, size in
            "<col min=\"\(c + 1)\" max=\"\(c + 1)\" width=\"\(size)\" customWidth=\"1\"/>"
        }.joined()
        let sheet = """
        <worksheet xmlns="\(mainNS)">
          <dimension ref="A1:\(columns[width - 1])\(cells.count)"/>
          <cols>\(sizes)</cols>
          <sheetData>\(rows)</sheetData>
        </worksheet>
        """

        var archive = StoredZIP()
        try archive.add("[Content_Types].xml", """
        <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
          <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
          <Default Extension="xml" ContentType="application/xml"/>
          <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
          <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
          <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
        </Types>
        """)
        try archive.add("_rels/.rels", """
        <Relationships xmlns="\(relsNS)">
          <Relationship Id="rId1" Type="\(officeNS)/officeDocument" Target="xl/workbook.xml"/>
        </Relationships>
        """)
        try archive.add("xl/workbook.xml", """
        <workbook xmlns="\(mainNS)" xmlns:r="\(officeNS)">
          <sheets><sheet name="Table" sheetId="1" r:id="rId1"/></sheets>
        </workbook>
        """)
        try archive.add("xl/_rels/workbook.xml.rels", """
        <Relationships xmlns="\(relsNS)">
          <Relationship Id="rId1" Type="\(officeNS)/worksheet" Target="worksheets/sheet1.xml"/>
          <Relationship Id="rId2" Type="\(officeNS)/styles" Target="styles.xml"/>
        </Relationships>
        """)
        try archive.add("xl/styles.xml", styles(formats))
        try archive.add("xl/worksheets/sheet1.xml", sheet)
        return archive.finished()
    }

    private static let mainNS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    private static let officeNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    private static let relsNS = "http://schemas.openxmlformats.org/package/2006/relationships"

    private static func column(_ index: Int) -> String {
        var n = index + 1
        var name = ""
        while n > 0 {
            n -= 1
            name = String(UnicodeScalar(65 + (n % 26))!) + name
            n /= 26
        }
        return name
    }

    private static func xml(_ value: String) -> String {
        // Protect literal SpreadsheetML escape sequences and discard invalid XML characters.
        let clean = value.unicodeScalars.filter {
            switch $0.value {
            case 9, 10, 13, 32...0xD7FF, 0xE000...0xFFFD, 0x10000...0x10FFFF: true
            default: false
            }
        }
        return String(clean)
            .replacingOccurrences(of: "_(?=x[0-9a-fA-F]{4}_)", with: "_x005F_", options: .regularExpression)
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
            .replacingOccurrences(of: "\r", with: "&#13;")
    }

    // Match finance.py and the pane's fixed set of Excel number formats.
    private static let currencyCodes: Set<String> = [
        "USD", "EUR", "GBP", "JPY", "CNY", "CAD", "AUD", "CHF", "INR", "HKD", "NZD", "SGD",
        "SEK", "NOK", "DKK", "MXN", "BRL", "ZAR", "PLN", "CZK", "HUF", "RON", "KRW", "RUB"
    ]

    /// Hints only disambiguate separators in Automatic mode. User overrides stay strict.
    private static func numeric(_ raw: String, mode: Numbers, columnHint: Numbers = .automatic)
        -> (value: String, format: String, percentDigits: Int)? {
        guard mode != .text, !(mode == .automatic && columnHint == .text),
              raw.utf8.count <= 64 else { return nil }
        var s = raw.trimmingCharacters(in: .whitespaces)
        // OCR can mix standard and full-width digits, signs and parentheses.
        // Normalize the parse candidate only. Text always uses the original input.
        if !s.utf8.allSatisfy({ $0 < 128 }) {
            s = s.folding(options: .widthInsensitive, locale: nil)
        }
        // A glyph attached to a short fractional group can be a damaged
        // final digit (12,32€). A column hint cannot resolve that. Accept
        // an explicit locale or a separated suffix such as 12,32 €.
        if mode == .automatic,
           s.wholeMatch(of: /[()+\-−‒–]?[1-9][0-9]{0,2}[.,][0-9]{1,2}[$€£¥₹₩₽]\)?/) != nil {
            return nil
        }
        // Currency can sit inside or outside the sign, e.g. $ (126) or
        // (CHF 126). A code must be a separate token. Keep USD123 as text.
        let spaces = " \u{00a0}\u{2009}\u{202f}"
        let symbols = "$€£¥₹₩₽"
        func takeCurrency() -> String {
            if s.hasPrefix("R$") {
                s = s.dropFirst(2).trimmingCharacters(in: .whitespaces)
                return "R$ "
            }
            if let symbol = s.first, symbols.contains(symbol) {
                s = s.dropFirst().trimmingCharacters(in: .whitespaces)
                return String(symbol)
            }
            if let symbol = s.last, symbols.contains(symbol) {
                s = s.dropLast().trimmingCharacters(in: .whitespaces)
                return String(symbol)
            }
            if let first = s.first, first.isUppercase,
               let separator = s.dropFirst(3).first, spaces.contains(separator),
               currencyCodes.contains(String(s.prefix(3))) {
                let code = String(s.prefix(3))
                s = s.dropFirst(3).trimmingCharacters(in: .whitespaces)
                return code + " "
            }
            if let last = s.last, last.isUppercase,
               let separator = s.dropLast(3).last, spaces.contains(separator),
               currencyCodes.contains(String(s.suffix(3))) {
                let code = String(s.suffix(3))
                s = s.dropLast(3).trimmingCharacters(in: .whitespaces)
                return code + " "
            }
            return ""
        }
        // Allow both (1.2%) and (1.2) %, never two units or two signs.
        var percent = s.hasSuffix("%")
        if percent { s = s.dropLast().trimmingCharacters(in: .whitespaces) }
        var currency = percent ? "" : takeCurrency()
        let parens = s.hasPrefix("(") && s.hasSuffix(")")
        if parens { s = String(s.dropFirst().dropLast()).trimmingCharacters(in: .whitespaces) }

        var minus = parens
        if !parens, let sign = s.first, "+-−‒–".contains(sign) {
            minus = sign != "+"
            s = s.dropFirst().trimmingCharacters(in: .whitespaces)
        }
        if !percent && currency.isEmpty {
            if s.hasSuffix("%") {
                percent = true
                s = s.dropLast().trimmingCharacters(in: .whitespaces)
            } else {
                currency = takeCurrency()
            }
        }
        // Count the implicit zero too, so .25 and 0.25 have identical
        // precision limits and never ask Excel for 15 decimal places.
        let leadingDecimal = s.hasPrefix(".") || s.hasPrefix(",")
        guard s.filter(\.isNumber).count <= (leadingDecimal ? 14 : 15) else { return nil }

        // A space is a thousands separator only between complete groups.
        // Do not concatenate split cells or strip a misplaced space.
        let spaced = s.contains(where: spaces.contains)
        let apostrophe = s.contains("'") || s.contains("’")
        if spaced {
            let grouped = String(s.map { spaces.contains($0) ? Character(" ") : $0 })
            guard grouped.wholeMatch(of: /[1-9][0-9]{0,2}(?: [0-9]{3})+(?:[.,][0-9]+)?/) != nil
            else { return nil }
            s = grouped.filter { $0 != " " }
        } else if apostrophe {
            guard s.wholeMatch(of: /[1-9][0-9]{0,2}(?:(?:'[0-9]{3})+|(?:’[0-9]{3})+)(?:[.,][0-9]+)?/) != nil
            else { return nil }
            s = s.filter { $0 != "'" && $0 != "’" }
        }
        if leadingDecimal { s = "0" + s }
        let us = mode != .italian && s.wholeMatch(of: /(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)(?:\.[0-9]+)?/) != nil
        let it = mode != .us && s.wholeMatch(of: /(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:\.[0-9]{3})+)(?:,[0-9]+)?/) != nil
        guard us || it else { return nil }
        let ambiguous = us && it && (s.contains(".") || s.contains(","))
        guard !ambiguous || columnHint == .us || columnHint == .italian else { return nil }

        let useUS = ambiguous ? columnHint == .us : us
        let group: Character = useUS ? "," : "."
        let decimal: Character = useUS ? "." : ","
        let parts = s.filter { $0 != group }.split(separator: decimal)
        let fraction = parts.count == 2 ? String(parts[1]) : ""
        let mask = (currency.isEmpty ? "" : "&quot;\(currency)&quot;") + (spaced || apostrophe || s.contains(group) ? "#,##0" : "0")
            + (fraction.isEmpty ? "" : "." + String(repeating: "0", count: fraction.count)) + (percent ? "%" : "")
        var value = String(parts[0])
        if percent {
            // Shift two decimal places without a floating-point conversion.
            let padded = "00" + value
            let whole = padded.dropLast(2).drop(while: { $0 == "0" })
            value = "\(whole.isEmpty ? "0" : String(whole)).\(padded.suffix(2))\(fraction)"
        } else if !fraction.isEmpty {
            value += "." + fraction
        }
        return ((minus ? "-" : "") + value, mask, percent ? fraction.count : 0)
    }

    private static func styles(_ formats: [String]) -> String {
        let definitions = formats.enumerated().map { i, format in
            "<numFmt numFmtId=\"\(164 + i)\" formatCode=\"\(format)\"/>"
        }.joined()
        let styles = formats.indices.map {
            "<xf numFmtId=\"\(164 + $0)\" fontId=\"0\" fillId=\"0\" borderId=\"0\" xfId=\"0\" applyNumberFormat=\"1\"/>"
        }.joined()
        return """
        <styleSheet xmlns="\(mainNS)">
          <numFmts count="\(formats.count)">\(definitions)</numFmts>
          <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
          <fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
          <borders count="1"><border/></borders>
          <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
          <cellXfs count="\(formats.count + 1)"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>\(styles)</cellXfs>
          <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
        </styleSheet>
        """
    }
}

/// Minimal ZIP writer for six known, ASCII-named, uncompressed OOXML parts.
/// The system zlib provides CRC-32. No temporary files or subprocesses.
private struct StoredZIP {
    private var body = Data()
    private var directory = Data()
    private var count: UInt16 = 0

    mutating func add(_ path: String, _ contents: String) throws {
        let name = Data(path.utf8)
        let data = Data(contents.utf8)
        guard body.count + data.count + name.count + 30 <= UInt32.max else {
            throw Workbook.ExportError.tooLarge
        }
        let checksum = data.withUnsafeBytes { bytes in
            crc32(0, bytes.bindMemory(to: Bytef.self).baseAddress, uInt(bytes.count))
        }
        var common = Data()
        common.le(UInt16(20), 0, 0, 0, 33) // version, flags, stored, midnight, 1980-01-01
        common.le(UInt32(checksum), UInt32(data.count), UInt32(data.count))
        common.le(UInt16(name.count), 0)

        directory.le(UInt32(0x02014b50))
        directory.le(UInt16(20))
        directory.append(common)
        directory.le(UInt16(0), 0, 0)
        directory.le(UInt32(0), UInt32(body.count))
        directory.append(name)

        body.le(UInt32(0x04034b50))
        body.append(common)
        body.append(name)
        body.append(data)
        count += 1
    }

    mutating func finished() -> Data {
        let offset = UInt32(body.count)
        body.append(directory)
        body.le(UInt32(0x06054b50))
        body.le(UInt16(0), 0, count, count)
        body.le(UInt32(directory.count), offset)
        body.le(UInt16(0))
        return body
    }
}

private extension Data {
    mutating func le<T: FixedWidthInteger>(_ fields: T...) {
        for field in fields {
            Swift.withUnsafeBytes(of: field.littleEndian) { append(contentsOf: $0) }
        }
    }
}
