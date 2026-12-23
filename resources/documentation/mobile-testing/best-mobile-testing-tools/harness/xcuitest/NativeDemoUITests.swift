import XCTest

final class NativeDemoUITests: XCTestCase {
  override func setUpWithError() throws {
    continueAfterFailure = false
  }

  func testNativeDemo_IncrementsTwiceAndCloses() throws {
    let app = XCUIApplication()
    app.launch()

    XCTAssertTrue(app.otherElements["screen.events"].waitForExistence(timeout: 20))

    let debugTab = app.tabBars.buttons["tab.debug"]
    XCTAssertTrue(debugTab.waitForExistence(timeout: 5))
    debugTab.tap()
    XCTAssertTrue(app.otherElements["screen.debug"].waitForExistence(timeout: 5))

    let openNativeDemo = app.descendants(matching: .any)["debug.openNativeDemo"]
    for _ in 0..<8 where !openNativeDemo.exists {
      app.swipeUp()
    }
    XCTAssertTrue(openNativeDemo.waitForExistence(timeout: 2))
    openNativeDemo.tap()

    let increment = app.buttons["nativeDemo.incrementButton"]
    XCTAssertTrue(increment.waitForExistence(timeout: 5))
    XCTAssertEqual(app.staticTexts["nativeDemo.counter"].label, "0")

    increment.tap()
    increment.tap()
    XCTAssertEqual(app.staticTexts["nativeDemo.counter"].label, "2")

    app.buttons["nativeDemo.closeButton"].tap()
    XCTAssertTrue(app.otherElements["screen.debug"].waitForExistence(timeout: 5))
  }
}
