import Foundation

struct MythCatalog: Decodable, Sendable {
    let version: Int
    let figures: [MythFigure]
}

extension String {
    nonisolated var mythTagLabel: String {
        switch self {
        case "aeneid": "아이네이스"
        case "amazons": "아마존"
        case "argonautica": "아르고호 원정"
        case "calydonian-hunt": "칼리돈 멧돼지 사냥"
        case "crete": "크레타"
        case "danaiids": "다나오스의 딸들"
        case "familiar-media": "대중 매체"
        case "famous-myths-and-aeneid": "유명 신화·아이네이스"
        case "fates": "운명의 여신들"
        case "flood-myth": "대홍수"
        case "founding-of-rome": "로마 건국"
        case "heracles-cycle": "헤라클레스 이야기"
        case "house-of-atreus": "아트레우스 가문"
        case "major-deities": "주요 신들"
        case "muses": "무사이"
        case "oceanids": "오케아니스"
        case "odyssey": "오디세이아"
        case "olympians": "올림포스 신들"
        case "origins-and-titans": "창세와 티탄"
        case "orpheus-cycle": "오르페우스 이야기"
        case "perseus-cycle": "페르세우스 이야기"
        case "pleiades": "플레이아데스"
        case "primordial": "태초의 신들"
        case "roman-deities": "로마의 신들"
        case "roman-equivalents": "로마식 이름"
        case "roman-myth": "로마 신화"
        case "sirens": "세이렌"
        case "theban-cycle": "테바이 이야기"
        case "theseus-cycle": "테세우스 이야기"
        case "titans": "티탄"
        case "trojan-war": "트로이 전쟁"
        case "underworld": "저승"
        default: replacingOccurrences(of: "-", with: " ")
        }
    }
}

struct MythFigure: Decodable, Identifiable, Hashable, Sendable {
    let id: String
    let slug: String
    let dayIndex: Int
    let nameKo: String
    let nameEn: String
    let romanName: String
    let category: String
    let oneLine: String
    let simpleDescription: String
    let detailedDescription: String
    let imageAsset: String
    let imageAltKo: String
    let aliases: [String]
    let tags: [String]
    let sourceUrl: String
    let imageSourceUrl: String
    let imageAttribution: String
    let imageLicense: String
    let imageLicenseUrl: String
    let imageModification: String

    nonisolated var searchableText: String {
        ([
            nameKo,
            nameEn,
            romanName,
            category,
            oneLine,
            simpleDescription,
            detailedDescription,
        ] + aliases + tags)
            .joined(separator: " ")
            .folding(options: [.caseInsensitive, .diacriticInsensitive], locale: .current)
    }

    nonisolated var categoryLabel: String {
        switch category.lowercased() {
        case "deity", "god", "goddess": "신"
        case "hero": "영웅"
        case "monster", "creature": "괴물"
        case "spirit", "nymph": "정령"
        case "animal": "동물"
        case "mortal", "human", "king", "queen": "인물"
        default: category
        }
    }
}
