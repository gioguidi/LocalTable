import AppKit
import PDFKit

extension LocalTableOCR {
    /// Page numbers exposed to the pane are one-based. A selected page is
    /// rendered independently, even in a file longer than the per-import limit.
    enum PDFRequest {
        case document, info, page(Int)
    }

    /// PDFKit never opens a URL. Every request checks the same file permissions
    /// before exposing metadata, visible text, or pixels.
    static func document(_ bytes: Data, request: PDFRequest = .document) throws -> [String: Any] {
        guard bytes.count <= 80_000_000, bytes.starts(with: Data("%PDF-".utf8)),
              let document = PDFDocument(data: bytes), !document.isLocked, document.allowsCopying,
              document.pageCount > 0 else {
            return ["error": "Choose a readable PDF that allows copying."]
        }
        let count = document.pageCount
        let limit = 20
        guard count <= 1_000_000 else { return ["error": "Choose a smaller PDF excerpt."] }
        let indices: Range<Int>
        let single: Bool
        switch request {
        case .info:
            return ["pageCount": count, "maxPages": limit]
        case .page(let number):
            guard (1...count).contains(number) else {
                return ["error": "Choose a page within the PDF."]
            }
            indices = (number - 1)..<number
            single = true
        case .document:
            guard count <= limit else {
                return ["error": "Use Open file to select up to 20 pages from this PDF."]
            }
            indices = 0..<count
            single = false
        }
        let firstPage = indices.lowerBound + 1
        var tables: [[String: Any]] = []
        var preview: String?
        var pagePreviews: [String: String] = [:]
        var previewBudget = 12_000_000
        var skipped: [Int] = []
        var firstRaster: CGImage?
        var capacity = 30_000
        for index in indices {
            try autoreleasepool {
                guard let page = document.page(at: index), let raster = PageRaster(page) else {
                    skipped.append(index + 1)
                    return
                }
                if single && raster.blank {
                    skipped.append(index + 1)
                    return
                }
                if index == indices.lowerBound { firstRaster = raster.image }
                let grids = raster.tables(on: page)
                guard !grids.isEmpty else {
                    skipped.append(index + 1)
                    return
                }
                // Keep the first table's preview in the original field. Share
                // each additional page image across all tables on that page.
                if tables.isEmpty || previewBudget > 0 {
                    let image = raster.image
                    let reduced = max(image.width, image.height) > 1600 ? try thumbnail(image) : image
                    if let encoded = png(reduced) {
                        let url = "data:image/png;base64," + encoded
                        if tables.isEmpty {
                            preview = url
                        } else if url.utf8.count <= previewBudget {
                            pagePreviews[String(index + 1)] = url
                            previewBudget -= url.utf8.count
                        }
                    }
                }
                firstRaster = nil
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
                if single {
                    return ["tables": [], "page": firstPage, "pageCount": count, "skippedPages": [firstPage],
                            "skipReason": "The page was blank or could not be rendered."]
                }
                return ["error": "Couldn’t render the PDF. Try a screenshot of the table."]
            }
            // Never pass the original text layer to the OCR path.
            return ["scanPNG": encoded, "page": firstPage, "pageCount": count,
                    "skippedPages": Array(skipped.dropFirst())]
        }
        var result: [String: Any] = ["tables": tables, "pageCount": count, "skippedPages": skipped]
        if single { result["page"] = firstPage }
        result["preview"] = preview
        if !pagePreviews.isEmpty { result["pagePreviews"] = pagePreviews }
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
        guard bounds.minX.isFinite, bounds.maxX.isFinite, bounds.minY.isFinite, bounds.maxY.isFinite,
              bounds.width.isFinite, bounds.height.isFinite, bounds.width > 0, bounds.height > 0 else { return nil }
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

    // Skip an entirely white rendered crop without inspecting its text layer.
    var blank: Bool {
        guard let raw = context.data else { return false }
        let data = raw.assumingMemoryBound(to: UInt8.self)
        for row in 0..<image.height {
            let pixels = UnsafeBufferPointer(start: data + row * context.bytesPerRow, count: image.width)
            if pixels.contains(where: { $0 != 255 }) { return false }
        }
        return true
    }

    /// A PDF can retain selectable text under a filled rectangle or on an invisible OCR layer.
    /// For overpainted text, images, transparency and nonstandard rendering, use visible pixels.
    private static func simpleTextRuns(_ page: PDFPage) -> Int? {
        guard page.rotation == 0, page.annotations.isEmpty, let ref = page.pageRef,
              let ops = CGPDFOperatorTableCreate() else { return nil }
        let stream = CGPDFContentStreamCreateWithPage(ref)
        defer {
            CGPDFContentStreamRelease(stream)
            CGPDFOperatorTableRelease(ops)
        }
        // Count text runs. A negative count disallows direct extraction.
        for name in ["Tj", "'", "\""] {
            CGPDFOperatorTableSetCallback(ops, name) { _, info in
                if let runs = info?.assumingMemoryBound(to: Int.self), runs.pointee >= 0 {
                    runs.pointee += 1
                }
            }
        }
        // TJ can position multiple strings with independent spacing. Counting
        // it once would allow an entire row of amounts to look like one token.
        CGPDFOperatorTableSetCallback(ops, "TJ") { scanner, info in
            guard let runs = info?.assumingMemoryBound(to: Int.self), runs.pointee >= 0 else { return }
            var array: CGPDFArrayRef?
            guard CGPDFScannerPopArray(scanner, &array), let array else {
                runs.pointee = -1
                return
            }
            for index in 0..<CGPDFArrayGetCount(array) {
                var string: CGPDFStringRef?
                if CGPDFArrayGetString(array, index, &string), let string, CGPDFStringGetLength(string) > 0 {
                    runs.pointee += 1
                }
            }
        }
        // A line through a character box is not evidence that the glyph was
        // painted. Reject clipping and light/unknown text colors independently
        // of pixel contrast. Only text should contribute ink to these pages.
        for name in ["f", "f*", "F", "B", "B*", "b", "b*", "S", "s", "sh",
                     "Do", "BI", "gs", "W", "W*", "cs", "sc", "scn", "BDC", "DP"] {
            CGPDFOperatorTableSetCallback(ops, name) { _, info in
                info?.assumingMemoryBound(to: Int.self).pointee = -1
            }
        }
        CGPDFOperatorTableSetCallback(ops, "g") { scanner, info in
            var gray: CGPDFReal = 0
            if !CGPDFScannerPopNumber(scanner, &gray) || !(0...0.7).contains(gray) {
                info?.assumingMemoryBound(to: Int.self).pointee = -1
            }
        }
        CGPDFOperatorTableSetCallback(ops, "rg") { scanner, info in
            for _ in 0..<3 {
                var channel: CGPDFReal = 0
                if !CGPDFScannerPopNumber(scanner, &channel) || !(0...0.7).contains(channel) {
                    info?.assumingMemoryBound(to: Int.self).pointee = -1
                    return
                }
            }
        }
        CGPDFOperatorTableSetCallback(ops, "k") { scanner, info in
            var black: CGPDFReal = 0
            if !CGPDFScannerPopNumber(scanner, &black) || !(0.5...1).contains(black) {
                info?.assumingMemoryBound(to: Int.self).pointee = -1
            }
        }
        CGPDFOperatorTableSetCallback(ops, "Tr") { scanner, info in
            var mode: CGPDFInteger = 0
            if !CGPDFScannerPopInteger(scanner, &mode) || mode != 0 {
                info?.assumingMemoryBound(to: Int.self).pointee = -1
            }
        }
        var runs = 0
        let scanned = withUnsafeMutablePointer(to: &runs) { ptr in
            let scanner = CGPDFScannerCreate(stream, ops, ptr)
            defer { CGPDFScannerRelease(scanner) }
            return CGPDFScannerScan(scanner)
        }
        return scanned && runs > 0 ? runs : nil
    }

    /// Check actual contrast at the character's position in the final rendered crop.
    private func visible(_ box: CGRect) -> Bool {
        guard bounds.contains(box), !box.isEmpty, let data = context.data else { return false }
        let left = max(0, Int(floor((box.minX - bounds.minX) * scale)))
        let right = min(image.width, Int(ceil((box.maxX - bounds.minX) * scale)))
        let top = max(0, image.height - Int(ceil((box.maxY - bounds.minY) * scale)))
        let bottom = min(image.height, image.height - Int(floor((box.minY - bounds.minY) * scale)))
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
        var amount: Bool {
            text.contains(where: \.isNumber) && !text.contains(where: \.isLetter)
        }

        func distance(to other: Piece) -> CGFloat {
            min(abs(box.minX - other.box.minX), abs(box.midX - other.box.midX),
                abs(box.maxX - other.box.maxX))
        }
    }

    func tables(on page: PDFPage) -> [[[String]]] {
        guard let runs = Self.simpleTextRuns(page), page.numberOfCharacters <= 30_000,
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
        var cellCount = 0
        for line in lines {
            var row: [Piece] = []
            for piece in line.sorted(by: { $0.box.minX < $1.box.minX }) {
                if let last = row.last, piece.box.minX - last.box.maxX < height * 0.95 {
                    // Don't merge two amounts as if they were a multiword label.
                    guard !(last.amount && piece.amount),
                          piece.box.minX >= last.box.maxX - height * 0.2 else { return [] }
                    row[row.count - 1].text += " " + piece.text
                    row[row.count - 1].box = last.box.union(piece.box)
                } else {
                    row.append(piece)
                }
            }
            cellCount += row.count
            if let prior = blocks.last?.last?.first, prior.box.midY - row[0].box.midY <= 4.5 * height {
                blocks[blocks.count - 1].append(row)
            } else {
                blocks.append([row])
            }
        }
        // When all rows collapse identically there is no wider anchor row to
        // reveal it. Count after joining multiword labels so their extra words
        // cannot mask the loss of an adjacent amount.
        guard cellCount >= runs else { return [] }
        // Never return a partial page after an ambiguous table failed alignment.
        var grids: [[[String]]] = []
        for (index, block) in blocks.enumerated() {
            if block.filter({ $0.count >= 2 }).count >= 2 {
                guard let cells = Self.grid(block, height: height) else { return [] }
                grids.append(cells)
            } else {
                // Recognize a possible row even when a currency code or
                // scale suffix makes the individual pieces non-numeric.
                let possibleRow = block.contains { line in
                    if line.count > 1 {
                        return line.contains {
                            $0.text.contains(where: \.isNumber) || ["-", "−", "–", "—"].contains($0.text)
                        }
                    }
                    guard index > 0, let item = line.first, item.amount,
                          let prior = blocks[index - 1].last?.first else { return false }
                    return prior.box.midY - item.box.midY <= 10 * height
                }
                guard possibleRow else { continue }
                // Whitespace above a total can put it in a block of its own.
                // Only attach a trailing row when every column lines up.
                // Otherwise use the raster path or mark the page as skipped.
                guard index > 0, index == blocks.count - 1, block.count == 1,
                      let row = block.first, let width = grids.last?.first?.count,
                      width == row.count, !row[0].amount, row.dropFirst().allSatisfy(\.amount),
                      let prior = blocks[index - 1].last?.first,
                      prior.box.midY - row[0].box.midY <= 10 * height else { return [] }
                let full = blocks[index - 1].filter { $0.count == width }
                guard full.count >= 2, zip(row, full[full.count / 2]).allSatisfy({
                    $0.distance(to: $1) < height
                }) else { return [] }
                grids[grids.count - 1].append(row.map(\.text))
            }
        }
        return grids
    }

    private static func grid(_ rows: [[Piece]], height: CGFloat) -> [[String]]? {
        // At least two aligned rows of two or more items. Avoid turning prose into cells.
        let multi = rows.indices.filter { rows[$0].count >= 2 }
        guard var first = multi.first, var last = multi.last, first != last,
              let width = multi.map({ rows[$0].count }).max(),
              width <= 100 else { return nil }
        // Preserve sparse edge rows containing an amount, subject to the same
        // position checks as an interior row. Leave separate captions out.
        while first > 0 && rows[first - 1][0].amount { first -= 1 }
        while last + 1 < rows.count && rows[last + 1][0].amount { last += 1 }
        guard width * (last - first + 1) <= 30_000 else { return nil }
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
                    piece.distance(to: anchors[column])
                }
                let limit = anchors.count - row.count + i
                guard let column = (next...limit).min(by: { distance($0) < distance($1) }) else { return nil }
                if distance(column) < height { matches += 1 }
                if row.count < anchors.count {
                    guard distance(column) <= 2 * height else { return nil }
                    if piece.amount {
                        // PDFKit can concatenate adjacent columns without any
                        // space. A sparse amount spanning another anchor or
                        // equally near two columns needs the raster path.
                        guard distance(column) < height else { return nil }
                        for other in anchors.indices where other != column {
                            let center = anchors[other].box.midX
                            guard !(piece.box.minX...piece.box.maxX).contains(center),
                                  distance(other) > distance(column) + 0.25 * height else { return nil }
                        }
                    }
                }
                values[column] = piece.text
                next = column + 1
            }
            if matches >= 2 { aligned += 1 }
            cells.append(values)
        }
        return aligned >= 2 && aligned * 2 >= multi.count ? cells : nil
    }
}
