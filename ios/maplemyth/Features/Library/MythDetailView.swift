import SwiftUI

struct MythDetailView: View {
    @Environment(UserPreferences.self) private var preferences
    @ScaledMetric(relativeTo: .body) private var bodyFontSize = 17.0
    let figure: MythFigure

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                BundledMythImage(assetName: figure.imageAsset, altText: figure.imageAltKo)
                    .frame(height: 390)
                    .clipShape(RoundedRectangle(cornerRadius: 28, style: .continuous))
                    .overlay(alignment: .bottomTrailing) {
                        FavoriteButton(figure: figure)
                            .padding(16)
                    }

                VStack(alignment: .leading, spacing: 8) {
                    Text(figure.categoryLabel)
                        .font(.caption.bold())
                        .foregroundStyle(MaplePalette.gold)
                    Text(figure.nameKo)
                        .font(.system(.largeTitle, design: .serif, weight: .bold))
                    Text([figure.nameEn, figure.romanName].filter { !$0.isEmpty }.joined(separator: " · "))
                        .foregroundStyle(.secondary)
                    Text(figure.oneLine)
                        .font(.title3.bold())
                        .padding(.top, 4)
                }

                Picker(
                    "설명 수준",
                    selection: Binding(
                        get: { preferences.readingLevel },
                        set: { preferences.readingLevel = $0 }
                    )
                ) {
                    ForEach(ReadingLevel.allCases) { level in
                        Text(level.title).tag(level)
                    }
                }
                .pickerStyle(.segmented)

                Text(preferences.readingLevel == .easy ? figure.simpleDescription : figure.detailedDescription)
                    .font(.system(size: bodyFontSize * preferences.fontScale.multiplier, design: .rounded))
                    .lineSpacing(7)
                    .textSelection(.enabled)

                attribution
            }
            .padding(18)
        }
        .navigationTitle(figure.nameKo)
        .navigationBarTitleDisplayMode(.inline)
    }

    private var attribution: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("출처와 이미지")
                .font(.headline)
            Text("\(figure.imageAttribution) · \(figure.imageLicense)")
                .font(.caption)
                .foregroundStyle(.secondary)
            Text("변경 사항: \(figure.imageModification)")
                .font(.caption)
                .foregroundStyle(.secondary)
            HStack {
                if let source = URL(string: figure.sourceUrl) {
                    Link("인물 출처", destination: source)
                }
                if let imageSource = URL(string: figure.imageSourceUrl) {
                    Link("이미지 출처·생성 정보", destination: imageSource)
                }
                if let license = URL(string: figure.imageLicenseUrl) {
                    Link("라이선스·이용 조건", destination: license)
                }
            }
            .font(.subheadline.weight(.semibold))
        }
        .padding(18)
        .mapleCard()
    }
}
