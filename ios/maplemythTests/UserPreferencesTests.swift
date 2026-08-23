import Foundation
import Testing
@testable import maplemyth

@MainActor
@Suite("Local user preferences", .serialized)
struct UserPreferencesTests {
    @Test("Defaults favor the approachable reading experience")
    func initialValues() throws {
        try withPreferences { preferences, _ in
            #expect(preferences.readingLevel == .easy)
            #expect(preferences.fontScale == .standard)
            #expect(preferences.theme == .system)
            #expect(preferences.notificationsEnabled == false)
            #expect(preferences.favoriteIDs.isEmpty)
        }
    }

    @Test("Reading, display, and notification choices persist")
    func settingsPersist() throws {
        try withPreferences { preferences, defaults in
            preferences.readingLevel = .detailed
            preferences.fontScale = .large
            preferences.theme = .dark
            preferences.notificationsEnabled = true

            let reloaded = UserPreferences(defaults: defaults)
            #expect(reloaded.readingLevel == .detailed)
            #expect(reloaded.fontScale == .large)
            #expect(reloaded.theme == .dark)
            #expect(reloaded.notificationsEnabled)
        }
    }

    @Test("A favorite can be added, restored, and removed")
    func favoritesPersist() throws {
        try withPreferences { preferences, defaults in
            let figure = sampleFigure()

            preferences.toggleFavorite(figure)
            #expect(preferences.isFavorite(figure))
            #expect(UserPreferences(defaults: defaults).isFavorite(figure))

            preferences.toggleFavorite(figure)
            #expect(!preferences.isFavorite(figure))
            #expect(!UserPreferences(defaults: defaults).isFavorite(figure))
        }
    }

    @Test("Only confirmed notification results change the saved preference")
    func notificationResultState() {
        #expect(NotificationUpdateResult.enabled.confirmedEnabledState == true)
        #expect(NotificationUpdateResult.disabled.confirmedEnabledState == false)
        #expect(NotificationUpdateResult.permissionDenied.confirmedEnabledState == false)
        #expect(NotificationUpdateResult.subscribeFailed.confirmedEnabledState == nil)
        #expect(NotificationUpdateResult.unsubscribeFailed.confirmedEnabledState == nil)
        #expect(NotificationUpdateResult.configurationUnavailable.confirmedEnabledState == nil)
    }

    private func withPreferences(
        _ body: (UserPreferences, UserDefaults) throws -> Void
    ) throws {
        let suiteName = "maplemyth.tests.\(UUID().uuidString)"
        let defaults = try #require(UserDefaults(suiteName: suiteName))
        defaults.removePersistentDomain(forName: suiteName)
        defer { defaults.removePersistentDomain(forName: suiteName) }
        try body(UserPreferences(defaults: defaults), defaults)
    }

    private func sampleFigure() -> MythFigure {
        MythFigure(
            id: "athena",
            slug: "athena",
            dayIndex: 1,
            nameKo: "아테나",
            nameEn: "Athena",
            romanName: "Minerva",
            category: "goddess",
            oneLine: "지혜의 여신",
            simpleDescription: "생각하고 용기 있게 행동하도록 돕는 여신이에요.",
            detailedDescription: "아테나는 지혜와 전략을 상징하는 올림포스의 여신입니다.",
            imageAsset: "athena.webp",
            imageAltKo: "방패와 투구를 든 아테나를 그린 고전 미술 작품",
            aliases: ["Minerva"],
            tags: ["Olympian"],
            sourceUrl: "https://en.wikipedia.org/wiki/Athena",
            imageSourceUrl: "https://commons.wikimedia.org/wiki/Athena",
            imageAttribution: "Example artist",
            imageLicense: "Public domain",
            imageLicenseUrl: "https://creativecommons.org/publicdomain/mark/1.0/",
            imageModification: "Commons 원본을 최대 960 px 폭으로 축소하고 WebP로 재인코딩했습니다."
        )
    }
}
