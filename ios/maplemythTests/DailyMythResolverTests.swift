import Foundation
import Testing
@testable import maplemyth

@Suite("Daily myth date mapping")
struct DailyMythResolverTests {
    private var calendar: Calendar {
        var calendar = Calendar(identifier: .gregorian)
        calendar.locale = Locale(identifier: "en_US_POSIX")
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        return calendar
    }

    @Test("A non-leap year maps to every 1-based content day")
    func nonLeapYear() throws {
        #expect(DailyMythResolver.dayIndex(for: try date(2025, 1, 1), calendar: calendar) == 1)
        #expect(DailyMythResolver.dayIndex(for: try date(2025, 2, 28), calendar: calendar) == 59)
        #expect(DailyMythResolver.dayIndex(for: try date(2025, 3, 1), calendar: calendar) == 60)
        #expect(DailyMythResolver.dayIndex(for: try date(2025, 12, 31), calendar: calendar) == 365)
    }

    @Test("Leap day repeats February 28 without shifting March")
    func leapYear() throws {
        #expect(DailyMythResolver.dayIndex(for: try date(2028, 2, 28), calendar: calendar) == 59)
        #expect(DailyMythResolver.dayIndex(for: try date(2028, 2, 29), calendar: calendar) == 59)
        #expect(DailyMythResolver.dayIndex(for: try date(2028, 3, 1), calendar: calendar) == 60)
        #expect(DailyMythResolver.dayIndex(for: try date(2028, 12, 31), calendar: calendar) == 365)
    }

    @Test("Moving across a year boundary wraps to January 1")
    func yearBoundary() throws {
        let december31 = try date(2031, 12, 31)
        let january1 = DailyMythResolver.moving(december31, by: 1, calendar: calendar)

        #expect(calendar.component(.year, from: january1) == 2032)
        #expect(DailyMythResolver.dayIndex(for: december31, calendar: calendar) == 365)
        #expect(DailyMythResolver.dayIndex(for: january1, calendar: calendar) == 1)
    }

    @Test("The mapping remains Gregorian when the user's calendar is not")
    func nonGregorianPreference() throws {
        let absoluteDate = try date(2026, 8, 23)
        var hebrew = Calendar(identifier: .hebrew)
        hebrew.timeZone = calendar.timeZone
        var islamic = Calendar(identifier: .islamicUmmAlQura)
        islamic.timeZone = calendar.timeZone

        #expect(DailyMythResolver.dayIndex(for: absoluteDate, calendar: hebrew) == 235)
        #expect(DailyMythResolver.dayIndex(for: absoluteDate, calendar: islamic) == 235)
    }

    private func date(_ year: Int, _ month: Int, _ day: Int) throws -> Date {
        try #require(calendar.date(from: DateComponents(year: year, month: month, day: day)))
    }
}
