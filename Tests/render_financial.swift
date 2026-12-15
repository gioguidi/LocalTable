// Driven by benchmark_financial.py. No OCR or Excel inputs are used.
import AppKit

struct Table: Decodable {
    let cells: [[String]]
    let font: String
    let size: Int
    let effect: String
}

func render(_ table: Table) throws -> Data {
    let rows = table.cells
    let columns = rows[0].indices
    let size = table.size
    let compact = table.effect == "compact"
    let padding = compact ? size / 2 : size
    let margin = size, height = compact ? (7 * size + 3) / 4 : 2 * size
    guard let font = NSFont(name: table.font, size: CGFloat(size)) else {
        fatalError("Missing font " + table.font)
    }
    let attributes: [[NSAttributedString.Key: Any]] = rows.indices.map { r in
        let strong = r == 0 || (table.effect == "ledger" && r == rows.count - 1)
        let face = strong ? NSFontManager.shared.convert(font, toHaveTrait: .boldFontMask) : font
        let dark = table.effect == "navy" && r == 0
        let ink = table.effect == "faded" ? NSColor(deviceWhite: 0.38, alpha: 1) : NSColor.black
        return [.font: face, .foregroundColor: dark ? NSColor.white : ink]
    }
    let widths = columns.map { c in
        let largest = rows.indices.map { r in
            Int(ceil(rows[r][c].size(withAttributes: attributes[r]).width))
        }.max()!
        return max(size * 5, largest + padding * 2)
    }
    let width = widths.reduce(2 * margin, +)
    let pageHeight = height * rows.count + 2 * margin
    let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: pageHeight,
                                  bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                  colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
    NSColor.white.setFill()
    NSRect(x: 0, y: 0, width: width, height: pageHeight).fill()
    if table.effect == "tilt" || table.effect == "copy" {
        let transform = NSAffineTransform()
        transform.rotate(byDegrees: table.effect == "tilt" ? 0.45 : -0.35)
        transform.concat()
    }
    for (r, row) in rows.enumerated() {
        var x = margin
        let y = pageHeight - margin - (r+1) * height
        for (c, text) in row.enumerated() {
            let box = NSRect(x: x, y: y, width: widths[c], height: height)
            if table.effect == "navy" && r == 0 {
                NSColor(deviceRed: 0.08, green: 0.17, blue: 0.3, alpha: 1).setFill()
                box.fill()
            } else if table.effect == "bands" && r % 2 == 1 {
                NSColor(deviceRed: 0.8, green: 0.92, blue: 1, alpha: 1).setFill()
                box.fill()
            }
            if table.effect == "grid" {
                NSColor(deviceWhite: 0.75, alpha: 1).setStroke()
                NSBezierPath(rect: box.insetBy(dx: 0.5, dy: 0.5)).stroke()
            } else if table.effect == "ledger" && (r == 0 || r == rows.count - 1) {
                NSColor.black.setFill()
                NSRect(x: x, y: r == 0 ? y : y + height - 1, width: widths[c], height: 1).fill()
            } else if table.effect == "rules" && (r == 0 || r == rows.count - 1) {
                NSColor.black.setFill()
                NSRect(x: x, y: y, width: widths[c], height: 1).fill()
            }
            let bounds = text.size(withAttributes: attributes[r])
            var left = c == 0 ? box.minX + CGFloat(padding) : box.maxX - CGFloat(padding) - bounds.width
            if r == 0 && c > 0 && table.effect == "ledger" { left = box.midX - bounds.width / 2 }
            let origin = NSPoint(x: left.rounded(), y: (box.midY - bounds.height / 2).rounded())
            precondition(box.insetBy(dx: 3, dy: 2).contains(NSRect(origin: origin, size: bounds)))
            text.draw(at: origin, withAttributes: attributes[r])
            x += widths[c]
        }
    }
    NSGraphicsContext.restoreGraphicsState()
    if table.effect == "jpeg" || table.effect == "copy" {
        let jpeg = bitmap.representation(using: .jpeg, properties: [.compressionFactor: 0.45])!
        return NSBitmapImageRep(data: jpeg)!.representation(using: .png, properties: [:])!
    }
    return bitmap.representation(using: .png, properties: [:])!
}

let destination = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let tables = try JSONDecoder().decode([String: Table].self, from: FileHandle.standardInput.readDataToEndOfFile())
for (name, table) in tables {
    precondition(!name.contains("/") && !name.contains("."))
    try autoreleasepool {
        try render(table).write(to: destination.appendingPathComponent(name + ".png"), options: .atomic)
    }
}
