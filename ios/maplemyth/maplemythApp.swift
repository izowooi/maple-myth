//
//  maplemythApp.swift
//  maplemyth
//
//  Created by izowooi on 8/23/26.
//

import SwiftUI

@main
struct maplemythApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @State private var contentStore = MythContentStore()
    @State private var preferences = UserPreferences()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environment(contentStore)
                .environment(preferences)
                .preferredColorScheme(preferences.theme.colorScheme)
        }
    }
}
