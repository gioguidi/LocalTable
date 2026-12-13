import Foundation
import ImageIO
import UniformTypeIdentifiers
import Vision

extension LocalTableOCR {
    /// Re-read disputed crops independently, without the table detector's layout or text.
    /// A missing line is not evidence for an empty cell. Preserve nulls and input order.
    static func recheck() async throws -> [String: Any] {
        let limit = 32_000_000
        var data = Data()
        while let part = try FileHandle.standardInput.read(upToCount: 65_536), !part.isEmpty {
            guard data.count + part.count <= limit else { return ["error": "Cell images too large."] }
            data.append(part)
        }
        guard let message = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let crops = message["crops"] as? [Any], crops.count <= 100 else {
            return ["error": "Expected up to 100 PNG cell images."]
        }

        var request = RecognizeTextRequest()
        request.recognitionLevel = .fast
        request.recognitionLanguages = ["en-US", "it-IT"].map { Locale.Language(identifier: $0) }
        request.usesLanguageCorrection = false
        request.minimumTextHeightFraction = 0
        var results = [Any](repeating: NSNull(), count: crops.count)
        var pixelsRemaining = 60_000_000
        for (index, crop) in crops.enumerated() {
            try Task.checkCancellation()
            guard let encoded = crop as? String,
                  let image = decodeCrop(encoded, budget: pixelsRemaining) else { continue }
            pixelsRemaining -= image.width * image.height
            guard let lines = try? await request.perform(on: image) else { continue }
            let candidates = lines.compactMap { $0.topCandidates(1).first }.filter {
                $0.confidence.isFinite && !$0.string.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            }
            guard let best = candidates.max(by: {
                if $0.confidence == $1.confidence { return $0.string.count < $1.string.count }
                return $0.confidence < $1.confidence
            }) else { continue }
            let text = best.string.split { $0.isNewline || $0 == "\t" }.joined(separator: " ")
                .trimmingCharacters(in: .whitespacesAndNewlines)
            results[index] = ["text": text, "confidence": min(1, max(0, best.confidence))]
        }
        return ["texts": results]
    }

    private static func decodeCrop(_ encoded: String, budget: Int) -> CGImage? {
        guard encoded.utf8.count <= 6_000_000,
              let png = Data(base64Encoded: encoded),
              let source = CGImageSourceCreateWithData(png as CFData, nil),
              CGImageSourceGetType(source) as String? == UTType.png.identifier,
              CGImageSourceGetCount(source) == 1,
              let info = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
              let width = info[kCGImagePropertyPixelWidth] as? Int,
              let height = info[kCGImagePropertyPixelHeight] as? Int,
              (1...4200).contains(width), (1...4200).contains(height),
              width * height <= budget else { return nil }
        return CGImageSourceCreateImageAtIndex(source, 0, nil)
    }
}
