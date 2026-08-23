import SwiftUI

struct FavoritesView: View {
    @Environment(MythContentStore.self) private var contentStore
    @Environment(UserPreferences.self) private var preferences
    @State private var showingSettings = false

    private var figures: [MythFigure] {
        contentStore.figures.filter(preferences.isFavorite)
    }

    var body: some View {
        NavigationStack {
            Group {
                if figures.isEmpty {
                    ContentUnavailableView {
                        Label("아직 즐겨찾기가 없어요", systemImage: "heart")
                    } description: {
                        Text("마음에 드는 인물의 하트를 눌러 모아 보세요.")
                    }
                } else {
                    List(figures) { figure in
                        NavigationLink(value: figure) {
                            MythRow(figure: figure)
                        }
                    }
                    .listStyle(.plain)
                }
            }
            .navigationTitle("즐겨찾기")
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("설정", systemImage: "line.3.horizontal") {
                        showingSettings = true
                    }
                    .labelStyle(.iconOnly)
                }
            }
            .sheet(isPresented: $showingSettings) {
                SettingsView()
                    .presentationDetents([.medium, .large])
            }
            .navigationDestination(for: MythFigure.self) { figure in
                MythDetailView(figure: figure)
            }
        }
    }
}
