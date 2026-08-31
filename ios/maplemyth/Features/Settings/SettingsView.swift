import SwiftUI

struct SettingsView: View {
    @Environment(UserPreferences.self) private var preferences
    @Environment(\.dismiss) private var dismiss
    @State private var updatingNotification = false
    @State private var notificationError: String?

    var body: some View {
        @Bindable var preferences = preferences
        NavigationStack {
            Form {
                Section("읽기") {
                    Picker("설명", selection: $preferences.readingLevel) {
                        ForEach(ReadingLevel.allCases) { level in
                            Label(level.title, systemImage: level.symbol).tag(level)
                        }
                    }
                    Picker("글자 크기", selection: $preferences.fontScale) {
                        ForEach(FontScale.allCases) { scale in
                            Text(scale.title).tag(scale)
                        }
                    }
                    .pickerStyle(.segmented)
                }

                Section("화면") {
                    Picker("테마", selection: $preferences.theme) {
                        ForEach(AppTheme.allCases) { theme in
                            Text(theme.title).tag(theme)
                        }
                    }
                }

                Section("알림") {
                    Toggle(
                        "매일 신화 알림",
                        isOn: Binding(
                            get: { preferences.notificationsEnabled },
                            // Passing the isolated method as a function value triggers an
                            // Xcode 26.6 Swift 6 IRGen crash. Keep the actor hop explicit.
                            set: { enabled in
                                updateNotification(enabled)
                            }
                        )
                    )
                    .disabled(updatingNotification || !FirebaseBootstrap.isConfigured)
                    Text(
                        FirebaseBootstrap.isConfigured
                            ? "알림을 켜도 본문과 이미지는 항상 offline bundle에서 읽습니다."
                            : "Firebase 설정 파일이 있는 빌드에서 사용할 수 있어요."
                    )
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    if let notificationError {
                        Label(notificationError, systemImage: "exclamationmark.triangle.fill")
                            .font(.caption)
                            .foregroundStyle(.red)
                            .accessibilityIdentifier("settings.notificationError")
                    }
                }

                Section("이번 버전") {
                    Label("365명의 인물 · 하루 한 명", systemImage: "calendar")
                    Label("오디오와 팟캐스트 제외", systemImage: "speaker.slash")
                    Label("이미지 provenance와 이용 조건 표시", systemImage: "checkmark.seal")
                }
            }
            .navigationTitle("설정")
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("완료") { dismiss() }
                }
            }
        }
    }

    private func updateNotification(_ enabled: Bool) {
        guard FirebaseBootstrap.isConfigured || !enabled else { return }
        notificationError = nil
        updatingNotification = true
        Task { @MainActor in
            let result = await NotificationCoordinator.shared.setEnabled(enabled)
            if let confirmedState = result.confirmedEnabledState {
                preferences.notificationsEnabled = confirmedState
            }
            switch result {
            case .enabled, .disabled:
                break
            case .permissionDenied:
                notificationError = "알림 권한이 없어 구독을 해제했어요. 설정 앱에서 권한을 바꿀 수 있습니다."
            case .configurationUnavailable:
                notificationError = "이 빌드에는 Firebase 설정이 없어 기존 알림 선택을 유지합니다."
            case .permissionRequestFailed:
                notificationError = "알림 권한을 확인하지 못했어요. 기존 알림 선택을 유지합니다."
            case .subscribeFailed:
                notificationError = "알림을 연결하지 못했어요. 기존 알림 선택을 유지합니다."
            case .unsubscribeFailed:
                notificationError = "알림 구독을 해제하지 못했어요. 기존 알림 선택을 유지합니다."
            }
            updatingNotification = false
        }
    }
}
