//
//  maplemythUITests.swift
//  maplemythUITests
//
//  Created by izowooi on 8/23/26.
//

import XCTest

final class maplemythUITests: XCTestCase {
    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    @MainActor
    func testDailySettingsSearchAndFavoriteJourney() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--reset-ui-test-state"]
        app.launch()

        let hero = app.images["today.hero"]
        XCTAssertTrue(hero.waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["today.description"].exists)

        let todayDetail = app.buttons["today.detail"]
        XCTAssertTrue(todayDetail.waitForExistence(timeout: 5))
        todayDetail.tap()
        XCTAssertTrue(app.staticTexts["출처와 이미지"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["인물 출처"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["이미지 출처·생성 정보"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["라이선스·이용 조건"].waitForExistence(timeout: 5))
        app.navigationBars.buttons.element(boundBy: 0).tap()

        let settings = app.buttons["today.settings"]
        XCTAssertTrue(settings.exists)
        settings.tap()
        XCTAssertTrue(app.navigationBars["설정"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["읽기"].exists)
        app.buttons["완료"].tap()

        hero.swipeLeft()
        XCTAssertTrue(hero.waitForExistence(timeout: 5))

        app.tabBars.buttons["인물"].tap()
        let search = app.searchFields.firstMatch
        XCTAssertTrue(search.waitForExistence(timeout: 5))
        search.tap()
        search.typeText("아킬레우스")

        let achilles = app.staticTexts["아킬레우스"].firstMatch
        XCTAssertTrue(achilles.waitForExistence(timeout: 5))
        achilles.tap()

        let favorite = app.buttons["favorite.achilles"]
        XCTAssertTrue(favorite.waitForExistence(timeout: 5))
        favorite.tap()
        app.navigationBars.buttons.element(boundBy: 0).tap()

        app.tabBars.buttons["즐겨찾기"].tap()
        XCTAssertTrue(app.staticTexts["아킬레우스"].firstMatch.waitForExistence(timeout: 5))
    }

    @MainActor
    func testLaunchPerformance() throws {
        measure(metrics: [XCTApplicationLaunchMetric()]) {
            let app = XCUIApplication()
            app.launchArguments = ["--reset-ui-test-state"]
            app.launch()
        }
    }
}
