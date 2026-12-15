import Foundation
import Testing
@testable import TableCore

struct RecognitionTests {
    private func piece(_ text: String, _ x: CGFloat, _ y: CGFloat, _ width: CGFloat = 30) -> TextPiece {
        TextPiece(text: text, box: CGRect(x: x, y: y, width: width, height: 14))
    }

    @Test func onlyRemoveAnEmptyRowWhenEveryLineMatchesRegularSpacing() {
        let cells = [["Category", "Value"], ["A", "100"], ["B", "80"], ["", ""], ["C", "70"], ["D", "30"]]
        var table = ReadTable(cells: cells, estimated: false)
        table.boxes = cells.indices.map { r in
            [0, 1].map { c in CGRect(x: 80 * c, y: 18 * r, width: 80, height: 18) }
        }
        func lines(_ space: Int) -> [TableReader.Line] {
            var result: [TableReader.Line] = []
            for (i, row) in cells.filter({ !$0[0].isEmpty }).enumerated() {
                for (c, text) in row.enumerated() {
                    let y = i * 20 + 4 + (i >= 3 ? space : 0)
                    result.append(.init(text: text, box: CGRect(x: 80 * c + 5, y: y, width: 50, height: 12)))
                }
            }
            return result
        }
        let corrected = TableReader.alignRows(table, lines: lines(0).reversed())
        #expect(corrected.cells == cells.filter { !$0[0].isEmpty })
        #expect(corrected.boxes?[3][1]?.minY == 60)
        #expect(TableReader.alignRows(table, lines: lines(20)).cells == cells)
        #expect(TableReader.alignRows(table, lines: Array(lines(0).dropLast())).cells == cells)
        var split = table
        split.cells[2][1] = ""
        split.cells[3][1] = "80"
        #expect(TableReader.alignRows(split, lines: lines(0)).cells == corrected.cells)
        #expect(TableReader.alignRows(split, lines: lines(20)).cells == split.cells)
        split.cells[3][0] = "Another label"
        #expect(TableReader.alignRows(split, lines: lines(0)).cells == split.cells)
        table.cells[1][1] = "101"
        #expect(TableReader.alignRows(table, lines: lines(0)).cells == table.cells)
    }

    @Test func includeAnIsolatedPeriodOnlyAboveAMatchingYearRow() {
        let cells = [["(in dollars)", "2024", "2023"], ["Gross", "2", "1"], ["Net", "1", "0"]]
        var table = ReadTable(cells: cells, estimated: false)
        table.boxes = cells.indices.map { r in
            [0, 1, 2].map { c in CGRect(x: c * 100, y: 24 + r * 26, width: 100, height: 26) }
        }
        let title = TableReader.Line(text: "Fiscal Years Ended July 3,", box: CGRect(x: 108, y: 11, width: 174, height: 12))
        let lines = cells[0].enumerated().map { c, text in
            TableReader.Line(text: text, box: CGRect(x: c * 100 + 5, y: 31, width: 80, height: 12))
        }
        let size = CGSize(width: 300, height: 110)
        let result = TableReader.includePeriod(table, lines: [title] + lines, size: size)
        #expect(result.cells == [[title.text, "", ""]] + cells)
        #expect(result.boxes?[0][0]?.maxY == 26)
        #expect(result.boxes?[1][1]?.minY == 26)
        #expect(result.boxes?[2] == table.boxes?[1])
        #expect(TableReader.includePeriod(table, lines: [title, title] + lines, size: size).cells == cells)
        #expect(TableReader.includePeriod(table, lines: [title] + lines.dropLast(), size: size).cells == cells)
        let other = TableReader.Line(text: "Revenue per unit", box: title.box)
        #expect(TableReader.includePeriod(table, lines: [other] + lines, size: size).cells == cells)
        table.cells[0][2] = "Total"
        #expect(TableReader.includePeriod(table, lines: [title] + lines, size: size).cells == table.cells)
    }

    @Test func sparseRowsPreservePositions() {
        let observed = [
            piece("99", 270, 61), piece("Fees", 10, 30), piece("$20,400", 115, 30, 65),
            piece("Item", 10, 90), piece("2024", 130, 90, 50), piece("2025", 250, 89, 50),
            piece("Cost of goods", 9, 60, 90), piece("75", 150, 0), piece("25", 270, 0)
        ]
        let expected = [
            ["Item", "2024", "2025"], ["Cost of goods", "", "99"],
            ["Fees", "$20,400", ""], ["", "75", "25"]
        ]
        #expect(TableReader.estimateGrid(observed) == expected)
    }

    @Test func unstructuredTextKeepsReadingOrder() {
        #expect(TableReader.estimateGrid([]).isEmpty)
        let lines = [piece("Second", 5, 20), piece("First", 8, 42), piece("", 10, 5)]
        #expect(TableReader.estimateGrid(lines) == [["First"], ["Second"]])
    }

    @Test func cellContentCannotShiftAdjacentCells() {
        #expect(TableReader.clean("  Gross\r\nprofit\t(USD) ") == "Gross profit (USD)")
        #expect(TableReader.clean(" 1\u{202F}200,00 ") == "1\u{202F}200,00")
    }

    @Test func invalidImage() async {
        await #expect(throws: CocoaError.self) {
            _ = try await TableReader.read(Data([0xFF, 0xFF, 0xFF]))
        }
    }

    @Test func cellCropsRoundToSharedPixelBoundaries() {
        let image = CGSize(width: 120, height: 40)
        let first = TableReader.pixelBox(CGRect(x: -1.2, y: 0.4, width: 61.9, height: 45), size: image)
        let second = TableReader.pixelBox(CGRect(x: 60.7, y: -4, width: 62, height: 47), size: image)
        #expect(first == CGRect(x: 0, y: 0, width: 61, height: 40))
        #expect(second == CGRect(x: 61, y: 0, width: 59, height: 40))
    }

    @Test func unusableCropsStayMissing() {
        let image = CGSize(width: 120, height: 40)
        for bounds in [CGRect.null, .zero, CGRect(x: 120, y: 0, width: 8, height: 10),
                       CGRect(x: 12, y: 2, width: 4, height: 13),
                       CGRect(x: 0, y: 36, width: 60, height: 10)] {
            #expect(TableReader.pixelBox(bounds, size: image) == nil)
        }
        #expect(ReadTable(cells: [["One"]], estimated: true).boxes == nil)
    }
}
