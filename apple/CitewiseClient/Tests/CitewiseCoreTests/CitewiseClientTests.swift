import XCTest
@testable import CitewiseCore

final class CitewiseClientTests: XCTestCase {
    let baseURL = URL(string: "http://127.0.0.1:8000")!

    private func client(_ transport: StubTransport) -> CitewiseClient {
        CitewiseClient(baseURL: baseURL, transport: transport)
    }

    func testQuerySuccess() async throws {
        let stub = StubTransport(body: try fixture("query_answer"))
        let response = try await client(stub).query("  How do I keep data?\n", k: 4)

        XCTAssertEqual(response.citations.count, 3)
        let request = try XCTUnwrap(stub.requests.first)
        XCTAssertEqual(request.url?.absoluteString, "http://127.0.0.1:8000/query")
        XCTAssertEqual(request.httpMethod, "POST")
        XCTAssertEqual(request.value(forHTTPHeaderField: "Content-Type"), "application/json")
        let sent = try JSONDecoder().decode(QueryRequest.self, from: try XCTUnwrap(request.httpBody))
        XCTAssertEqual(sent, QueryRequest(question: "How do I keep data?", k: 4))
    }

    func testQueryRefusedIsNotAnError() async throws {
        let stub = StubTransport(body: try fixture("query_refused"))
        let response = try await client(stub).query("Unrelated?")
        XCTAssertTrue(response.refused)
    }

    func testHealth() async throws {
        let stub = StubTransport(body: try fixture("health"))
        let health = try await client(stub).health()
        XCTAssertEqual(health.chunks, 22)
        XCTAssertEqual(stub.requests.first?.url?.path, "/health")
        XCTAssertEqual(stub.requests.first?.httpMethod, "GET")
    }

    func testBaseURLWithTrailingSlash() async throws {
        let stub = StubTransport(body: try fixture("health"))
        _ = try await CitewiseClient(baseURL: URL(string: "http://host:1/")!, transport: stub).health()
        XCTAssertEqual(stub.requests.first?.url?.absoluteString, "http://host:1/health")
    }

    func testBadGatewayMapsToHTTPErrorWithDetail() async throws {
        let body = Data(#"{"detail":"Model server request failed (ConnectError)."}"#.utf8)
        let stub = StubTransport(status: 502, body: body)
        do {
            _ = try await client(stub).query("hello")
            XCTFail("expected error")
        } catch let error as CitewiseError {
            XCTAssertEqual(error, .http(status: 502, detail: "Model server request failed (ConnectError)."))
            XCTAssertTrue(try XCTUnwrap(error.errorDescription).contains("Ollama"))
        }
    }

    func testValidationArrayDetail() async throws {
        let body = Data(#"{"detail":[{"loc":["body","k"],"msg":"Input should be less than or equal to 50","type":"less_than_equal"}]}"#.utf8)
        let stub = StubTransport(status: 422, body: body)
        do {
            _ = try await client(stub).query("hello", k: 99)
            XCTFail("expected error")
        } catch let error as CitewiseError {
            XCTAssertEqual(error, .http(status: 422, detail: "k: Input should be less than or equal to 50"))
        }
    }

    func testHTTPErrorWithUnparseableBodyHasNilDetail() async throws {
        let stub = StubTransport(status: 500, body: Data("oops".utf8))
        do {
            _ = try await client(stub).health()
            XCTFail("expected error")
        } catch let error as CitewiseError {
            XCTAssertEqual(error, .http(status: 500, detail: nil))
        }
    }

    func testEmptyQuestionDoesNotCallTransport() async {
        let stub = StubTransport(body: Data())
        for question in ["", "   ", "\n\t "] {
            do {
                _ = try await client(stub).query(question)
                XCTFail("expected error")
            } catch {
                XCTAssertEqual(error as? CitewiseError, .emptyQuestion)
            }
        }
        XCTAssertTrue(stub.requests.isEmpty)
    }

    func testDecodingFailure() async {
        let stub = StubTransport(body: Data(#"{"answer":"x"}"#.utf8))
        do {
            _ = try await client(stub).query("hello")
            XCTFail("expected error")
        } catch let error as CitewiseError {
            guard case .decoding = error else { return XCTFail("got \(error)") }
        } catch {
            XCTFail("unexpected \(error)")
        }
    }

    func testTransportFailure() async {
        let stub = StubTransport(error: URLError(.cannotConnectToHost))
        do {
            _ = try await client(stub).health()
            XCTFail("expected error")
        } catch let error as CitewiseError {
            guard case .transport = error else { return XCTFail("got \(error)") }
        } catch {
            XCTFail("unexpected \(error)")
        }
    }
}
