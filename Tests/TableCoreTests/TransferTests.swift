import Testing
import TableCore

@Test func frameAndText() throws {
    let grid = [["=1+2","00123","", "Sales\t2026"],["12.5%","1,234","(2.75)","A\nB"]]
    #expect(try Transfer.excel(grid, numbers: .automatic) == "LT1\nT=1+2\tT00123\tB\tTSales 2026\nP0.125\tT1,234\tN-2.75\tTA B\nEND")
    #expect(try Transfer.excel([["1.234,50"]], numbers: .italian) == "LT1\nN1234.5\nEND")
    #expect(try Transfer.excel([["11%"]], numbers: .text) == "LT1\nT11%\nEND")
    #expect(throws: Workbook.ExportError.self) { try Transfer.excel([["1"],["a","2"]], numbers: .automatic) }
    #expect(Transfer.column(16_383) == "XFD")
}

@Test func plainTextCopy() {
    #expect(Transfer.clipboard([[" +2+1","=20","-3.12","\t@X","a\nb"],["","70%"]]) == "' +2+1\t'=20\t-3.12\t' @X\ta b\n\t70%")
}

@Test func localizedNumbersInTypedAndPlainTransfers() throws {
    let cells = [["-CHF 1’200.20", "+1'000", "(4,50) %", "EUR012"]]
    #expect(try Transfer.excel(cells, numbers: .automatic) == "LT1\nN-1200.2\tN1000.0\tP-0.045\tTEUR012\nEND")
    #expect(Transfer.clipboard(cells) == "'-CHF 1’200.20\t'+1'000\t(4,50) %\tEUR012")
}
