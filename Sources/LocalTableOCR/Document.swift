import AppKit
import PDFKit

extension LocalTableOCR {
    /// PDFKit never opens a URL. Read a bounded number of pages from the selected bytes only.
    static func document(_ bytes: Data) throws -> [String: Any] {
        guard bytes.count <= 80_000_000, bytes.starts(with: Data("%PDF-".utf8)),
              let document = PDFDocument(data: bytes), !document.isLocked, document.allowsCopying,
              document.pageCount > 0 else {
            return ["error": "Choose a readable PDF that allows copying."]
        }
        let count = document.pageCount
        guard count <= 20 else {
            return ["error": "Choose a table or an excerpt of up to 20 PDF pages."]
        }
        var tables: [[String: Any]] = []
        var preview: String?
        var skipped: [Int] = []
        var firstRaster: CGImage?
        var capacity = 30_000
        for index in 0..<count {
            try autoreleasepool {
                guard let page = document.page(at: index), let raster = PageRaster(page) else {
                    skipped.append(index + 1)
                    return
                }
                if index == 0 { firstRaster = raster.image }
                let grids = raster.tables(on: page)
                guard !grids.isEmpty else {
                    skipped.append(index + 1)
                    return
                }
                if preview == nil {
                    let image = raster.image
                    let reduced = max(image.width, image.height) > 1600 ? try thumbnail(image) : image
                    preview = png(reduced).map { "data:image/png;base64," + $0 }
                    firstRaster = nil
                }
                for cells in grids {
                    capacity -= cells.count * cells[0].count
                    guard capacity >= 0 else { return }
                    tables.append(["cells": cells, "source": "pdf", "page": index + 1, "estimated": true])
                }
            }
            if capacity < 0 { return ["error": "Select a smaller PDF excerpt with fewer than 30,000 cells."] }
        }
        if tables.isEmpty {
            guard let firstRaster, let encoded = png(firstRaster) else {
                return ["error": "Couldn’t render the PDF. Try a screenshot of the table."]
            }
            // Never pass the original text layer to the OCR path.
            return ["scanPNG": encoded, "pageCount": count, "skippedPages": Array(skipped.dropFirst())]
        }
        var result: [String: Any] = ["tables": tables, "pageCount": count, "skippedPages": skipped]
        result["preview"] = preview
        return result
    }
}

private struct PageRaster {
    let image: CGImage
    private let context: CGContext
    private let scale: CGFloat
    private let bounds: CGRect

    init?(_ page: PDFPage) {
        let bounds = page.bounds(for: .cropBox)
        guard bounds.width.isFinite, bounds.height.isFinite, bounds.width > 0, bounds.height > 0 else { return nil }
        let scale = min(4, 2400 / max(bounds.width, bounds.height))
        let sideways = page.rotation % 180 != 0
        let width = Int(ceil((sideways ? bounds.height : bounds.width) * scale))
        let height = Int(ceil((sideways ? bounds.width : bounds.height) * scale))
        guard let bitmap = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                     bytesPerRow: 0, space: CGColorSpaceCreateDeviceGray(),
                                     bitmapInfo: CGImageAlphaInfo.none.rawValue) else { return nil }
        bitmap.setFillColor(gray: 1, alpha: 1)
        bitmap.fill(CGRect(x: 0, y: 0, width: width, height: height))
        bitmap.scaleBy(x: scale, y: scale)
        page.displaysAnnotations = true
        page.draw(with: .cropBox, to: bitmap)
        guard let image = bitmap.makeImage() else { return nil }
        self.image = image
        self.context = bitmap
        self.scale = scale
        self.bounds = bounds
    }

    /// A PDF can retain selectable text under a filled rectangle or on an invisible OCR layer.
    /// For overpainted text, images, transparency and nonstandard rendering, use visible pixels.
    private static func simpleText(_ page: PDFPage) -> Bool {
        guard page.rotation == 0, page.annotations.isEmpty, let ref = page.pageRef,
              let ops = CGPDFOperatorTableCreate() else { return false }
        let stream = CGPDFContentStreamCreateWithPage(ref)
        defer {
            CGPDFContentStreamRelease(stream)
            CGPDFOperatorTableRelease(ops)
        }
        // Bit 0 indicates text. Bit 1 disallows direct extraction.
        for name in ["Tj", "TJ", "'", "\""] {
            CGPDFOperatorTableSetCallback(ops, name) { _, info in
                info?.assumingMemoryBound(to: Int.self).pointee |= 1
            }
        }
        for name in ["f", "f*", "F", "B", "B*", "b", "b*", "sh"] {
            CGPDFOperatorTableSetCallback(ops, name) { _, info in
                if let flags = info?.assumingMemoryBound(to: Int.self), flags.pointee & 1 != 0 {
                    flags.pointee |= 2
                }
            }
        }
        for name in ["Do", "BI", "gs"] {
            CGPDFOperatorTableSetCallback(ops, name) { _, info in
                info?.assumingMemoryBound(to: Int.self).pointee |= 2
            }
        }
        CGPDFOperatorTableSetCallback(ops, "Tr") { scanner, info in
            var mode: CGPDFInteger = 0
            if !CGPDFScannerPopInteger(scanner, &mode) || mode != 0 {
                info?.assumingMemoryBound(to: Int.self).pointee |= 2
            }
        }
        var flags = 0
        let scanned = withUnsafeMutablePointer(to: &flags) { ptr in
            let scanner = CGPDFScannerCreate(stream, ops, ptr)
            defer { CGPDFScannerRelease(scanner) }
            return CGPDFScannerScan(scanner)
        }
        return scanned && flags == 1
    }

    /// Check actual contrast at the character's position in the final rendered crop.
    private func visible(_ box: CGRect) -> Bool {
        guard bounds.contains(box), !box.isEmpty, let data = context.data else { return false }
        let left = max(0, Int(floor((box.minX - bounds.minX) * scale)) - 1)
        let right = min(image.width, Int(ceil((box.maxX - bounds.minX) * scale)) + 1)
        let top = max(0, image.height - Int(ceil((box.maxY - bounds.minY) * scale)) - 1)
        let bottom = min(image.height, image.height - Int(floor((box.minY - bounds.minY) * scale)) + 1)
        guard left < right, top < bottom else { return false }
        let pixels = data.assumingMemoryBound(to: UInt8.self)
        let stride = context.bytesPerRow
        var low = UInt8.max, high = UInt8.min
        for y in top..<bottom {
            for x in left..<right {
                let tone = pixels[y * stride + x]
                low = min(low, tone)
                high = max(high, tone)
                if high - low >= 36 { return true }
            }
        }
        return false
    }

    private struct Piece {
        var text: String
        var box: CGRect
    }

    func tables(on page: PDFPage) -> [[[String]]] {
        guard Self.simpleText(page), page.numberOfCharacters <= 30_000,
              let text = page.string, text.utf16.count == page.numberOfCharacters else { return [] }
        var pieces: [Piece] = []
        var index = 0
        var space = true
        // PDFKit synthesizes line breaks in page.string. Its glyph offsets count
        // horizontal spaces on macOS, while line breaks can have no glyph entry.
        let compact = text.contains(where: { $0.isNewline }) &&
            page.characterBounds(at: text.utf16.count - 1).isEmpty
        for ch in text {
            if compact && ch.isNewline { space = true; continue }
            defer { index += ch.utf16.count }
            if ch.isWhitespace { space = true; continue }
            let box = page.characterBounds(at: index)
            guard visible(box) else { return [] }
            if !space, let last = pieces.last,
               abs(box.midY - last.box.midY) <= max(box.height, last.box.height),
               box.minX >= last.box.minX, box.minX - last.box.maxX < max(last.box.height, box.height) {
                pieces[pieces.count - 1].text.append(ch)
                pieces[pieces.count - 1].box = last.box.union(box)
            } else {
                pieces.append(Piece(text: String(ch), box: box))
            }
            space = false
        }
        guard pieces.count >= 4 else { return [] }
        let heights = pieces.map(\.box.height).sorted()
        let height = heights[heights.count / 2]
        var lines: [[Piece]] = []
        for piece in pieces.sorted(by: { $0.box.midY > $1.box.midY }) {
            if let first = lines.last?.first, first.box.midY - piece.box.midY < height * 0.7 {
                lines[lines.count - 1].append(piece)
            } else {
                lines.append([piece])
            }
        }
        var blocks: [[[Piece]]] = []
        for line in lines {
            var row: [Piece] = []
            for piece in line.sorted(by: { $0.box.minX < $1.box.minX }) {
                if let last = row.last, piece.box.minX - last.box.maxX < height * 0.95 {
                    guard piece.box.minX >= last.box.maxX - height * 0.2 else { return [] }
                    row[row.count - 1].text += " " + piece.text
                    row[row.count - 1].box = last.box.union(piece.box)
                } else {
                    row.append(piece)
                }
            }
            if let prior = blocks.last?.last?.first, prior.box.midY - row[0].box.midY <= 4.5 * height {
                blocks[blocks.count - 1].append(row)
            } else {
                blocks.append([row])
            }
        }
        return blocks.compactMap { Self.grid($0, height: height) }
    }

    private static func grid(_ rows: [[Piece]], height: CGFloat) -> [[String]]? {
        // At least two aligned rows of two or more items. Avoid turning prose into cells.
        let multi = rows.indices.filter { rows[$0].count >= 2 }
        guard let first = multi.first, let last = multi.last, first != last,
              let width = multi.map({ rows[$0].count }).max(),
              width <= 100, width * (last - first + 1) <= 30_000 else { return nil }
        // Column headers may be centered over right-aligned amounts. Prefer a
        // full row from the middle of the table to place sparse values.
        let full = multi.filter { rows[$0].count == width }
        let anchors = rows[full[full.count / 2]]
        var cells: [[String]] = []
        var aligned = 0
        for row in rows[first...last] {
            var next = 0
            var values = Array(repeating: "", count: anchors.count)
            var matches = 0
            for (i, piece) in row.enumerated() {
                func distance(_ column: Int) -> CGFloat {
                    let other = anchors[column].box
                    return min(abs(piece.box.minX - other.minX), abs(piece.box.midX - other.midX),
                               abs(piece.box.maxX - other.maxX))
                }
                let limit = anchors.count - row.count + i
                guard let column = (next...limit).min(by: { distance($0) < distance($1) }) else { return nil }
                if distance(column) < height { matches += 1 }
                if row.count < anchors.count && distance(column) > 2 * height { return nil }
                values[column] = piece.text
                next = column + 1
            }
            if matches >= 2 { aligned += 1 }
            cells.append(values)
        }
        return aligned >= 2 && aligned * 2 >= multi.count ? cells : nil
    }
}
