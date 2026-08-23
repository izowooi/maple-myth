import FirebaseCore
import FirebaseMessaging
import UIKit
import UserNotifications

enum FirebaseBootstrap {
    private(set) static var isConfigured = false

    @discardableResult
    static func configureIfAvailable(bundle: Bundle = .main) -> Bool {
        guard !isConfigured else { return true }
        guard bundle.path(forResource: "GoogleService-Info", ofType: "plist") != nil else {
            return false
        }
        FirebaseApp.configure()
        isConfigured = FirebaseApp.app() != nil
        return isConfigured
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate, MessagingDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        if FirebaseBootstrap.configureIfAvailable() {
            Messaging.messaging().delegate = self
        }
        return true
    }

    func application(
        _ application: UIApplication,
        didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data
    ) {
        guard FirebaseBootstrap.isConfigured else { return }
        Messaging.messaging().apnsToken = deviceToken
    }

    func messaging(_ messaging: Messaging, didReceiveRegistrationToken fcmToken: String?) {
        // Token values are intentionally never logged.
    }

    func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification
    ) async -> UNNotificationPresentationOptions {
        [.banner, .list, .sound]
    }
}

enum NotificationUpdateResult: Equatable {
    case enabled
    case disabled
    case permissionDenied
    case configurationUnavailable
    case permissionRequestFailed
    case subscribeFailed
    case unsubscribeFailed

    var confirmedEnabledState: Bool? {
        switch self {
        case .enabled: true
        case .disabled, .permissionDenied: false
        case .configurationUnavailable, .permissionRequestFailed, .subscribeFailed, .unsubscribeFailed: nil
        }
    }
}

@MainActor
final class NotificationCoordinator {
    static let shared = NotificationCoordinator()
    static let topic = "myth_daily_ko"

    private init() {}

    func setEnabled(_ enabled: Bool) async -> NotificationUpdateResult {
        guard FirebaseBootstrap.isConfigured else { return .configurationUnavailable }

        if enabled {
            let granted: Bool
            do {
                granted = try await UNUserNotificationCenter.current()
                    .requestAuthorization(options: [.alert, .badge, .sound])
            } catch {
                return .permissionRequestFailed
            }
            guard granted else {
                return await updateTopic(subscribe: false) ? .permissionDenied : .unsubscribeFailed
            }
            UIApplication.shared.registerForRemoteNotifications()
            return await updateTopic(subscribe: true) ? .enabled : .subscribeFailed
        }

        return await updateTopic(subscribe: false) ? .disabled : .unsubscribeFailed
    }

    private func updateTopic(subscribe: Bool) async -> Bool {
        await withCheckedContinuation { continuation in
            let completion: @Sendable (Error?) -> Void = { error in
                continuation.resume(returning: error == nil)
            }
            if subscribe {
                Messaging.messaging().subscribe(toTopic: Self.topic, completion: completion)
            } else {
                Messaging.messaging().unsubscribe(fromTopic: Self.topic, completion: completion)
            }
        }
    }
}
