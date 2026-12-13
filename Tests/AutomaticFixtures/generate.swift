// Run with swift generate.swift in this directory. No service or OCR is used.
import AppKit

struct Sample {
    let name: String
    let font: String
    let bold: String
    let size: Int
    let style: Style
    let left: Set<Int>
    let cells: [[String]]
}

enum Style { case grid, banded, lines, plain, darkHeader }

let samples = [
    Sample(name: "budget", font: "HelveticaNeue", bold: "HelveticaNeue-Bold", size: 19, style: .grid, left: [0], cells: [
        ["Expense", "Budget", "Actual", "Variance", "Change"],
        ["Equipment", "$8,400.00", "$9,240.00", "$840.00", "+10.0%"],
        ["Rent", "$3,375.00", "$3,375.00", "$0.00", "0.0%"],
        ["Freight", "$1,120.00", "$952.00", "($168.00)", "-15.0%"],
        ["Travel", "$2,500.00", "$2,487.50", "($12.50)", "-0.5%"],
        ["Legal fees", "$0.00", "$1,089.60", "$1,089.60", ""],
        ["Software", "$10,025.00", "$9,022.50", "($1,002.50)", "-10.0%"],
        ["Training", "$750.00", "$0.00", "($750.00)", "-100.0%"]
    ]),
    Sample(name: "invoices", font: "ArialMT", bold: "Arial-BoldMT", size: 21, style: .banded, left: [0,1], cells: [
        ["Fattura", "Sede", "Imponibile", "IVA", "Totale"],
        ["00413", "Bologna", "€3.501,00", "22%", "€4.271,22"],
        ["00417", "Milano", "€1.099,90", "10%", "€1.209,89"],
        ["00420", "Torino", "€812,02", "22%", "€990,66"],
        ["00429", "Napoli", "€270,50", "0%", "€270,50"],
        ["00502", "Como", "€15.550,00", "4%", "€16.172,00"],
        ["00509", "Roma", "€64,98", "22%", "€79,28"],
        ["00512", "Rimini", "€2.013,10", "10%", "€2.214,41"]
    ]),
    Sample(name: "financing", font: "TimesNewRomanPSMT", bold: "TimesNewRomanPS-BoldMT", size: 22, style: .lines, left: [0], cells: [
        ["Cash activity", "Jan", "Feb", "Mar", "Apr"],
        ["Opening balance", "9,360", "10,744", "12,608", "8,598"],
        ["Receipts", "2,004", "3,278", "1,800", "1,902"],
        ["Payments", "(620)", "(1,344)", "(810)", "(726)"],
        ["New borrowing", "", "0", "", "3,000"],
        ["Debt retired", "", "", "(5,000)", "0"],
        ["Fees", "0", "(70)", "0", "(30)"],
        ["Net movement", "1,384", "1,864", "(4,010)", "4,146"],
        ["Closing balance", "10,744", "12,608", "8,598", "12,744"]
    ]),
    Sample(name: "trains", font: "Verdana", bold: "Verdana-Bold", size: 16, style: .darkHeader, left: [0,1,5], cells: [
        ["Service", "Destination", "Leaves", "Track", "Delay", "Status"],
        ["R 302", "Camden", "07:05", "2", "0", "On time"],
        ["L 104", "Oxford", "07:18", "12", "8", "Delayed"],
        ["R 318", "Hudson", "07:22", "5", "0", "Boarding"],
        ["M 550", "Belmont", "07:31", "", "", "Cancelled"],
        ["L 112", "New Haven", "07:45", "4", "15", "Delayed"],
        ["R 322", "Richmond", "08:01", "7", "0", "On time"]
    ]),
    Sample(name: "spreads", font: "Menlo-Regular", bold: "Menlo-Bold", size: 17, style: .plain, left: [0], cells: [
        ["Maturity", "Yield", "Prior", "Move (bp)"],
        ["3 months", "4.105%", "4.080%", "+2.5"],
        ["6 months", "4.002%", "4.002%", "0.0"],
        ["1 year", "3.991%", "4.018%", "-2.7"],
        ["2 years", "3.860%", "3.817%", "+4.3"],
        ["5 years", "3.802%", "3.820%", "-1.8"],
        ["10 years", "4.011%", "4.091%", "-8.0"],
        ["30 years", "4.508%", "4.407%", "+10.1"]
    ])
]

func rgb(_ r: Int, _ g: Int, _ b: Int) -> NSColor {
    NSColor(deviceRed: CGFloat(r)/255, green: CGFloat(g)/255, blue: CGFloat(b)/255, alpha: 1)
}

func render(_ sample: Sample) throws -> Int {
    let rows = sample.cells
    let count = rows[0].count
    precondition(rows.allSatisfy { $0.count == count })
    let margin = 18
    let padding = max(12, sample.size * 3 / 4)
    let rowHeight = sample.size * 2 + 3
    let attributes: [[NSAttributedString.Key: Any]] = rows.indices.map { r in
        let name = r == 0 ? sample.bold : sample.font
        guard let font = NSFont(name: name, size: CGFloat(sample.size)) else {
            fatalError("Missing font " + name)
        }
        return [.font: font, .foregroundColor: (sample.style == .darkHeader && r == 0) ? NSColor.white : rgb(25,35,46)]
    }
    let widths = (0..<count).map { c in
        let largest = rows.indices.map { r in
            Int(ceil(rows[r][c].size(withAttributes: attributes[r]).width))
        }.max()!
        return max(5 * sample.size, largest + padding * 2)
    }
    let width = widths.reduce(2 * margin, +)
    let height = margin * 2 + rows.count * rowHeight
    let image = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: height, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: image)
    NSColor.white.setFill()
    NSRect(x: 0, y: 0, width: width, height: height).fill()
    for (r, row) in rows.enumerated() {
        let y = height - margin - (r+1) * rowHeight
        var x = margin
        for (c, text) in row.enumerated() {
            let box = NSRect(x: x, y: y, width: widths[c], height: rowHeight)
            if r == 0 && sample.style == .darkHeader {
                rgb(24,61,80).setFill()
                box.fill()
            } else if r == 0 && [.grid, .banded].contains(sample.style) {
                rgb(224,235,244).setFill()
                box.fill()
            } else if sample.style == .banded && r % 2 == 0 {
                rgb(242,246,250).setFill()
                box.fill()
            }
            rgb(182,193,202).setFill()
            if [.grid, .lines, .darkHeader].contains(sample.style) {
                NSRect(x: x, y: y, width: widths[c], height: 1).fill()
            }
            if sample.style == .grid {
                NSRect(x: x, y: y, width: 1, height: rowHeight).fill()
                if c == count - 1 { NSRect(x: x + widths[c] - 1, y: y, width: 1, height: rowHeight).fill() }
            }
            let textSize = text.size(withAttributes: attributes[r])
            let origin = NSPoint(x: (sample.left.contains(c) ? box.minX + CGFloat(padding) : box.maxX - CGFloat(padding) - textSize.width).rounded(), y: (box.midY - textSize.height / 2).rounded())
            if !text.isEmpty {
                let target = NSRect(origin: origin, size: textSize)
                precondition(box.insetBy(dx: 8, dy: 4).contains(target), "Text exceeds padded bounds in " + sample.name)
                text.draw(at: origin, withAttributes: attributes[r])
            }
            x += widths[c]
        }
        precondition(x + margin == width && y >= margin)
    }
    NSGraphicsContext.restoreGraphicsState()
    let png = image.representation(using: .png, properties: [:])!
    let decoded = NSBitmapImageRep(data: png)!
    precondition(decoded.pixelsWide == width && decoded.pixelsHigh == height)
    // Check the rendered pixels independently of font metrics and compare with the cell mask.
    for (r, row) in rows.enumerated() {
        var x = margin
        let y = margin + r * rowHeight
        for (c, text) in row.enumerated() {
            let inverted = sample.style == .darkHeader && r == 0
            var ink = 0
            for yy in (y+2)..<(y + rowHeight-2) {
                for xx in (x+2)..<(x + widths[c]-2) {
                    let color = decoded.colorAt(x: xx, y: yy)!.usingColorSpace(.deviceRGB)!
                    if inverted ? color.redComponent > 0.75 : color.redComponent < 0.50 {
                        precondition(xx >= x+4 && xx < x+widths[c]-4 && yy >= y+3 && yy < y+rowHeight-3, "Ink near cell edge in " + sample.name)
                        ink += 1
                    }
                }
            }
            precondition(text.isEmpty ? ink == 0 : ink > 5, "Unexpected ink count in " + sample.name)
            x += widths[c]
        }
    }
    let json = try JSONSerialization.data(withJSONObject: ["cells": rows], options: [.prettyPrinted, .sortedKeys])
    try png.write(to: URL(fileURLWithPath: sample.name + ".png"), options: .atomic)
    try json.write(to: URL(fileURLWithPath: sample.name + ".json"), options: .atomic)
    print(sample.name, width, "x", height, rows.count * count, "cells verified")
    return rows.count * count
}

var total = 0
for sample in samples { total += try render(sample) }
print(total, "cells verified across", samples.count, "tables")
