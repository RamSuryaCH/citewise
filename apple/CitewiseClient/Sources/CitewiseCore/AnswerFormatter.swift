/// Splits answer text into plain text and `[n]` citation markers.
public enum AnswerFormatter {
    public enum Segment: Equatable, Hashable, Sendable {
        case text(String)
        case citation(Int)
    }

    /// Parses `[1]`, `[2][3]` and `[1, 2]` into `.citation` segments.
    /// A group such as `[1, 2]` yields one segment per number. Brackets that do not
    /// hold a comma-separated list of integers (`[a]`, `[]`, `[1;2]`) stay plain text.
    /// Adjacent text is merged into a single `.text` segment.
    public static func segments(from answer: String) -> [Segment] {
        let chars = Array(answer)
        var result: [Segment] = []
        var text = ""
        var i = 0

        func flushText() {
            if !text.isEmpty { result.append(.text(text)) }
            text = ""
        }

        while i < chars.count {
            if chars[i] == "[", let (ids, next) = marker(in: chars, from: i) {
                flushText()
                result.append(contentsOf: ids.map(Segment.citation))
                i = next
            } else {
                text.append(chars[i])
                i += 1
            }
        }
        flushText()
        return result
    }

    /// Citation ids referenced in `answer`, in order of first appearance, without duplicates.
    public static func referencedIDs(in answer: String) -> [Int] {
        var seen = Set<Int>()
        var ids: [Int] = []
        for case .citation(let id) in segments(from: answer) where seen.insert(id).inserted {
            ids.append(id)
        }
        return ids
    }

    /// Reads a marker starting at `chars[start] == "["`. Returns the ids and the index after `]`.
    private static func marker(in chars: [Character], from start: Int) -> ([Int], Int)? {
        guard let close = chars[start...].firstIndex(of: "]") else { return nil }
        let inner = String(chars[(start + 1)..<close])
        let parts = inner.split(separator: ",", omittingEmptySubsequences: false)
            .map { $0.trimmingCharacters(in: .whitespaces) }
        let ids = parts.compactMap { part -> Int? in
            part.allSatisfy({ $0.isASCII && $0.isNumber }) ? Int(part) : nil
        }
        guard !parts.isEmpty, ids.count == parts.count else { return nil }
        return (ids, close + 1)
    }
}
