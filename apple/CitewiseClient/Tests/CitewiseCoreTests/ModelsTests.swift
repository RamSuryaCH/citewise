import XCTest
@testable import CitewiseCore

final class ModelsTests: XCTestCase {
    func testDecodeAnswer() throws {
        let response = try JSONDecoder().decode(QueryResponse.self, from: fixture("query_answer"))
        XCTAssertFalse(response.refused)
        XCTAssertEqual(response.citations.count, 3)
        let first = try XCTUnwrap(response.citations.first)
        XCTAssertEqual(first.id, 1)
        XCTAssertEqual(first.page, 2)
        XCTAssertEqual(first.source, "eval/corpus/containers.pdf")
        XCTAssertEqual(first.chunkId, "9a2940b1eaeb2aee:1")
        XCTAssertEqual(first.docId, "9a2940b1eaeb2aee")
        XCTAssertEqual(first.score, 0.7063, accuracy: 1e-9)
        XCTAssertNil(response.citations[2].page)
        XCTAssertEqual(AnswerFormatter.referencedIDs(in: response.answer), [1])
    }

    func testDecodeRefused() throws {
        let response = try JSONDecoder().decode(QueryResponse.self, from: fixture("query_refused"))
        XCTAssertTrue(response.refused)
        XCTAssertTrue(response.citations.isEmpty)
        XCTAssertFalse(response.answer.isEmpty)
    }

    func testDecodeHealth() throws {
        let health = try JSONDecoder().decode(Health.self, from: fixture("health"))
        XCTAssertEqual(health, Health(status: "ok", embedder: "ollama", generator: "ollama", chunks: 22))
    }

    func testCitationLabels() throws {
        let response = try JSONDecoder().decode(QueryResponse.self, from: fixture("query_answer"))
        XCTAssertEqual(response.citations[0].sourceFilename, "containers.pdf")
        XCTAssertEqual(response.citations[0].locationLabel, "p. 2")
        XCTAssertEqual(response.citations[0].scoreLabel, "0.71")
        XCTAssertEqual(response.citations[2].locationLabel, "chars 551–1155")
    }

    func testQueryRequestOmitsNilK() throws {
        let json = try JSONSerialization.jsonObject(with: JSONEncoder().encode(QueryRequest(question: "hi")))
        XCTAssertEqual(json as? [String: String], ["question": "hi"])
        let withK = try JSONSerialization.jsonObject(with: JSONEncoder().encode(QueryRequest(question: "hi", k: 3)))
        XCTAssertEqual((withK as? [String: Any])?["k"] as? Int, 3)
    }

    func testErrorDetailString() throws {
        let data = Data(#"{"detail":"Check Ollama."}"#.utf8)
        XCTAssertEqual(try JSONDecoder().decode(APIErrorDetail.self, from: data).message, "Check Ollama.")
    }

    func testErrorDetailValidationArray() throws {
        let data = Data(#"{"detail":[{"type":"string_too_short","loc":["body","question"],"msg":"String should have at least 1 character","input":""}]}"#.utf8)
        XCTAssertEqual(
            try JSONDecoder().decode(APIErrorDetail.self, from: data).message,
            "question: String should have at least 1 character"
        )
    }
}
