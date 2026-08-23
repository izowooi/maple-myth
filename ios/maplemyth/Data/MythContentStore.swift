import Foundation
import Observation

enum MythLoadState: Equatable {
    case loading
    case ready
    case failed(MythContentFailure)

    var phase: Int {
        switch self {
        case .loading: 0
        case .ready: 1
        case .failed: 2
        }
    }
}

struct MythContentFailure: Error, Equatable {
    let title: String
    let detail: String
}

@MainActor
@Observable
final class MythContentStore {
    private(set) var state: MythLoadState = .loading
    private(set) var figures: [MythFigure] = []

    init(loadOnInit: Bool = true) {
        if loadOnInit {
            load()
        }
    }

    func load(bundle: Bundle = .main) {
        state = .loading
        do {
            let catalog = try BundleContentLoader.load(bundle: bundle)
            let errors = MythContentValidator.validate(catalog.figures) { asset in
                BundledAssetLocator.imageURL(named: asset, bundle: bundle) != nil
            }
            guard errors.isEmpty else {
                throw MythContentFailure(
                    title: "콘텐츠를 확인할 수 없어요",
                    detail: errors.prefix(10).map { "• \($0)" }.joined(separator: "\n")
                )
            }
            figures = catalog.figures.sorted { $0.dayIndex < $1.dayIndex }
            state = .ready
        } catch let failure as MythContentFailure {
            figures = []
            state = .failed(failure)
        } catch {
            figures = []
            state = .failed(
                MythContentFailure(
                    title: "신화 콘텐츠를 읽지 못했어요",
                    detail: error.localizedDescription
                )
            )
        }
    }

    func figure(for date: Date, calendar: Calendar = .autoupdatingCurrent) -> MythFigure? {
        let dayIndex = DailyMythResolver.dayIndex(for: date, calendar: calendar)
        return figures.first { $0.dayIndex == dayIndex }
    }
}

enum BundleContentLoader {
    static func load(bundle: Bundle = .main) throws -> MythCatalog {
        let url = bundle.url(
            forResource: "myth_figures",
            withExtension: "json",
            subdirectory: "content"
        ) ?? bundle.url(
            forResource: "myth_figures",
            withExtension: "json",
            subdirectory: "Content"
        ) ?? bundle.url(forResource: "myth_figures", withExtension: "json")

        guard let url else {
            throw MythContentFailure(
                title: "신화 콘텐츠가 아직 준비되지 않았어요",
                detail: "앱 bundle에 content/myth_figures.json을 추가해 주세요. 가짜 콘텐츠는 표시하지 않습니다."
            )
        }

        do {
            let data = try Data(contentsOf: url)
            let catalog = try JSONDecoder().decode(MythCatalog.self, from: data)
            guard catalog.version == 1 else {
                throw MythContentFailure(
                    title: "지원하지 않는 콘텐츠예요",
                    detail: "콘텐츠 version \(catalog.version)은 이 앱에서 읽을 수 없습니다."
                )
            }
            return catalog
        } catch let failure as MythContentFailure {
            throw failure
        } catch {
            throw MythContentFailure(
                title: "콘텐츠 형식이 올바르지 않아요",
                detail: error.localizedDescription
            )
        }
    }
}

enum BundledAssetLocator {
    static func imageURL(named name: String, bundle: Bundle = .main) -> URL? {
        let file = name as NSString
        let resource = file.deletingPathExtension
        let extensionName = file.pathExtension
        return bundle.url(
            forResource: resource,
            withExtension: extensionName,
            subdirectory: "images"
        ) ?? bundle.url(
            forResource: resource,
            withExtension: extensionName,
            subdirectory: "Images"
        ) ?? bundle.url(forResource: resource, withExtension: extensionName)
    }
}
