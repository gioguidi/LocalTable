import AppKit
import Observation
import TableCore

@MainActor
@Observable
final class Session {
    let address: String?
    private let mode: String
    private var started = false
    private var job: Task<Void, Never>?
    var tables: [ReadTable] = []
    var selected = 0
    var numbers = Workbook.Numbers.automatic
    var source: NSImage?
    var sourceLabel = ""
    var busy = false
    var problem: String?
    var status: String?
    var revision = UUID()

    var integrated: Bool { address != nil }
    var ready: Bool { tables.indices.contains(selected) && !busy }
    var current: [[String]] { ready ? tables[selected].cells : [] }
    var estimated: Bool { ready && tables[selected].estimated }

    init() {
        let args = CommandLine.arguments
        if args.count == 4 && args[1] == "--excel" && ["clipboard", "file"].contains(args[2])
            && args[3].wholeMatch(of: /[A-Z]{1,3}[1-9][0-9]{0,6}/) != nil {
            mode = args[2]
            address = args[3]
        } else {
            mode = args.contains("--check") ? "check" : ""
            address = nil
        }
    }

    func start() async {
        guard !started else { return }
        started = true
        if integrated { NSApp.activate(ignoringOtherApps: true) }
        switch mode {
        case "clipboard": paste()
        case "file": open()
        case "check": await check()
        default: break
        }
    }

    func paste() { load("Clipboard") { try ImageSource.clipboard(.general) } }

    func open() {
        if let url = ImageSource.pick() {
            open(url)
        } else if integrated && !ready {
            cancel()
        }
    }

    func open(_ url: URL) { load(url.lastPathComponent) { try ImageSource.read(url) } }
    func sample() { load("Example") { try ImageSource.example() } }

    private func load(_ label: String, bytes: () throws -> Data) {
        do {
            let data = try bytes()
            guard data.count <= 80_000_000 else { throw ImageSource.InputError.tooLarge }
            guard let picture = NSImage(data: data) else { throw ImageSource.InputError.invalid }
            job?.cancel()
            status = nil
            problem = nil
            busy = true
            job = Task {
                do {
                    let result = try await TableReader.read(data)
                    try Task.checkCancellation()
                    guard !result.isEmpty else { throw ImageSource.InputError.noText }
                    source = picture
                    sourceLabel = label
                    selected = 0
                    tables = result
                    revision = UUID()
                } catch {
                    if Task.isCancelled { return }
                    problem = error.localizedDescription
                }
                busy = false
                job = nil
            }
        } catch {
            problem = error.localizedDescription
        }
    }

    func cancel() {
        job?.cancel()
        job = nil
        busy = false
        if integrated { NSApp.terminate(nil) }
    }

    func change(row: Int, column: Int, value: String, table: Int) {
        guard tables.indices.contains(table),
              tables[table].cells.indices.contains(row),
              tables[table].cells[row].indices.contains(column) else { return }
        tables[table].cells[row][column] = value
        status = nil
    }

    func transfer() {
        NSApp.keyWindow?.makeFirstResponder(nil)
        guard ready else { return }
        if integrated {
            do { finish(try Transfer.excel(current, numbers: numbers)) }
            catch { problem = error.localizedDescription }
        } else {
            let text = Transfer.clipboard(current)
            let board = NSPasteboard.general
            board.prepareForNewContents(with: .currentHostOnly)
            if board.setString(text, forType: .string) {
                status = "Copied. Paste into Excel with ⌘V."
            } else { problem = "Couldn’t copy the table. Try saving a workbook." }
        }
    }

    func save() {
        NSApp.keyWindow?.makeFirstResponder(nil)
        guard ready, let url = ImageSource.saveLocation() else { return }
        do {
            try Workbook.data(for: current, numbers: numbers).write(to: url, options: .atomic)
            status = "Saved \(url.lastPathComponent)"
        } catch { problem = error.localizedDescription }
    }

    private func finish(_ reply: String) {
        FileHandle.standardOutput.write(Data(reply.utf8))
        NSApp.terminate(nil)
    }

    // Exercise the signed app, including its clipboard decoder, without touching the system clipboard.
    private func check() async {
        do {
            let board = NSPasteboard.withUniqueName()
            defer { board.releaseGlobally() }
            board.setData(try ImageSource.example(), forType: .png)
            let data = try ImageSource.clipboard(board)
            let result = try await TableReader.read(data)
            guard let first = result.first else { throw ImageSource.InputError.noText }
            finish(try Transfer.excel(first.cells, numbers: numbers))
        } catch { finish("ERROR|" + error.localizedDescription) }
    }
}
