import Foundation
import ImageIO
import Vision

public struct ReadTable: Sendable {
    public var cells: [[String]]
    public let estimated: Bool
    /// Pixel bounds in the upright input image. Estimated layouts have no reliable cell boundaries.
    package internal(set) var boxes: [[CGRect?]]?

    public init(cells: [[String]], estimated: Bool) {
        self.cells = cells
        self.estimated = estimated
    }
}

public enum TableReader {
    private static let languages = ["en-US", "it-IT"].map { Locale.Language(identifier: $0) }

    /// Returns an empty list if the image contains no readable text.
    public static func read(_ data: Data) async throws -> [ReadTable] {
        try await read(decode(data))
    }

    /// The second reader must crop the same pixels Vision uses, including EXIF orientation.
    package static func decode(_ data: Data) throws -> CGImage {
        try Task.checkCancellation()
        // Apply EXIF rotation once. Bound the size of decoded phone photos.
        let options: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: 4096
        ]
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
        else { throw CocoaError(.fileReadCorruptFile) }
        return image
    }

    package static func read(_ image: CGImage) async throws -> [ReadTable] {
        try await scan(image).tables
    }

    package struct Line: Sendable {
        package let text: String
        package let box: CGRect
    }

    // Full-page line positions let the second reader recover tables that Vision
    // sees as ordinary document text, including separate blocks on the same page.
    package static func scan(_ image: CGImage) async throws -> (tables: [ReadTable], lines: [Line]) {
        var request = RecognizeDocumentsRequest()
        request.barcodeDetectionOptions.enabled = false
        request.textRecognitionOptions.recognitionLanguages = languages
        // Avoid spell-checking ticker symbols, account numbers, and abbreviations.
        request.textRecognitionOptions.useLanguageCorrection = false
        request.textRecognitionOptions.minimumTextHeightFraction = 0

        let documents = try await request.perform(on: image)
        try Task.checkCancellation()
        let size = CGSize(width: image.width, height: image.height)
        var tables = documents.flatMap { $0.document.tables }.compactMap { grid($0, size: size) }
        var lines = documents.flatMap { $0.document.text.lines }
        let located = lines.map { Line(text: clean($0.transcript),
            box: $0.boundingBox.toImageCoordinates(size, origin: .upperLeft)) }
        if tables.count == 1 {
            let aligned = alignRows(tables[0], lines: located)
            tables[0] = includePeriod(aligned, lines: located, size: size)
        }
        // A tight crop of a single row can make Vision invent a second row.
        // Recheck only if there is exactly one text region per expected column.
        if let detected = tables.first {
            guard tables.count == 1, detected.cells.count > 1,
                  detected.cells.first?.count == lines.count else { return (tables, located) }
        }

        // Vision often finds the individual lines even if no grid is identified.
        if lines.isEmpty {
            var textRequest = RecognizeTextRequest()
            textRequest.recognitionLanguages = languages
            textRequest.usesLanguageCorrection = false
            textRequest.minimumTextHeightFraction = 0
            lines = try await textRequest.perform(on: image)
            try Task.checkCancellation()
        }
        let pieces = lines.map {
            TextPiece(text: clean($0.transcript), box: $0.boundingBox.toImageCoordinates(size))
        }
        let cells = estimateGrid(pieces)
        if let detected = tables.first {
            let values = detected.cells.joined().filter { !$0.isEmpty }
            guard cells.count == 1, cells[0].sorted() == values.sorted() else { return (tables, located) }
        }
        return (cells.isEmpty ? [] : [ReadTable(cells: cells, estimated: true)], located)
    }

    /// Sometimes Vision splits one physical row, assigning some or all cells to a new row.
    /// Require the full transcript in a regular grid before moving any boundary.
    static func alignRows(_ table: ReadTable, lines: [Line]) -> ReadTable {
        var cells = table.cells
        guard !table.estimated, var boxes = table.boxes, boxes.count == cells.count,
              (6...300).contains(cells.count), let width = cells.first?.count, width > 1,
              lines.count == (cells.count - 1) * width,
              cells.allSatisfy({ $0.count == width }), boxes.allSatisfy({ $0.count == width })
        else { return table }
        let extra: Int
        if let blank = cells.firstIndex(where: { $0.allSatisfy(\.isEmpty) }) {
            extra = blank
        } else {
            // Two partial rows must cover exactly one cell per column. The
            // independent line positions below must show a single baseline.
            guard let first = cells.firstIndex(where: { $0.contains("") }),
                  first > 0, first + 1 < cells.count else { return table }
            extra = first + 1
            for col in 0..<width {
                guard cells[first][col].isEmpty != cells[extra][col].isEmpty else { return table }
                if cells[first][col].isEmpty {
                    cells[first][col] = cells[extra][col]
                    boxes[first][col] = boxes[extra][col]
                }
            }
        }
        guard extra > 1, extra < cells.count - 2 else { return table }
        let keep = cells.indices.filter { $0 != extra }
        let ordered = lines.sorted { $0.box.midY < $1.box.midY }
        var centers: [CGFloat] = []
        for (index, row) in keep.enumerated() {
            let start = index * width
            let band = ordered[start..<(start + width)].sorted { $0.box.midX < $1.box.midX }
            guard boxes[row].count == width, cells[row].count == width else { return table }
            let center = band.map(\.box.midY).reduce(0, +) / CGFloat(width)
            for (column, line) in band.enumerated() {
                guard !line.text.isEmpty, line.text == cells[row][column],
                      let box = boxes[row][column], box.minX < line.box.midX, line.box.midX < box.maxX,
                      abs(center - line.box.midY) <= line.box.height * 0.45 else { return table }
            }
            centers.append(center)
        }
        let pitch = (centers[centers.count - 1] - centers[0]) / CGFloat(centers.count - 1)
        guard pitch > 8, zip(centers, centers.dropFirst()).allSatisfy({
            abs(($1 - $0) - pitch) < 0.20 * pitch
        }) else { return table } // A real spacer leaves a larger vertical gap.
        var result = ReadTable(cells: keep.map { cells[$0] }, estimated: false)
        var aligned = keep.map { boxes[$0] }
        for row in aligned.indices {
            for column in 0..<width {
                guard let box = aligned[row][column] else { return table }
                let top = row == 0 ? box.minY : ((centers[row - 1] + centers[row]) / 2).rounded()
                let bottom = row == aligned.count - 1 ? box.maxY : ((centers[row] + centers[row + 1]) / 2).rounded()
                guard bottom - top > 4 else { return table }
                aligned[row][column] = CGRect(x: box.minX, y: top, width: box.width, height: bottom - top)
            }
        }
        result.boxes = aligned
        return result
    }

    /// Vision can leave a centered fiscal-period caption just above its native year row.
    /// Preserve a single, nearby line from the document. Never infer the period from a year.
    static func includePeriod(_ table: ReadTable, lines: [Line], size: CGSize) -> ReadTable {
        guard !table.estimated, let head = table.cells.first, (3...10).contains(head.count),
              table.cells.count >= 3, var boxes = table.boxes, boxes.count == table.cells.count,
              boxes[0].count == head.count, let first = boxes[0][1], let last = boxes[0][head.count - 1],
              head.dropFirst().allSatisfy({ $0.wholeMatch(of: /(?:19|20)[0-9]{2}/) != nil })
        else { return table }
        let above = lines.filter { $0.box.midY < first.minY && !$0.text.isEmpty }
        guard above.count == 1, let line = above.first, line.text.count <= 80,
              line.text.lowercased().wholeMatch(of: /(?:fiscal )?(?:years?|quarters?|months?) ended [a-z]{3,10} [0-9]{1,2}[,.]?/) != nil,
              line.box.midX > first.minX, line.box.midX < last.maxX,
              first.minY - line.box.midY <= 2 * line.box.height,
              !head.contains(line.text), let caption = pixelBox(line.box.insetBy(dx: -4, dy: -3), size: size)
        else { return table }
        // Preserve a separate crop for every year. Require a line with the same
        // year below the caption before narrowing any existing top boundary.
        for c in head.indices {
            guard let rect = boxes[0][c] else { return table }
            let edge = max(caption.maxY, rect.minY)
            guard rect.maxY - edge >= 8, lines.contains(where: {
                $0.text == head[c] && rect.contains(CGPoint(x: $0.box.midX, y: $0.box.midY))
                    && $0.box.midY > edge + 3
            }) else { return table }
            boxes[0][c] = CGRect(x: rect.minX, y: edge, width: rect.width, height: rect.maxY - edge)
        }
        // A merged caption has no independent checks for its covered cells.
        // The normal incomplete-check guard keeps the result in review.
        var result = table
        result.cells.insert([line.text] + Array(repeating: "", count: head.count - 1), at: 0)
        boxes.insert([caption] + Array(repeating: nil, count: head.count - 1), at: 0)
        result.boxes = boxes
        return result
    }

    private static func grid(_ table: DocumentObservation.Container.Table, size: CGSize) -> ReadTable? {
        let rows = table.rows
        let width = table.columns.count
        guard !rows.isEmpty, width > 0 else { return nil }
        var cells = Array(repeating: Array(repeating: "", count: width), count: rows.count)
        var boxes = Array(repeating: Array<CGRect?>(repeating: nil, count: width), count: rows.count)
        var hasText = false
        for cell in rows.joined() {
            // Merged cells may appear more than once. Use the top left position
            // and leave all covered cells empty, keeping the remaining columns aligned.
            let row = cell.rowRange.lowerBound
            let column = cell.columnRange.lowerBound
            guard cells.indices.contains(row), cells[row].indices.contains(column) else { continue }
            // Include blank cells so the second pass can recover missed zeros and dashes.
            let bounds = cell.content.boundingRegion.boundingBox.toImageCoordinates(size, origin: .upperLeft)
            boxes[row][column] = pixelBox(bounds, size: size)
            let value = clean(cell.content.text.transcript)
            if !value.isEmpty {
                cells[row][column] = value
                hasText = true
            }
        }
        guard hasText else { return nil }
        var result = ReadTable(cells: cells, estimated: false)
        result.boxes = boxes
        return result
    }

    static func pixelBox(_ bounds: CGRect, size: CGSize) -> CGRect? {
        guard bounds.origin.x.isFinite, bounds.origin.y.isFinite,
              bounds.width.isFinite, bounds.height.isFinite,
              bounds.size.width > 0, bounds.size.height > 0 else { return nil }
        let left = max(0, bounds.minX.rounded())
        let top = max(0, bounds.minY.rounded())
        let right = min(size.width, bounds.maxX.rounded())
        let bottom = min(size.height, bounds.maxY.rounded())
        // Tesseract's crop excludes a two-pixel border on every side.
        guard right - left > 4, bottom - top > 4 else { return nil }
        return CGRect(x: left, y: top, width: right - left, height: bottom - top)
    }

    static func clean(_ text: String) -> String {
        text.split { $0.isNewline || $0 == "\t" }
            .joined(separator: " ")
            .trimmingCharacters(in: .whitespacesAndNewlines)
    }
}

struct TextPiece {
    let text: String
    let box: CGRect
}

extension TableReader {
    /// In Vision coordinates, the highest y value is at the top of the picture.
    static func estimateGrid(_ pieces: [TextPiece]) -> [[String]] {
        let sorted = pieces.filter { !$0.text.isEmpty }.sorted { $0.box.midY > $1.box.midY }
        var rows: [[TextPiece]] = []
        for piece in sorted {
            if let first = rows.last?.first,
               first.box.midY - piece.box.midY <= 0.55 * max(first.box.height, piece.box.height) {
                rows[rows.count - 1].append(piece)
            } else {
                rows.append([piece])
            }
        }
        let ordered = rows.map { $0.sorted { $0.box.minX < $1.box.minX } }
        guard let anchors = ordered.max(by: { $0.count < $1.count }) else { return [] }

        // Use the fullest row as a template. Match either edge or the center
        // to support left-aligned labels, right-aligned numbers, and headers.
        return ordered.map { row in
            var result = Array(repeating: "", count: anchors.count)
            var next = 0
            for (index, piece) in row.enumerated() {
                func distance(_ column: Int) -> CGFloat {
                    let box = anchors[column].box
                    return min(abs(box.minX - piece.box.minX), abs(box.midX - piece.box.midX),
                               abs(box.maxX - piece.box.maxX))
                }
                // Reserve room for all remaining values, even on sparse rows.
                let last = anchors.count - (row.count - index)
                let column = (next...last).min { distance($0) < distance($1) } ?? next
                result[column] = piece.text
                next = column + 1
            }
            return result
        }
    }
}
