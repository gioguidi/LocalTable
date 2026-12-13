import SwiftUI
import TableCore

struct ContentView: View {
    @Bindable var session: Session
    @State private var showSource = true
    @State private var isTargeted = false

    var body: some View {
        VStack(spacing: 0) {
            if session.busy {
                VStack(spacing: 14) {
                    ProgressView()
                    Text("Reading the table on this Mac…").font(.headline)
                    Text("The first scan can take a minute or two.").foregroundStyle(.secondary)
                }.frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if session.ready {
                review
            } else {
                welcome
            }
            Divider()
            footer
        }
        .frame(minWidth: 660, minHeight: 485)
        .overlay { if isTargeted { RoundedRectangle(cornerRadius: 16).stroke(Color.accentColor, lineWidth: 3) } }
        .dropDestination(for: URL.self) { urls, _ in
            guard let url = urls.first, url.isFileURL else { return false }
            session.open(url)
            return true
        } isTargeted: { isTargeted = $0 }
        .toolbar {
            if session.ready {
                ToolbarItemGroup {
                    Button("From Clipboard", systemImage: "doc.on.clipboard") { session.paste() }
                        .help("Read a copied picture (⇧⌘V)")
                    Button("Open Picture", systemImage: "folder") { session.open() }.help("Open picture (⌘O)")
                    Toggle("Show Picture", systemImage: "photo", isOn: $showSource).help("Show original picture")
                }
            }
        }
        .alert("LocalTable", isPresented: Binding(
            get: { session.problem != nil }, set: { if !$0 { session.problem = nil } }
        )) { Button("OK") { session.problem = nil } } message: { Text(session.problem ?? "") }
    }

    private var welcome: some View {
        VStack(spacing: 16) {
            Image(systemName: "tablecells.viewfinder")
                .font(.system(size: 55, weight: .light))
                .foregroundStyle(.green)
            Text("Turn a picture into cells").font(.system(size: 25, weight: .semibold))
            Text("Drag a picture here, or press ⌃⇧⌘4 to copy part of your screen.")
                .foregroundStyle(.secondary)
            HStack(spacing: 12) {
                Button("Open Picture…", systemImage: "folder") { session.open() }
                Button("From Clipboard", systemImage: "doc.on.clipboard") { session.paste() }
                    .buttonStyle(.borderedProminent).keyboardShortcut("v")
            }.controlSize(.large).padding(.top, 6)
            if !session.integrated {
                Button("Try an example") { session.sample() }.buttonStyle(.link)
            }
        }.frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private var review: some View {
        VSplitView {
            if showSource, let image = session.source {
                PicturePreview(image: image, label: session.sourceLabel)
                    .id(session.revision).frame(minHeight: 90, idealHeight: 205, maxHeight: .infinity)
            }
            VStack(spacing: 0) {
                HStack(spacing: 12) {
                    if session.tables.count > 1 {
                        Picker("Table", selection: $session.selected) {
                            ForEach(session.tables.indices, id: \.self) { i in
                                Text("Table \(i + 1) of \(session.tables.count)").tag(i)
                            }
                        }.labelsHidden().fixedSize()
                    } else { Text("Review cells").font(.headline) }
                    Text("\(session.current.count) rows × \(session.current.first?.count ?? 0) columns")
                        .foregroundStyle(.secondary).font(.callout)
                    Spacer()
                    if session.estimated {
                        Label("Check estimated layout", systemImage: "exclamationmark.triangle")
                            .foregroundStyle(.orange).font(.callout)
                    } else {
                        Text("Click a cell to edit").foregroundStyle(.secondary).font(.callout)
                    }
                }.padding(.horizontal, 16).padding(.vertical, 10)
                Divider()
                CellGrid(session: session, index: session.selected)
                    .id("\(session.revision)-\(session.selected)")
            }.frame(minHeight: 160, idealHeight: 275, maxHeight: .infinity)
        }
    }

    private var footer: some View {
        HStack(spacing: 12) {
            if session.ready {
                Picker("Numbers", selection: $session.numbers) {
                    Text("Automatic").tag(Workbook.Numbers.automatic)
                    Text("US  ·  1,234.56").tag(Workbook.Numbers.us)
                    Text("Italian  ·  1.234,56").tag(Workbook.Numbers.italian)
                    Text("Keep as text").tag(Workbook.Numbers.text)
                }.fixedSize().help("For insertion and .xlsx files. Automatic keeps ambiguous values like 1,234 as text.")
                Spacer()
                if let status = session.status {
                    Text(status).font(.callout).foregroundStyle(.secondary).lineLimit(2)
                }
            } else {
                Label("Processed on this Mac", systemImage: "lock").foregroundStyle(.secondary)
                Spacer()
            }
            if session.integrated || session.busy {
                Button("Cancel") { session.cancel() }.keyboardShortcut(.cancelAction)
            }
            if session.ready {
                Button("Save .xlsx…") { session.save() }
                Button(session.address.map { "Insert at \($0)" } ?? "Copy for Excel") { session.transfer() }
                    .buttonStyle(.borderedProminent).help("⌘Return")
            }
        }.controlSize(.large).padding(.horizontal, 16).frame(minHeight: 62)
    }
}

private struct PicturePreview: View {
    let image: NSImage
    let label: String
    @State private var zoom = 1.0

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Label(label, systemImage: "photo").lineLimit(1).truncationMode(.middle)
                Spacer()
                Button("Zoom out", systemImage: "minus.magnifyingglass") { zoom = max(1, zoom - 0.5) }
                    .disabled(zoom == 1)
                Button(zoom == 1 ? "Fit" : "\(Int(zoom * 100))%") { zoom = 1 }
                Button("Zoom in", systemImage: "plus.magnifyingglass") { zoom = min(5, zoom + 0.5) }
                    .disabled(zoom == 5)
            }.font(.callout).foregroundStyle(.secondary).buttonStyle(.borderless)
                .padding(.horizontal, 16).padding(.vertical, 7)
            GeometryReader { bounds in
                ScrollView([.horizontal, .vertical]) {
                    Image(nsImage: image).resizable().scaledToFit()
                        .frame(width: bounds.size.width * zoom, height: bounds.size.height * zoom)
                }
            }.padding(.horizontal, 12).padding(.bottom, 10)
        }
    }
}
