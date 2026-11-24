// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "CitewiseClient",
    platforms: [.macOS(.v14), .iOS(.v17)],
    products: [
        .library(name: "CitewiseCore", targets: ["CitewiseCore"]),
        .executable(name: "CitewiseApp", targets: ["CitewiseApp"]),
    ],
    targets: [
        // Platform-neutral: models, HTTP client, answer parsing. Builds on Linux.
        .target(name: "CitewiseCore"),
        // SwiftUI app. Compiles to a stub on platforms without SwiftUI.
        .executableTarget(name: "CitewiseApp", dependencies: ["CitewiseCore"]),
        .testTarget(
            name: "CitewiseCoreTests",
            dependencies: ["CitewiseCore"],
            resources: [.copy("Fixtures")]
        ),
    ]
)
