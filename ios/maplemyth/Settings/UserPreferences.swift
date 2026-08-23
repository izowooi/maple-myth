import Foundation
import Observation
import SwiftUI

enum ReadingLevel: String, CaseIterable, Identifiable {
    case easy
    case detailed

    var id: Self { self }
    var title: String { self == .easy ? "어린이용" : "자세히" }
    var symbol: String { self == .easy ? "figure.2.and.child.holdinghands" : "text.book.closed" }
}

enum FontScale: String, CaseIterable, Identifiable {
    case compact
    case standard
    case large

    var id: Self { self }
    var title: String {
        switch self {
        case .compact: "작게"
        case .standard: "기본"
        case .large: "크게"
        }
    }
    var multiplier: CGFloat {
        switch self {
        case .compact: 0.92
        case .standard: 1.0
        case .large: 1.18
        }
    }
}

enum AppTheme: String, CaseIterable, Identifiable {
    case system
    case light
    case dark

    var id: Self { self }
    var title: String {
        switch self {
        case .system: "시스템"
        case .light: "라이트"
        case .dark: "다크"
        }
    }
    var colorScheme: ColorScheme? {
        switch self {
        case .system: nil
        case .light: .light
        case .dark: .dark
        }
    }
}

@MainActor
@Observable
final class UserPreferences {
    private enum Key {
        static let readingLevel = "maplemyth.readingLevel"
        static let fontScale = "maplemyth.fontScale"
        static let theme = "maplemyth.theme"
        static let notifications = "maplemyth.notifications"
        static let favorites = "maplemyth.favorites"
    }

    private let defaults: UserDefaults

    var readingLevel: ReadingLevel {
        didSet { defaults.set(readingLevel.rawValue, forKey: Key.readingLevel) }
    }
    var fontScale: FontScale {
        didSet { defaults.set(fontScale.rawValue, forKey: Key.fontScale) }
    }
    var theme: AppTheme {
        didSet { defaults.set(theme.rawValue, forKey: Key.theme) }
    }
    var notificationsEnabled: Bool {
        didSet { defaults.set(notificationsEnabled, forKey: Key.notifications) }
    }
    private(set) var favoriteIDs: Set<String> {
        didSet { defaults.set(Array(favoriteIDs).sorted(), forKey: Key.favorites) }
    }

    init(
        defaults: UserDefaults = .standard,
        resetForUITesting: Bool = ProcessInfo.processInfo.arguments.contains("--reset-ui-test-state")
    ) {
        self.defaults = defaults
        if resetForUITesting {
            [
                Key.readingLevel,
                Key.fontScale,
                Key.theme,
                Key.notifications,
                Key.favorites,
            ].forEach(defaults.removeObject(forKey:))
        }
        readingLevel = ReadingLevel(rawValue: defaults.string(forKey: Key.readingLevel) ?? "") ?? .easy
        fontScale = FontScale(rawValue: defaults.string(forKey: Key.fontScale) ?? "") ?? .standard
        theme = AppTheme(rawValue: defaults.string(forKey: Key.theme) ?? "") ?? .system
        notificationsEnabled = defaults.bool(forKey: Key.notifications)
        favoriteIDs = Set(defaults.stringArray(forKey: Key.favorites) ?? [])
    }

    func isFavorite(_ figure: MythFigure) -> Bool {
        favoriteIDs.contains(figure.id)
    }

    func toggleFavorite(_ figure: MythFigure) {
        if favoriteIDs.contains(figure.id) {
            favoriteIDs.remove(figure.id)
        } else {
            favoriteIDs.insert(figure.id)
        }
    }
}
