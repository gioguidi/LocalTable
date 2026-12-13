import AppKit
import TableCore

@main
enum TableCheck {
    static let expected = [
        ["Region", "Revenue", "Costs", "Margin"],
        ["Milan", "1250", "750", "40%"],
        ["Rome", "2400", "1800", "25%"],
        ["Turin", "3500", "2450", "30%"],
        ["Genoa", "1500", "900", "40%"]
    ]

    @MainActor static func sample() -> Data {
        let size = NSSize(width: 1128, height: 510)
        let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size.width), pixelsHigh: Int(size.height),
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
        NSColor.white.setFill()
        NSRect(origin: .zero, size: size).fill()
        for (r, row) in expected.enumerated() {
            for (c, item) in row.enumerated() {
                let box = NSRect(x: 24.0 + CGFloat(c) * 270, y: 395.0 - CGFloat(r) * 92, width: 270, height: 92)
                (r == 0 ? NSColor(calibratedRed: 0.02, green: 0.34, blue: 0.28, alpha: 1) : .white).setFill()
                box.fill()
                NSColor(white: 0.72, alpha: 1).setStroke()
                NSBezierPath(rect: box).stroke()
                let attrs: [NSAttributedString.Key: Any] = [
                    .font: NSFont.systemFont(ofSize: 35, weight: r == 0 ? .semibold : .regular),
                    .foregroundColor: r == 0 ? NSColor.white : NSColor.black
                ]
                let x = c == 0 ? box.minX + 24 : box.maxX - 24 - item.size(withAttributes: attrs).width
                item.draw(at: NSPoint(x: x, y: box.minY + 24), withAttributes: attrs)
            }
        }
        NSGraphicsContext.restoreGraphicsState()
        return bitmap.representation(using: .png, properties: [:])!
    }

    @MainActor static func main() async throws {
        let data = sample()
        if let path = CommandLine.arguments.dropFirst().first {
            try data.write(to: URL(fileURLWithPath: path))
        }
        let grids = try await TableReader.read(data)
        guard let table = grids.first else { print("No table"); exit(1) }
        print(try Transfer.excel(table.cells, numbers: .automatic))
        guard table.cells == expected, !table.estimated else { print("OCR did not match fixture"); exit(1) }
        print("5 × 4 grid matched the fixture")
    }
}
