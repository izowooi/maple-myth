import Foundation
import Testing
@testable import maplemyth

@Suite("Bundled mythology content validation")
struct MythContentValidatorTests {
    @Test("The shipping bundle contains the real catalog and all 365 images")
    @MainActor
    func validatesShippingBundle() throws {
        let catalog = try BundleContentLoader.load(bundle: .main)
        let errors = MythContentValidator.validate(catalog.figures) { asset in
            BundledAssetLocator.imageURL(named: asset, bundle: .main) != nil
        }

        #expect(catalog.figures.count == 365)
        #expect(Set(catalog.figures.map { $0.imageAsset }).count == 365)
        #expect(catalog.figures.allSatisfy { !$0.imageModification.isEmpty })
        #expect(errors.isEmpty)
    }

    @Test("A complete 365-day catalog is accepted")
    func acceptsCompleteCatalog() {
        let errors = MythContentValidator.validate(validCatalog()) { asset in
            asset.hasSuffix(".webp")
        }

        #expect(errors.isEmpty)
    }

    @Test("Duplicate identifiers and missing days are reported")
    func reportsDuplicateAndMissingValues() {
        var figures = validCatalog()
        figures[1] = figure(dayIndex: 1, id: "figure-1", nameEn: "Hera")

        let errors = MythContentValidator.validate(figures)

        #expect(errors.contains { $0.contains("중복 id") })
        #expect(errors.contains { $0.contains("중복 dayIndex") })
        #expect(errors.contains { $0.contains("누락 dayIndex: 2") })
    }

    @Test("Empty copy, unsafe image paths, and incomplete attribution are rejected")
    func reportsUnsafeOrIncompleteFigure() {
        var figures = validCatalog()
        figures[9] = figure(
            dayIndex: 10,
            id: "figure-10",
            oneLine: "   ",
            simpleDescription: "",
            imageAsset: "../secret.png",
            imageSourceUrl: "",
            imageAttribution: "",
            imageLicense: "",
            imageModification: ""
        )

        let errors = MythContentValidator.validate(figures)

        #expect(errors.contains { $0.contains("oneLine이 비어") })
        #expect(errors.contains { $0.contains("simpleDescription이 비어") })
        #expect(errors.contains { $0.contains("bundle에 없습니다") })
        #expect(errors.contains { $0.contains("source/license/attribution이 불완전") })
        #expect(errors.contains { $0.contains("imageModification이 비어") })
    }

    @Test("Story copy participates in library search")
    func searchableStoryCopy() {
        let item = figure(
            dayIndex: 1,
            detailedDescription: "이 인물은 황금 양털을 찾는 모험에서 길을 안내했습니다."
        )

        #expect(item.searchableText.localizedStandardContains("황금 양털"))
    }

    private func validCatalog() -> [MythFigure] {
        let requiredNames = ["Zeus", "Hera", "Hermes", "Achilles", "Odysseus"]
        return (1...365).map { day in
            figure(
                dayIndex: day,
                id: "figure-\(day)",
                nameEn: day <= requiredNames.count ? requiredNames[day - 1] : "Figure \(day)"
            )
        }
    }

    private func figure(
        dayIndex: Int,
        id: String? = nil,
        nameEn: String = "Figure",
        oneLine: String = "한 줄 소개",
        simpleDescription: String = "어린이도 이해하기 쉬운 설명입니다.",
        detailedDescription: String = "성인을 위한 자세한 설명입니다.",
        imageAsset: String? = nil,
        imageSourceUrl: String = "https://commons.wikimedia.org/example",
        imageAttribution: String = "Example artist",
        imageLicense: String = "CC BY-SA 4.0",
        imageLicenseUrl: String = "https://creativecommons.org/licenses/by-sa/4.0/",
        imageModification: String = "Commons 원본을 최대 960 px 폭으로 축소하고 WebP로 재인코딩했습니다."
    ) -> MythFigure {
        MythFigure(
            id: id ?? "figure-\(dayIndex)",
            slug: "figure-\(dayIndex)",
            dayIndex: dayIndex,
            nameKo: "인물 \(dayIndex)",
            nameEn: nameEn,
            romanName: "",
            category: "hero",
            oneLine: oneLine,
            simpleDescription: simpleDescription,
            detailedDescription: detailedDescription,
            imageAsset: imageAsset ?? "figure-\(dayIndex).webp",
            imageAltKo: "인물 \(dayIndex)을 그린 고전 미술 작품",
            aliases: [],
            tags: ["test"],
            sourceUrl: "https://en.wikipedia.org/wiki/Example",
            imageSourceUrl: imageSourceUrl,
            imageAttribution: imageAttribution,
            imageLicense: imageLicense,
            imageLicenseUrl: imageLicenseUrl,
            imageModification: imageModification
        )
    }
}
