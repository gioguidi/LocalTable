import Foundation
import Testing
import TableCore

struct WorkbookTests {
    @Test func safeNumbers() {
        for raw in ["00123", "1234567890123456", "2/12/26", "1-1", "=1+1", "+SUM(B2)", "@A1", "-cmd",
                    "1,234", "1.234", "1,2,3", "–", "", "$", "+", "(%)", "1e3", "1 2"] {
            #expect(Workbook.numericValue(raw, numbers: .automatic) == nil)
        }
        #expect(Workbook.numericValue("1,234", numbers: .us)?.value == 1234)
        #expect(Workbook.numericValue("1,234", numbers: .italian)?.value == 1.234)
        #expect(Workbook.numericValue("1.234", numbers: .us)?.value == 1.234)
        #expect(Workbook.numericValue("1.234", numbers: .italian)?.value == 1234)
        #expect(Workbook.numericValue("200", numbers: .text) == nil)
    }

    @Test func financialAmounts() throws {
        let cases: [(String, Double, Bool)] = [
            ("$ (126)", -126, false), ("€ (10.25)", -10.25, false),
            ("（9,098.16）", -9098.16, false), ("（412.50)", -412.50, false),
            ("− $ 20.75", -20.75, false), ("$−12", -12, false),
            ("(1.234,50) €", -1234.50, false), ("＄（１５．１０）", -15.10, false),
            ("－３．５０％", -0.035, true), ("＋45", 45, false),
            (" $1,234.50 ", 1234.50, false), ("1.234,00 €", 1234, false),
            ("(£ 2,100.25)", -2100.25, false), ("−5", -5, false), ("0,5%", 0.005, true),
            ("(13.50%)", -0.135, true), ("100%", 1, true), ("345.25 %", 3.4525, true)
        ]
        for (raw, expected, percent) in cases {
            let result = try #require(Workbook.numericValue(raw, numbers: .automatic))
            #expect(result.value == expected)
            #expect(result.percent == percent)
        }
    }

    @Test func internationalAmountsAndMasks() throws {
        let cells = [["CHF 1’200.60", "12,70 EUR", "R$ 1.250,00", "₩2 500", "(0,30) %"]]
        let xml = String(decoding: try Workbook.data(for: cells), as: UTF8.self)
        for code in ["&quot;CHF &quot;#,##0.00", "&quot;EUR &quot;0.00",
                     "&quot;R$ &quot;#,##0.00", "&quot;₩&quot;#,##0", "0.00%"] {
            #expect(xml.contains(code))
        }
        #expect(xml.contains("<v>-0.0030</v>"))
        for raw in ["1'00", "2’400'560", "3’230 120", "CHF001", "EUR 12 USD", "GBP 12%",
                    "USD -₩40", "CHF 1,200", "ABC 123", "(-3)%", "(3%) %", "EUR =1+2"] {
            #expect(Workbook.numericValue(raw, numbers: .automatic) == nil)
        }
    }

    @Test func hintOnlyResolvesAmbiguity() {
        #expect(Workbook.numericValue("1,234", numbers: .automatic, columnHint: .us)?.value == 1234)
        #expect(Workbook.numericValue("1,234", numbers: .automatic, columnHint: .italian)?.value == 1.234)
        #expect(Workbook.numericValue("1.234,50", numbers: .automatic, columnHint: .us)?.value == 1234.50)
        #expect(Workbook.numericValue("1,234.50", numbers: .automatic, columnHint: .italian)?.value == 1234.50)
        #expect(Workbook.numericValue("1,234", numbers: .us, columnHint: .italian)?.value == 1234)
        #expect(Workbook.numericValue("1,234", numbers: .italian, columnHint: .text)?.value == 1.234)
        #expect(Workbook.numericValue("1,234", numbers: .text, columnHint: .us) == nil)
        #expect(Workbook.numericValue("1001", numbers: .automatic, columnHint: .text) == nil)
        for raw in ["（00123）", "＝２＋３", "００５０", "(−10)", "-(12)", "−", "–", "＄＋", "$5%", "€2€", "1.234.56"] {
            #expect(Workbook.numericValue(raw, numbers: .automatic, columnHint: .us) == nil)
        }
    }

    @Test func percentPrecision() throws {
        let rate = try #require(Workbook.numericValue("4.105%", numbers: .automatic, columnHint: .us))
        #expect(rate.value == 0.04105)
        #expect(rate.percentDigits == 3)
        #expect(Workbook.numericValue("4.080%", numbers: .us)?.percentDigits == 3)
        #expect(Workbook.numericValue("（1,2500%）", numbers: .italian)?.percentDigits == 4)
        #expect(Workbook.numericValue("0%", numbers: .automatic)?.percentDigits == 0)
    }

    @Test func workbookContents() throws {
        let row = ["=A1", "", "00123", "12.5%", "A & B <3", "_x000D_", "Hi\u{1}!"]
        let bytes = try Workbook.data(for: [row, ["42"], Array(repeating: "A", count: 27)])
        // All six parts are uncompressed UTF-8, so we can also inspect cell XML directly.
        let xml = String(decoding: bytes, as: UTF8.self)
        #expect(bytes.starts(with: [0x50, 0x4B, 0x03, 0x04]))
        #expect(bytes.suffix(22).starts(with: [0x50, 0x4B, 0x05, 0x06]))
        #expect(xml.contains("xl/worksheets/sheet1.xml"))
        #expect(xml.contains(#"<dimension ref="A1:AA3"/>"#))
        #expect(xml.contains(#"<c r="A1" t="inlineStr">"#))
        #expect(xml.contains(">=A1</t>"))
        #expect(!xml.contains("<f>"))
        #expect(!xml.contains(#"<c r="B1""#))
        #expect(xml.contains(#"<c r="C1" t="inlineStr">"#))
        #expect(xml.contains("<v>0.125</v>"))
        #expect(xml.contains("A &amp; B &lt;3"))
        #expect(xml.contains("_x005F_x000D_"))
        #expect(xml.contains("Hi!"))
        #expect(xml.contains(#"<c r="AA3""#))
        let text = try Workbook.data(for: [["42", "12.5%"]], numbers: .text)
        #expect(!String(decoding: text, as: UTF8.self).contains("<v>"))
    }

    @Test func workbookLimits() {
        #expect(throws: Workbook.ExportError.self) { try Workbook.data(for: []) }
        #expect(throws: Workbook.ExportError.self) { try Workbook.data(for: [Array(repeating: "", count: 16_385)]) }
        #expect(throws: Workbook.ExportError.self) { try Workbook.data(for: [[String(repeating: "a", count: 32_768)]]) }
    }
}
