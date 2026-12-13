// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "LocalTable",
    platforms: [.macOS(.v26)],
    targets: [
        .target(name: "TableCore"),
        .executableTarget(name: "LocalTable", dependencies: ["TableCore"]),
        .executableTarget(name: "LocalTableOCR", dependencies: ["TableCore"]),
        .executableTarget(name: "TableCheck", dependencies: ["TableCore"]),
        .testTarget(name: "TableCoreTests", dependencies: ["TableCore"])
    ]
)
