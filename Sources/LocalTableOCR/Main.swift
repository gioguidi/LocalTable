import AppKit
import ImageIO
import TableCore
import UniformTypeIdentifiers

/// One request per process. Only explicit clipboard requests inspect the pasteboard.
@main
@MainActor
enum LocalTableOCR {
    private struct Conversion: Decodable {
        let cells: [[String]]
        let numbers: Workbook.Numbers
        let columnModes: [Workbook.Numbers]?
        let rowModes: [[Workbook.Numbers]]?

        var validShape: Bool {
            guard let width = cells.first?.count, (1...16_384).contains(width),
                  cells.count <= 1_048_576, cells.allSatisfy({ $0.count == width }) else { return false }
            if let columnModes, columnModes.count != width { return false }
            if let rowModes, rowModes.count != cells.count || !rowModes.allSatisfy({ $0.count == width }) {
                return false
            }
            return true
        }
    }

    static func main() async {
        let output: Data
        do {
            let result = try await handle()
            output = try JSONSerialization.data(withJSONObject: result, options: [.withoutEscapingSlashes])
        } catch {
            output = Data(#"{"error":"Could not read this input. Choose a PNG or JPEG, or retry the conversion."}"#.utf8)
        }
        FileHandle.standardOutput.write(output)
    }

    private static func handle() async throws -> [String: Any] {
        let args = CommandLine.arguments
        guard args.count == 2 else { return ["error": "Choose an input method."] }
        let input: Data
        switch CommandLine.arguments[1] {
        case "clipboard", "snapshot":
            let board = NSPasteboard.general
            let revision = board.changeCount
            var structured: [String: Any] = [:]
            if CommandLine.arguments[1] == "snapshot" {
                if let html = board.string(forType: .html), html.utf8.count <= 2_000_000,
                   html.range(of: "<table", options: .caseInsensitive) != nil {
                    structured["clipboardHTML"] = Data(html.utf8).base64EncodedString()
                } else if board.availableType(from: [.html]) != nil {
                    structured["clipboardHTMLUnavailable"] = true
                }
                if let text = board.string(forType: .string), text.utf8.count <= 2_000_000, text.contains("\t") {
                    structured["clipboardTSV"] = text
                }
            }
            let types: [UTType] = [.png, .tiff, .jpeg, .heic, .heif, .webP, .bmp, .gif]
            let rasterType = board.availableType(from: types.map { .init($0.identifier) })
            // Some apps advertise a PDF alongside selected cells. Preserve their
            // native table first. Keep a visual fallback if the HTML is a template.
            if CommandLine.arguments[1] == "snapshot", structured.isEmpty,
               let pdf = board.data(forType: .pdf) {
                guard revision == board.changeCount else { return ["error": "The clipboard changed. Try again."] }
                return try document(pdf)
            }
            let bytes = rasterType.flatMap { board.data(forType: $0) }
            guard revision == board.changeCount else { return ["error": "The clipboard changed. Try again."] }
            if !structured.isEmpty {
                if let bytes, bytes.count <= 80_000_000, let image = try? TableReader.decode(bytes) {
                    structured["scanPNG"] = png(image)
                }
                return structured
            }
            guard let bytes, !bytes.isEmpty else {
                return ["error": "Copy a table or take a screenshot with ⌃⇧⌘4 first."]
            }
            input = bytes
        case "page":
            // One canonical decimal page number, LF, and the untouched PDF bytes.
            let bytes = try FileHandle.standardInput.readToEnd() ?? Data()
            guard let end = bytes.prefix(8).firstIndex(of: 10),
                  let header = String(data: bytes[..<end], encoding: .ascii),
                  let number = Int(header), (1...1_000_000).contains(number),
                  String(number) == header else {
                return ["error": "Choose a valid PDF page."]
            }
            return try document(bytes.dropFirst(end + 1), request: .page(number))
        case "document", "pdf":
            return try document(FileHandle.standardInput.readToEnd() ?? Data(),
                                request: args[1] == "pdf" ? .info : .document)
        case "read", "normalize":
            input = try FileHandle.standardInput.readToEnd() ?? Data()
        case "recheck":
            return try await recheck()
        case "convert":
            let bytes = try FileHandle.standardInput.readToEnd() ?? Data()
            guard let request = try? JSONDecoder().decode(Conversion.self, from: bytes), request.validShape else {
                return ["error": "Check the table and number format."]
            }
            return convert(request)
        default:
            return ["error": "Choose an input method."]
        }

        guard input.count <= 80_000_000 else { return ["error": "Crop the image to less than 80 MB."] }
        let image = try TableReader.decode(input)
        // Snapshot once on an explicit clipboard click. Both the Vision and
        // time-limited fallback paths must use those exact same pixels.
        let snapshot = ["snapshot","normalize"].contains(CommandLine.arguments[1])
        let reading: (tables: [ReadTable], lines: [TableReader.Line]) = snapshot
            ? ([], []) : try await TableReader.scan(image)
        let tables = reading.tables
        let rows: [[String: Any]] = tables.map { table in
            var result: [String: Any] = ["cells": table.cells, "estimated": table.estimated]
            if let boxes = table.boxes {
                result["boxes"] = boxes.map { row in
                    row.map { box -> Any in
                        guard let box else { return NSNull() }
                        return [Int(box.minX), Int(box.minY), Int(box.maxX), Int(box.maxY)]
                    }
                }
            }
            return result
        }

        var result: [String: Any] = ["tables": rows]
        result["lines"] = reading.lines.map { line in
            [line.text, Int(line.box.midX.rounded()), Int(line.box.midY.rounded())] as [Any]
        }
        result["lineRects"] = reading.lines.map { line in
            [Int(line.box.minX), Int(line.box.minY), Int(line.box.maxX), Int(line.box.maxY)]
        }
        let scan = png(image)
        if let scan { result["scanPNG"] = scan }
        // Most screenshots fit the preview as-is. Encode them only once.
        let small = max(image.width, image.height) <= 1600
        guard let preview = small ? (scan ?? png(image)) : png(try thumbnail(image))
        else { throw CocoaError(.fileReadCorruptFile) }
        result["preview"] = "data:image/png;base64," + preview
        return result
    }

    static func png(_ image: CGImage) -> String? {
        NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:])?.base64EncodedString()
    }

    static func thumbnail(_ image: CGImage) throws -> CGImage {
        let factor = 1600 / CGFloat(max(image.width, image.height))
        let width = max(1, Int((CGFloat(image.width) * factor).rounded()))
        let height = max(1, Int((CGFloat(image.height) * factor).rounded()))
        guard let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                     bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                                     bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
        else { throw CocoaError(.fileReadCorruptFile) }
        context.interpolationQuality = .high
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        guard let preview = context.makeImage() else { throw CocoaError(.fileReadCorruptFile) }
        return preview
    }

    private static func convert(_ request: Conversion) -> [String: Any] {
        var values: [[Any]] = []
        var percent: [[Bool]] = []
        var percentDigits: [[Int]] = []
        for (r, row) in request.cells.enumerated() {
            var converted: [Any] = []
            var flags: [Bool] = []
            var digits: [Int] = []
            for (c, cell) in row.enumerated() {
                // Stacked tables may follow different conventions in the same Excel column.
                let hint = request.rowModes?[r][c] ?? request.columnModes?[c] ?? .automatic
                if let number = Workbook.numericValue(cell, numbers: request.numbers, columnHint: hint),
                   number.value.isFinite {
                    converted.append(number.value)
                    flags.append(number.percent)
                    digits.append(number.percentDigits)
                } else {
                    // Excel receives typed strings, including any formula-like text.
                    converted.append(cell)
                    flags.append(false)
                    digits.append(0)
                }
            }
            values.append(converted)
            percent.append(flags)
            percentDigits.append(digits)
        }
        return ["values": values, "percent": percent, "percentDigits": percentDigits]
    }
}
