import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/// Client for the citewise HTTP API.
public struct CitewiseClient {
    public let baseURL: URL
    private let transport: HTTPTransport
    private let decoder: JSONDecoder

    /// Generation on a laptop can be slow, so queries get a long timeout.
    static let queryTimeout: TimeInterval = 120

    public init(baseURL: URL, transport: HTTPTransport, decoder: JSONDecoder = JSONDecoder()) {
        self.baseURL = baseURL
        self.transport = transport
        self.decoder = decoder
    }

    public init(baseURL: URL, session: URLSession = .shared, decoder: JSONDecoder = JSONDecoder()) {
        self.init(baseURL: baseURL, transport: URLSessionTransport(session: session), decoder: decoder)
    }

    /// Asks a question. The text is trimmed; blank input throws ``CitewiseError/emptyQuestion``
    /// without touching the network.
    public func query(_ question: String, k: Int? = nil) async throws -> QueryResponse {
        let trimmed = question.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw CitewiseError.emptyQuestion }

        var request = URLRequest(url: baseURL.appendingPathComponent("query"))
        request.httpMethod = "POST"
        request.timeoutInterval = Self.queryTimeout
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        request.httpBody = try JSONEncoder().encode(QueryRequest(question: trimmed, k: k))
        return try await perform(request)
    }

    public func health() async throws -> Health {
        var request = URLRequest(url: baseURL.appendingPathComponent("health"))
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        return try await perform(request)
    }

    private func perform<T: Decodable>(_ request: URLRequest) async throws -> T {
        let data: Data
        let response: HTTPURLResponse
        do {
            (data, response) = try await transport.send(request)
        } catch let error as CitewiseError {
            throw error
        } catch is CancellationError {
            throw CancellationError()
        } catch {
            throw CitewiseError.transport(error.localizedDescription)
        }

        guard (200..<300).contains(response.statusCode) else {
            let detail = try? decoder.decode(APIErrorDetail.self, from: data).message
            throw CitewiseError.http(status: response.statusCode, detail: detail)
        }
        do {
            return try decoder.decode(T.self, from: data)
        } catch {
            throw CitewiseError.decoding(String(describing: error))
        }
    }
}
