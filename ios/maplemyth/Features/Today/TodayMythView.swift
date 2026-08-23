import SwiftUI
import UIKit

struct TodayMythView: View {
    @Environment(MythContentStore.self) private var contentStore
    @Environment(UserPreferences.self) private var preferences
    @Environment(\.calendar) private var calendar
    @Environment(\.scenePhase) private var scenePhase
    @ScaledMetric(relativeTo: .body) private var bodyFontSize = 17.0
    @State private var selectedDate = Date()
    @State private var followsToday = true
    @State private var showingDatePicker = false
    @State private var showingSettings = false

    private var figure: MythFigure? {
        contentStore.figure(for: selectedDate, calendar: calendar)
    }

    var body: some View {
        NavigationStack {
            ZStack {
                LinearGradient(
                    colors: [MaplePalette.ivory.opacity(0.55), MaplePalette.gold.opacity(0.08), .clear],
                    startPoint: .topLeading,
                    endPoint: .bottomTrailing
                )
                .ignoresSafeArea()

                if let figure {
                    ScrollView {
                        VStack(spacing: 20) {
                            dateHeader
                            hero(for: figure)
                            story(for: figure)
                        }
                        .padding(.horizontal, 18)
                        .padding(.bottom, 36)
                    }
                    .scrollIndicators(.hidden)
                    .contentMargins(.top, 12, for: .scrollContent)
                } else {
                    ContentUnavailableView("오늘의 인물을 찾지 못했어요", systemImage: "calendar.badge.exclamationmark")
                }
            }
            .navigationTitle("오늘의 신화")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("설정", systemImage: "line.3.horizontal") {
                        showingSettings = true
                    }
                    .labelStyle(.iconOnly)
                    .accessibilityIdentifier("today.settings")
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button("날짜 선택", systemImage: "calendar") {
                        showingDatePicker = true
                    }
                    .labelStyle(.iconOnly)
                    .accessibilityIdentifier("today.datePicker")
                }
            }
            .sheet(isPresented: $showingSettings) {
                SettingsView()
                    .presentationDetents([.medium, .large])
            }
            .sheet(isPresented: $showingDatePicker) {
                NavigationStack {
                    DatePicker(
                        "날짜",
                        selection: Binding(
                            get: { selectedDate },
                            set: { date in
                                selectedDate = date
                                followsToday = isToday(date)
                            }
                        ),
                        displayedComponents: .date
                    )
                        .datePickerStyle(.graphical)
                        .padding()
                        .navigationTitle("신화 날짜")
                        .toolbar {
                            ToolbarItem(placement: .confirmationAction) {
                                Button("완료") { showingDatePicker = false }
                            }
                        }
                }
                .presentationDetents([.medium])
            }
            .onChange(of: scenePhase) { _, phase in
                if phase == .active { refreshTodayIfNeeded() }
            }
            .onReceive(NotificationCenter.default.publisher(for: UIApplication.significantTimeChangeNotification)) { _ in
                refreshTodayIfNeeded()
            }
        }
    }

    private var dateHeader: some View {
        VStack(spacing: 7) {
            HStack {
                Button("이전 날", systemImage: "chevron.left") { moveDay(-1) }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.bordered)
                Spacer()
                VStack(spacing: 3) {
                    Text(koreanMonthDay)
                        .font(.headline)
                    Text(koreanWeekday)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                .accessibilityElement(children: .combine)
                Spacer()
                Button("다음 날", systemImage: "chevron.right") { moveDay(1) }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.bordered)
            }
            if isSelectedLeapDay {
                Text("윤년의 오늘은 2월 28일 인물을 다시 만나요.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
            }
        }
    }

    private var isSelectedLeapDay: Bool {
        var gregorian = Calendar(identifier: .gregorian)
        gregorian.timeZone = calendar.timeZone
        let components = gregorian.dateComponents([.month, .day], from: selectedDate)
        return components.month == 2 && components.day == 29
    }

    private var koreanMonthDay: String {
        selectedDate.formatted(
            .dateTime.locale(Locale(identifier: "ko_KR")).month(.wide).day()
        )
    }

    private var koreanWeekday: String {
        selectedDate.formatted(
            .dateTime.locale(Locale(identifier: "ko_KR")).weekday(.wide)
        )
    }

    private func hero(for figure: MythFigure) -> some View {
        ZStack(alignment: .bottom) {
            BundledMythImage(assetName: figure.imageAsset, altText: figure.imageAltKo)
                .frame(height: 380)
                .clipped()
                .accessibilityIdentifier("today.hero")
            LinearGradient(colors: [.clear, MaplePalette.navy.opacity(0.92)], startPoint: .center, endPoint: .bottom)
            HStack(alignment: .bottom, spacing: 12) {
                VStack(alignment: .leading, spacing: 6) {
                    Text(figure.categoryLabel)
                        .font(.caption.bold())
                        .foregroundStyle(MaplePalette.goldOnDark)
                    Text(figure.nameKo)
                        .font(.system(.largeTitle, design: .serif, weight: .bold))
                        .foregroundStyle(.white)
                    Text([figure.nameEn, figure.romanName].filter { !$0.isEmpty }.joined(separator: " · "))
                        .font(.subheadline)
                        .foregroundStyle(.white.opacity(0.72))
                }
                Spacer()
                VStack(alignment: .trailing, spacing: 10) {
                    FavoriteButton(figure: figure)
                    NavigationLink {
                        MythDetailView(figure: figure)
                    } label: {
                        Label("상세", systemImage: "arrow.up.right")
                            .font(.caption.bold())
                            .foregroundStyle(MaplePalette.navy)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 9)
                            .background(MaplePalette.goldOnDark, in: Capsule())
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("\(figure.nameKo) 상세 보기")
                    .accessibilityIdentifier("today.detail")
                }
            }
            .padding(20)
        }
        .clipShape(RoundedRectangle(cornerRadius: 30, style: .continuous))
        .shadow(color: MaplePalette.navy.opacity(0.24), radius: 30, y: 16)
        .simultaneousGesture(daySwipeGesture)
    }

    private func story(for figure: MythFigure) -> some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack(alignment: .firstTextBaseline) {
                Text(figure.oneLine)
                    .font(.title3.bold())
                Spacer()
                Menu {
                    Picker(
                        "설명 수준",
                        selection: Binding(
                            get: { preferences.readingLevel },
                            set: { preferences.readingLevel = $0 }
                        )
                    ) {
                        ForEach(ReadingLevel.allCases) { level in
                            Label(level.title, systemImage: level.symbol).tag(level)
                        }
                    }
                } label: {
                    Label(preferences.readingLevel.title, systemImage: preferences.readingLevel.symbol)
                        .font(.caption.bold())
                }
                .buttonStyle(.bordered)
            }
            Text(preferences.readingLevel == .easy ? figure.simpleDescription : figure.detailedDescription)
                .font(.system(size: bodyFontSize * preferences.fontScale.multiplier, weight: .regular, design: .rounded))
                .lineSpacing(7)
                .textSelection(.enabled)
                .accessibilityIdentifier("today.description")
            if !figure.tags.isEmpty {
                StoryTags(tags: figure.tags)
            }
        }
        .padding(22)
        .mapleCard()
    }

    private var daySwipeGesture: some Gesture {
        DragGesture(minimumDistance: 36)
            .onEnded { value in
                guard abs(value.translation.width) > abs(value.translation.height) else { return }
                moveDay(value.translation.width < 0 ? 1 : -1)
            }
    }

    private func moveDay(_ amount: Int) {
        withAnimation(.snappy) {
            selectedDate = DailyMythResolver.moving(selectedDate, by: amount, calendar: calendar)
            followsToday = isToday(selectedDate)
        }
    }

    private func isToday(_ date: Date) -> Bool {
        var gregorian = Calendar(identifier: .gregorian)
        gregorian.timeZone = calendar.timeZone
        return gregorian.isDateInToday(date)
    }

    private func refreshTodayIfNeeded() {
        guard followsToday else { return }
        selectedDate = Date()
    }
}

private struct StoryTags: View {
    let tags: [String]

    var body: some View {
        ScrollView(.horizontal) {
            HStack(spacing: 8) {
                ForEach(tags, id: \.self) { tag in
                    Text(tag.mythTagLabel)
                        .font(.caption.weight(.semibold))
                        .padding(.horizontal, 11)
                        .padding(.vertical, 7)
                        .background(MaplePalette.gold.opacity(0.13), in: Capsule())
                }
            }
        }
        .scrollIndicators(.hidden)
    }
}
