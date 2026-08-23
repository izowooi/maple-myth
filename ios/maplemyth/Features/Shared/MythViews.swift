import SwiftUI

struct FavoriteButton: View {
    @Environment(UserPreferences.self) private var preferences
    let figure: MythFigure

    var body: some View {
        let isFavorite = preferences.isFavorite(figure)
        Button {
            withAnimation(.bouncy) {
                preferences.toggleFavorite(figure)
            }
        } label: {
            Image(systemName: isFavorite ? "heart.fill" : "heart")
                .font(.title3)
                .foregroundStyle(isFavorite ? .pink : .primary)
                .frame(width: 44, height: 44)
                .background(.ultraThinMaterial, in: Circle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(isFavorite ? "즐겨찾기 해제" : "즐겨찾기")
        .accessibilityIdentifier("favorite.\(figure.id)")
    }
}

struct MythRow: View {
    let figure: MythFigure

    var body: some View {
        HStack(spacing: 14) {
            BundledMythImage(assetName: figure.imageAsset, altText: figure.imageAltKo)
                .frame(width: 72, height: 82)
                .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
            VStack(alignment: .leading, spacing: 5) {
                Text(figure.nameKo)
                    .font(.headline)
                Text(figure.nameEn)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Text(figure.oneLine)
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
            }
            Spacer(minLength: 4)
            FavoriteButton(figure: figure)
        }
        .padding(.vertical, 5)
        .contentShape(Rectangle())
    }
}
