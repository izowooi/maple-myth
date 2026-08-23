import Foundation

enum MythContentValidator {
    nonisolated static let expectedCount = 365

    nonisolated static func validate(
        _ figures: [MythFigure],
        assetExists: (String) -> Bool = { _ in true }
    ) -> [String] {
        var errors: [String] = []
        if figures.count != expectedCount {
            errors.append("인물은 정확히 365명이어야 합니다. 현재 \(figures.count)명입니다.")
        }

        appendDuplicates(figures.map(\.id), label: "id", to: &errors)
        appendDuplicates(figures.map(\.slug), label: "slug", to: &errors)
        appendDuplicates(figures.map(\.dayIndex), label: "dayIndex", to: &errors)

        let expectedDays = Set(1...expectedCount)
        let actualDays = Set(figures.map(\.dayIndex))
        let missingDays = expectedDays.subtracting(actualDays).sorted()
        if !missingDays.isEmpty {
            errors.append("누락 dayIndex: \(missingDays.prefix(12).map(String.init).joined(separator: ", "))")
        }

        for figure in figures {
            let prefix = "\(figure.id):"
            if figure.nameKo.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) nameKo가 비어 있습니다.")
            }
            if figure.nameEn.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) nameEn이 비어 있습니다.")
            }
            if figure.oneLine.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) oneLine이 비어 있습니다.")
            }
            if figure.simpleDescription.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) simpleDescription이 비어 있습니다.")
            }
            if figure.detailedDescription.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) detailedDescription이 비어 있습니다.")
            }
            if figure.imageAltKo.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) imageAltKo가 비어 있습니다.")
            }
            if !safeAssetName(figure.imageAsset) || !assetExists(figure.imageAsset) {
                errors.append("\(prefix) image \(figure.imageAsset)이 bundle에 없습니다.")
            }
            if figure.sourceUrl.isEmpty {
                errors.append("\(prefix) sourceUrl이 비어 있습니다.")
            }
            if figure.imageSourceUrl.isEmpty || figure.imageAttribution.isEmpty || figure.imageLicense.isEmpty {
                errors.append("\(prefix) image source/license/attribution이 불완전합니다.")
            }
            if figure.imageModification.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errors.append("\(prefix) imageModification이 비어 있습니다.")
            }
            if !validHTTPSURL(figure.sourceUrl) ||
                !validHTTPSURL(figure.imageSourceUrl) ||
                !validHTTPSURL(figure.imageLicenseUrl) {
                errors.append("\(prefix) source와 license URL은 HTTPS여야 합니다.")
            }
        }

        let required = ["Zeus", "Hera", "Hermes", "Achilles", "Odysseus"]
        let names = Set(figures.map { $0.nameEn.lowercased() } + figures.flatMap(\.aliases).map { $0.lowercased() })
        for name in required where !names.contains(name.lowercased()) {
            errors.append("필수 인물 \(name)이 없습니다.")
        }
        return errors
    }

    nonisolated private static func appendDuplicates<T: Hashable>(
        _ values: [T],
        label: String,
        to errors: inout [String]
    ) {
        let duplicateCount = Dictionary(grouping: values, by: { $0 })
            .filter { $0.value.count > 1 }
            .count
        if duplicateCount > 0 {
            errors.append("중복 \(label)이 \(duplicateCount)개 있습니다.")
        }
    }

    nonisolated private static func safeAssetName(_ name: String) -> Bool {
        !name.isEmpty &&
            !name.contains("/") &&
            !name.contains("\\") &&
            !name.contains("..") &&
            ["webp", "png", "jpg", "jpeg"].contains((name as NSString).pathExtension.lowercased())
    }

    nonisolated private static func validHTTPSURL(_ value: String) -> Bool {
        guard let components = URLComponents(string: value) else { return false }
        return components.scheme == "https" && components.host?.isEmpty == false
    }
}
