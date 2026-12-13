import SwiftUI
import TableCore

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool { true }
}

@main
struct LocalTableApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
    @State private var session = Session()

    var body: some Scene {
        Window("LocalTable", id: "table") {
            ContentView(session: session)
                .task { await session.start() }
        }
        .defaultSize(width: 780, height: 610)
        .restorationBehavior(.disabled)
        .commands {
            CommandGroup(replacing: .newItem) {
                Button("Open Picture…") { session.open() }.keyboardShortcut("o")
                Button("Read Clipboard Image") { session.paste() }
                    .keyboardShortcut("v", modifiers: [.command, .shift])
                Divider()
                Button("Save Excel Workbook…") { session.save() }.keyboardShortcut("s")
                    .disabled(!session.ready)
                Button(session.integrated ? "Insert in Excel" : "Copy for Excel") { session.transfer() }
                    .keyboardShortcut(.return, modifiers: .command).disabled(!session.ready)
            }
        }
    }
}
