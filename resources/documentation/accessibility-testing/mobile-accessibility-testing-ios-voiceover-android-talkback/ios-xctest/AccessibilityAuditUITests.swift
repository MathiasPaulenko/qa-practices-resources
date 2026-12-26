import XCTest

@MainActor
final class AccessibilityAuditUITests: XCTestCase {
    private let app = XCUIApplication()

    override func setUp() {
        super.setUp()
        continueAfterFailure = true
        app.launch()
    }

    func testLoginScreenPassesAutomatedAudit() throws {
        guard #available(iOS 17.0, *) else {
            throw XCTSkip("performAccessibilityAudit requires iOS 17 or later")
        }

        XCTAssertTrue(
            app.textFields["emailTextField"].waitForExistence(timeout: 5),
            "The login fixture must expose emailTextField as an accessibility element"
        )

        // Audits only the screen currently visible in the UI test.
        try app.performAccessibilityAudit(
            for: [.sufficientElementDescription, .hitRegion, .contrast]
        )
    }

    func testVoiceOverAnnouncementMatchesPassScript() throws {
        guard #available(iOS 27.0, *) else {
            throw XCTSkip("XCUIVoiceOverService requires iOS 27 or later")
        }

        let voiceOver = XCUIDevice.shared.voiceOverService
        try voiceOver.enable()
        defer { try? voiceOver.disable() }

        var utterances: [String] = []
        for _ in 0..<10 {
            let output = try voiceOver.moveForward()
            utterances.append(output.utterance)
            if output.utterance.contains("Email address") {
                break
            }
        }

        let transcript = utterances.joined(separator: "\n")
        let attachment = XCTAttachment(string: transcript)
        attachment.name = "voiceover-login-transcript"
        attachment.lifetime = .keepAlways
        add(attachment)

        XCTAssertTrue(
            utterances.contains { $0.contains("Email address") && $0.localizedCaseInsensitiveContains("text field") },
            "Expected VoiceOver to announce the email field name and role. Transcript:\n\(transcript)"
        )
    }
}
