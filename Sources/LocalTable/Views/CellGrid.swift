import SwiftUI
import TableCore

/// NSTableView keeps the column headings visible and reuses fields in long tables.
struct CellGrid: NSViewRepresentable {
    let session: Session
    let index: Int

    func makeCoordinator() -> Coordinator { Coordinator(session, index) }

    func makeNSView(context: Context) -> NSScrollView {
        let scroll = NSScrollView()
        scroll.hasVerticalScroller = true
        scroll.hasHorizontalScroller = true
        scroll.autohidesScrollers = true
        let view = NSTableView()
        view.style = .plain
        view.rowHeight = 29
        view.gridStyleMask = [.solidHorizontalGridLineMask, .solidVerticalGridLineMask]
        view.selectionHighlightStyle = .none
        view.allowsColumnReordering = false
        view.columnAutoresizingStyle = .noColumnAutoresizing
        view.intercellSpacing = NSSize(width: 10, height: 1)
        let cells = session.tables[index].cells
        let width = cells.first?.count ?? 0
        for i in -1..<width {
            let column = NSTableColumn(identifier: .init(String(i)))
            column.title = i < 0 ? "" : Transfer.column(i)
            column.headerCell.alignment = .center
            if i < 0 {
                column.width = 45
                column.resizingMask = []
            } else {
                let length = cells.prefix(100).map { $0[i].count }.max() ?? 0
                let size = max(95, min(320, length * 8 + 24))
                column.width = max(CGFloat(size), min(215, 655 / CGFloat(width)))
                column.minWidth = 55
            }
            view.addTableColumn(column)
        }
        view.dataSource = context.coordinator
        view.delegate = context.coordinator
        scroll.documentView = view
        return scroll
    }

    func updateNSView(_ nsView: NSScrollView, context: Context) {}

    @MainActor final class Coordinator: NSObject, NSTableViewDataSource, NSTableViewDelegate, NSTextFieldDelegate {
        let session: Session
        let index: Int
        init(_ session: Session, _ index: Int) {
            self.session = session
            self.index = index
        }

        func numberOfRows(in tableView: NSTableView) -> Int {
            session.tables.indices.contains(index) ? session.tables[index].cells.count : 0
        }

        func tableView(_ tableView: NSTableView, viewFor tableColumn: NSTableColumn?, row: Int) -> NSView? {
            guard let tableColumn, let col = Int(tableColumn.identifier.rawValue),
                  session.tables.indices.contains(index),
                  session.tables[index].cells.indices.contains(row) else { return nil }
            let reuseID = NSUserInterfaceItemIdentifier(col < 0 ? "number" : "value")
            let field = (tableView.makeView(withIdentifier: reuseID, owner: self) as? CellField) ?? CellField()
            field.identifier = reuseID
            field.rowIndex = row
            field.colIndex = col
            field.isEditable = col >= 0
            field.isSelectable = col >= 0
            field.isBezeled = false
            field.drawsBackground = false
            field.usesSingleLineMode = true
            field.lineBreakMode = .byTruncatingTail
            field.delegate = self
            field.font = .monospacedDigitSystemFont(ofSize: col < 0 ? 11 : 13, weight: .regular)
            field.textColor = col < 0 ? .secondaryLabelColor : .labelColor
            if col < 0 {
                field.stringValue = String(row + 1)
                field.alignment = .center
            } else {
                guard session.tables[index].cells[row].indices.contains(col) else { return nil }
                let value = session.tables[index].cells[row][col]
                field.stringValue = value
                field.toolTip = value
                field.setAccessibilityLabel("Cell \(Transfer.column(col))\(row + 1)")
                field.alignment = value.last.map { $0.isNumber || "%)".contains($0) } == true ? .right : .left
            }
            return field
        }

        func controlTextDidChange(_ note: Notification) {
            guard let field = note.object as? CellField else { return }
            field.toolTip = field.stringValue
            session.change(row: field.rowIndex, column: field.colIndex, value: field.stringValue, table: index)
        }
    }
}

private final class CellField: NSTextField {
    var rowIndex = 0
    var colIndex = 0
}
