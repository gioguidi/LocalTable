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
