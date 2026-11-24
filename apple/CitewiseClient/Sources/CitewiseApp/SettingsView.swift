#if canImport(SwiftUI)
import SwiftUI

/// Storage keys shared by the settings and the query screen.
enum SettingsKey {
    static let baseURL = "baseURL"
    static let useCustomK = "useCustomK"
    static let k = "k"
}

enum Defaults {
    static let baseURL = "http://127.0.0.1:8000"
    static let k = 4
}

/// Server address and optional number of passages to retrieve.
struct SettingsView: View {
    @AppStorage(SettingsKey.baseURL) private var baseURL = Defaults.baseURL
    @AppStorage(SettingsKey.useCustomK) private var useCustomK = false
    @AppStorage(SettingsKey.k) private var k = Defaults.k

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            TextField("Server URL", text: $baseURL)
                .textFieldStyle(.roundedBorder)
                .autocorrectionDisabled()
                #if os(iOS)
                .textInputAutocapitalization(.never)
                .keyboardType(.URL)
                #endif
            Toggle("Set number of passages (k)", isOn: $useCustomK)
            if useCustomK {
                Stepper("k = \(k)", value: $k, in: 1...50)
            }
        }
        .padding(.vertical, 4)
    }
}
#endif
