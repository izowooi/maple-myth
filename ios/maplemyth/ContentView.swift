//
//  ContentView.swift
//  maplemyth
//
//  Created by izowooi on 8/23/26.
//

import SwiftUI

struct ContentView: View {
    @Environment(MythContentStore.self) private var contentStore
    @Environment(UserPreferences.self) private var preferences
    @State private var selectedTab: AppTab = .today

    var body: some View {
        Group {
            switch contentStore.state {
            case .loading:
                ProgressView("신들의 이야기를 펼치는 중…")
                    .controlSize(.large)
            case .failed(let failure):
                ContentUnavailableView {
                    Label(failure.title, systemImage: "exclamationmark.triangle")
                } description: {
                    Text(failure.detail)
                } actions: {
                    Button("다시 읽기") {
                        contentStore.load()
                    }
                    .buttonStyle(.borderedProminent)
                }
            case .ready:
                TabView(selection: $selectedTab) {
                    Tab("오늘", systemImage: "sparkles", value: .today) {
                        TodayMythView()
                    }
                    Tab("인물", systemImage: "books.vertical", value: .library) {
                        MythLibraryView()
                    }
                    Tab("즐겨찾기", systemImage: "heart", value: .favorites) {
                        FavoritesView()
                    }
                }
                .tint(MaplePalette.gold)
            }
        }
        .animation(.snappy, value: contentStore.state.phase)
        .task(id: preferences.notificationsEnabled) {
            guard preferences.notificationsEnabled else { return }
            let result = await NotificationCoordinator.shared.setEnabled(true)
            if let confirmedState = result.confirmedEnabledState {
                preferences.notificationsEnabled = confirmedState
            }
        }
    }
}

private enum AppTab: Hashable {
    case today
    case library
    case favorites
}

#Preview {
    ContentView()
        .environment(MythContentStore(loadOnInit: false))
        .environment(UserPreferences(defaults: .standard))
}
