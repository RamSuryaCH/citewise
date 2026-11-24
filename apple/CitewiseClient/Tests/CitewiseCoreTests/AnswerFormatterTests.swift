import XCTest
@testable import CitewiseCore

final class AnswerFormatterTests: XCTestCase {
    typealias S = AnswerFormatter.Segment

    func testSingleMarker() {
        XCTAssertEqual(
            AnswerFormatter.segments(from: "Use volumes [1]."),
            [.text("Use volumes "), .citation(1), .text(".")]
        )
    }

    func testAdjacentMarkers() {
        XCTAssertEqual(
            AnswerFormatter.segments(from: "Yes [2][3]"),
            [.text("Yes "), .citation(2), .citation(3)]
        )
    }

    func testCommaSeparatedMarker() {
        XCTAssertEqual(
            AnswerFormatter.segments(from: "See [1, 2] now"),
            [.text("See "), .citation(1), .citation(2), .text(" now")]
        )
    }

    func testNoMarkers() {
        XCTAssertEqual(AnswerFormatter.segments(from: "Plain."), [.text("Plain.")])
        XCTAssertEqual(AnswerFormatter.segments(from: ""), [])
    }

    func testNonNumericBracketsStayText() {
        for input in ["array[a] here", "empty [] x", "[1;2]", "[1,]", "[ ]", "unclosed [1", "[-1]"] {
            XCTAssertEqual(AnswerFormatter.segments(from: input), [.text(input)], input)
        }
    }

    func testBracketBeforeMarker() {
        XCTAssertEqual(
            AnswerFormatter.segments(from: "[a [1]"),
            [.text("[a "), .citation(1)]
        )
    }

    func testReferencedIDsOrderedAndUnique() {
        XCTAssertEqual(AnswerFormatter.referencedIDs(in: "A [3] B [1, 3] C [2][1]"), [3, 1, 2])
        XCTAssertEqual(AnswerFormatter.referencedIDs(in: "none"), [])
    }
}
