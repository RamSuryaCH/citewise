#if canImport(SwiftUI)
import CitewiseCore
import Foundation
import Observation

enum ViewState: Equatable {
    case idle
    case loading
    case answered(QueryResponse)
    case refused(String)
    case failed(String)
}

/// Holds the question and the result of the last request. Logic stays in `CitewiseClient`.
@MainActor @Observable
final class QueryViewModel {
    var question = ""
    private(set) var state: ViewState = .idle
    /// Citation highlighted in the list; set by tapping a marker or a row.
    var selectedCitationID: Int?

    var isLoading: Bool { state == .loading }
    var canAsk: Bool {
        !isLoading && !question.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    /// `k` of `nil` lets the server pick its default.
    func ask(baseURL: String, k: Int?) async {
        guard canAsk else { return }
        guard let url = Self.serverURL(from: baseURL) else {
            state = .failed("The server address is not a valid http(s) URL.")
            return
        }
        state = .loading
        selectedCitationID = nil
        do {
            let response = try await CitewiseClient(baseURL: url).query(question, k: k)
            state = response.refused ? .refused(response.answer) : .answered(response)
        } catch {
            state = .failed(error.localizedDescription)
        }
    }

    static func serverURL(from text: String) -> URL? {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let url = URL(string: trimmed), let scheme = url.scheme?.lowercased(),
              scheme == "http" || scheme == "https", url.host != nil
        else { return nil }
        return url
    }
}
#endif
