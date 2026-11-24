import Foundation

public enum CitewiseError: Error, Equatable, LocalizedError {
    /// The question was empty or whitespace. No request was sent.
    case emptyQuestion
    /// The server answered with a non-2xx status. `detail` is FastAPI's error message, if any.
    case http(status: Int, detail: String?)
    /// The request never produced an HTTP response (offline, refused connection, timeout).
    case transport(String)
    /// The response body did not match the expected JSON.
    case decoding(String)

    public var errorDescription: String? {
        switch self {
        case .emptyQuestion:
            return "Enter a question first."
        case .http(let status, let detail):
            let hint: String
            switch status {
            case 400: hint = "The server rejected the request."
            case 404: hint = "The server has no such endpoint or document."
            case 413: hint = "The upload is too large."
            case 422: hint = "The question or settings are invalid."
            case 502: hint = "The server could not reach its model server. Ollama may be down."
            case 500...599: hint = "The server hit an internal error."
            default: hint = "Unexpected response from the server."
            }
            let suffix = detail.map { " (\($0))" } ?? ""
            return "\(hint) [HTTP \(status)]\(suffix)"
        case .transport(let message):
            return "Could not reach the server: \(message)"
        case .decoding(let message):
            return "Unexpected response format: \(message)"
        }
    }
}
