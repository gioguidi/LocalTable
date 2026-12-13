import AppKit
import UniformTypeIdentifiers

@MainActor
enum ImageSource {
    enum InputError: LocalizedError {
        case noImage, invalid, noText, tooLarge
        var errorDescription: String? {
            switch self {
            case .noImage: "No picture on the clipboard. Copy the image itself or take a screenshot with ⌃⇧⌘4."
            case .invalid: "This image couldn’t be opened. Try a PNG or JPEG."
            case .noText: "No readable text found. Try cropping more closely around the table."
            case .tooLarge: "This image is over 80 MB. Please crop a smaller area."
            }
        }
    }

    static func read(_ url: URL) throws -> Data {
        guard url.isFileURL else { throw InputError.invalid }
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        if let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize, size > 80_000_000 {
            throw InputError.tooLarge
        }
        return try Data(contentsOf: url)
    }

    static func clipboard(_ pasteboard: NSPasteboard) throws -> Data {
        for type in [NSPasteboard.PasteboardType.png, .tiff, .init(UTType.jpeg.identifier)] {
            if let bytes = pasteboard.data(forType: type), !bytes.isEmpty { return bytes }
        }
        if let list = pasteboard.readObjects(forClasses: [NSURL.self],
                                              options: [.urlReadingFileURLsOnly: true,
                                                        .urlReadingContentsConformToTypes: [UTType.image.identifier]]),
           let file = list.first as? URL {
            return try read(file)
        }
        throw InputError.noImage
    }

    static func pick() -> URL? {
        let panel = NSOpenPanel()
        panel.title = "Choose a picture of a table"
        panel.allowedContentTypes = [.png, .jpeg, .tiff, .heic, .heif, .webP, .bmp, .gif]
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        return panel.runModal() == .OK ? panel.url : nil
    }

    static func example() throws -> Data {
        guard let url = Bundle.main.url(forResource: "Example", withExtension: "png") else { throw InputError.invalid }
        return try read(url)
    }

    static func saveLocation() -> URL? {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = "Table.xlsx"
        if let xlsx = UTType(filenameExtension: "xlsx") { panel.allowedContentTypes = [xlsx] }
        return panel.runModal() == .OK ? panel.url : nil
    }
}
