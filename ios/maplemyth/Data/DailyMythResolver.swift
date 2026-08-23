import Foundation

enum DailyMythResolver {
    nonisolated static let contentYear = 2025

    nonisolated static func dayIndex(for date: Date, calendar sourceCalendar: Calendar) -> Int {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = sourceCalendar.timeZone
        let components = calendar.dateComponents([.month, .day], from: date)
        let month = components.month ?? 1
        let day = components.day ?? 1
        let normalizedDay = month == 2 && day == 29 ? 28 : day
        let normalized = calendar.date(
            from: DateComponents(year: contentYear, month: month, day: normalizedDay)
        ) ?? calendar.date(from: DateComponents(year: contentYear, month: 1, day: 1))!
        return calendar.ordinality(of: .day, in: .year, for: normalized) ?? 1
    }

    nonisolated static func moving(_ date: Date, by days: Int, calendar: Calendar) -> Date {
        var gregorian = Calendar(identifier: .gregorian)
        gregorian.timeZone = calendar.timeZone
        return gregorian.date(byAdding: .day, value: days, to: date) ?? date
    }
}
