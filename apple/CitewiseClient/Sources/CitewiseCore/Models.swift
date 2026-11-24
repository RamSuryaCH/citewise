import Foundation

/// Body of `POST /query`.
public struct QueryRequest: Codable, Equatable, Sendable {
    public var question: String
    /// Number of passages to retrieve. Omitted from the JSON when `nil`, so the server default applies.
    public var k: Int?

    public init(question: String, k: Int? = nil) {
        self.question = question
        self.k = k
    }
}

/// Response of `POST /query`.
public struct QueryResponse: Codable, Equatable, Hashable, Sendable {
    /// Answer text containing `[n]` markers that refer to `citations`.
    public var answer: String
    public var citations: [Citation]
    /// `true` when nothing relevant was indexed. `answer` then holds the refusal message.
    public var refused: Bool

    public init(answer: String, citations: [Citation], refused: Bool) {
        self.answer = answer
        self.citations = citations
        self.refused = refused
    }
}

/// A retrieved passage backing an answer. `id` matches the `[id]` marker in the answer text.
public struct Citation: Codable, Equatable, Hashable, Identifiable, Sendable {
    public var id: Int
    public var chunkId: String
    public var docId: String
    public var source: String
    /// 1-based PDF page, `nil` for Markdown and text files.
    public var page: Int?
    /// Character offsets of the chunk within the source segment.
    public var start: Int
    public var end: Int
    public var score: Double
    public var snippet: String

    public init(
        id: Int, chunkId: String, docId: String, source: String, page: Int?,
        start: Int, end: Int, score: Double, snippet: String
    ) {
        self.id = id
        self.chunkId = chunkId
        self.docId = docId
        self.source = source
        self.page = page
        self.start = start
        self.end = end
        self.score = score
        self.snippet = snippet
    }

    enum CodingKeys: String, CodingKey {
        case id
        case chunkId = "chunk_id"
        case docId = "doc_id"
        case source, page, start, end, score, snippet
    }
}

extension Citation {
    /// Last path component of `source`, e.g. `containers.pdf`.
    public var sourceFilename: String {
        source.split(separator: "/").last.map(String.init) ?? source
    }

    /// `"p. 2"` for paged sources, otherwise `"chars 0–655"`.
    public var locationLabel: String {
        if let page { return "p. \(page)" }
        return "chars \(start)–\(end)"
    }

    /// Similarity score with two decimals, e.g. `"0.71"`.
    public var scoreLabel: String {
        String(format: "%.2f", score)
    }
}

/// Response of `GET /health`.
public struct Health: Codable, Equatable, Sendable {
    public var status: String
    public var embedder: String
    public var generator: String
    public var chunks: Int

    public init(status: String, embedder: String, generator: String, chunks: Int) {
        self.status = status
        self.embedder = embedder
        self.generator = generator
        self.chunks = chunks
    }
}

/// FastAPI error body. `detail` is a string for `HTTPException`s and a list of
/// validation problems for 422 responses; both collapse into `message`.
public struct APIErrorDetail: Decodable, Equatable, Sendable {
    public let message: String

    private enum CodingKeys: String, CodingKey { case detail }

    /// One entry of the 422 `detail` array.
    private struct ValidationIssue: Decodable {
        let msg: String
        let loc: [LocationPart]?

        /// Location entries are strings (`"body"`) or integers (list indexes).
        enum LocationPart: Decodable {
            case text(String), index(Int)
            init(from decoder: Decoder) throws {
                let container = try decoder.singleValueContainer()
                if let int = try? container.decode(Int.self) {
                    self = .index(int)
                } else {
                    self = .text(try container.decode(String.self))
                }
            }
            var description: String {
                switch self {
                case .text(let text): return text
                case .index(let index): return String(index)
                }
            }
        }

        var summary: String {
            // Skip the leading "body"/"query" marker; keep the field path.
            let path = (loc ?? []).dropFirst().map(\.description).joined(separator: ".")
            return path.isEmpty ? msg : "\(path): \(msg)"
        }
    }

    public init(message: String) {
        self.message = message
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        if let text = try? container.decode(String.self, forKey: .detail) {
            message = text
        } else {
            let issues = try container.decode([ValidationIssue].self, forKey: .detail)
            message = issues.map(\.summary).joined(separator: "; ")
        }
    }
}
