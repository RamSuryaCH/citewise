#if canImport(SwiftUI)
import SwiftUI

@main
struct CitewiseApp: App {
    var body: some Scene {
        WindowGroup("Citewise") {
            QueryView()
                #if os(macOS)
                .frame(minWidth: 520, minHeight: 480)
                #endif
        }
    }
}
#else
@main
struct CitewiseApp {
    static func main() {
        print("CitewiseApp requires macOS or iOS")
    }
}
#endif
