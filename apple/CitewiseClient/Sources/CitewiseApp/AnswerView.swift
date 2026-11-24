#if canImport(SwiftUI)
import CitewiseCore
import SwiftUI

/// Answer text with `[n]` markers rendered as tappable links.
struct AnswerView: View {
    let answer: String
    let onSelect: (Int) -> Void

    private static let scheme = "citewise-citation"

    var body: some View {
        Text(Self.attributed(answer))
            .textSelection(.enabled)
            .frame(maxWidth: .infinity, alignment: .leading)
            .environment(\.openURL, OpenURLAction { url in
                guard url.scheme == Self.scheme, let id = Int(url.host ?? "") else {
                    return .systemAction
                }
                onSelect(id)
                return .handled
            })
    }

    static func attributed(_ answer: String) -> AttributedString {
        var result = AttributedString()
        for segment in AnswerFormatter.segments(from: answer) {
            switch segment {
            case .text(let text):
                result += AttributedString(text)
            case .citation(let id):
                var token = AttributedString("[\(id)]")
                token.link = URL(string: "\(scheme)://\(id)")
                token.font = .body.bold()
                token.foregroundColor = .accentColor
                result += token
            }
        }
        return result
    }
}
#endif
