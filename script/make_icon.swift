import AppKit

let directory = URL(fileURLWithPath: CommandLine.arguments[1])
for scale in [1,2] {
    for dimension in [16,32,80,128,256,512] {
        if dimension == 80 && (CommandLine.arguments.count < 3 || scale == 2) { continue }
        let px = scale * dimension
        let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: px, pixelsHigh: px,
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        rep.size = NSSize(width: 1024, height: 1024)
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
        let background = NSBezierPath(roundedRect: NSRect(x: 83, y: 83, width: 858, height: 858), xRadius: 204, yRadius: 204)
        NSGradient(starting: NSColor(srgbRed: 0.10, green: 0.75, blue: 0.53, alpha: 1),
                   ending: NSColor(srgbRed: 0.01, green: 0.28, blue: 0.28, alpha: 1))!.draw(in: background, angle: -62)
        NSColor.white.setStroke()
        for corner in 0..<4 {
            NSGraphicsContext.saveGraphicsState()
            let t = NSAffineTransform()
            t.translateX(by: 512, yBy: 512)
            t.rotate(byDegrees: CGFloat(corner * 90))
            t.concat()
            let bracket = NSBezierPath()
            bracket.lineCapStyle = .round
            bracket.lineWidth = 44
            bracket.move(to: NSPoint(x: -293, y: 169))
            bracket.line(to: NSPoint(x: -293, y: 224))
            bracket.curve(to: NSPoint(x: -224, y: 293), controlPoint1: NSPoint(x: -293, y: 272), controlPoint2: NSPoint(x: -272, y: 293))
            bracket.line(to: NSPoint(x: -169, y: 293))
            bracket.stroke()
            NSGraphicsContext.restoreGraphicsState()
        }
        for row in 0..<3 {
            for col in 0..<2 {
                (row == 2 ? NSColor(srgbRed: 0.74, green: 1, blue: 0.73, alpha: 1) : .white).setFill()
                let cell = NSRect(x: col == 0 ? 302 : 570, y: 336 + 126 * row, width: col == 0 ? 242 : 152, height: 100)
                NSBezierPath(roundedRect: cell, xRadius: 15, yRadius: 15).fill()
            }
        }
        NSGraphicsContext.restoreGraphicsState()
        let name = "icon_\(dimension)x\(dimension)" + (scale == 2 ? "@2x" : "") + ".png"
        try rep.representation(using: .png, properties: [:])!.write(to: directory.appending(path: name))
    }
}
