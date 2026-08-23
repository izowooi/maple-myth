import SwiftUI

struct MythLibraryView: View {
    @Environment(MythContentStore.self) private var contentStore
    @State private var query = ""
    @State private var selectedCategory = "전체"
    @State private var selectedTag = "전체"
    @State private var showingSettings = false

    private var categories: [String] {
        ["전체"] + Array(Set(contentStore.figures.map(\.categoryLabel))).sorted()
    }

    private var tags: [String] {
        ["전체"] + Array(Set(contentStore.figures.flatMap(\.tags))).sorted()
    }

    private var filtered: [MythFigure] {
        let normalized = query.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: .current)
        return contentStore.figures.filter { figure in
            (normalized.isEmpty || figure.searchableText.localizedStandardContains(normalized)) &&
                (selectedCategory == "전체" || figure.categoryLabel == selectedCategory) &&
                (selectedTag == "전체" || figure.tags.contains(selectedTag))
        }
    }

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                filterBar
                if filtered.isEmpty {
                    ContentUnavailableView.search(text: query)
                } else {
                    List(filtered) { figure in
                        NavigationLink(value: figure) {
                            MythRow(figure: figure)
                        }
                    }
                    .listStyle(.plain)
                }
            }
            .navigationTitle("신화 인물")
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
            .searchable(text: $query, prompt: "이름·별칭·이야기 검색")
            .accessibilityIdentifier("library.list")
        }
    }

    private var filterBar: some View {
        ScrollView(.horizontal) {
            HStack(spacing: 8) {
                Menu {
                    Picker("종류", selection: $selectedCategory) {
                        ForEach(categories, id: \.self) { Text($0).tag($0) }
                    }
                } label: {
                    Label(selectedCategory, systemImage: "person.3")
                }
                .buttonStyle(.bordered)
                Menu {
                    Picker("이야기", selection: $selectedTag) {
                        ForEach(tags, id: \.self) { tag in
                            Text(tag.mythTagLabel).tag(tag)
                        }
                    }
                } label: {
                    Label(selectedTag == "전체" ? selectedTag : selectedTag.mythTagLabel, systemImage: "sparkles.rectangle.stack")
                }
                .buttonStyle(.bordered)
                Text("\(filtered.count)명")
                    .font(.caption.bold())
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal)
            .padding(.vertical, 10)
        }
        .scrollIndicators(.hidden)
    }
}
