import Foundation
import ImageIO
import SwiftUI
import UIKit

struct BundledMythImage: View {
    let assetName: String
    let altText: String
    @Environment(\.displayScale) private var displayScale
    @State private var image: UIImage?
    @State private var loadedAssetName: String?
    @State private var failedKey: String?

    var body: some View {
        GeometryReader { proxy in
            let pixelSize = decodePixelSize(for: proxy.size)
            let cacheKey = "\(assetName)@\(pixelSize)" as NSString

            Group {
                if let image, loadedAssetName == assetName {
                    Image(uiImage: image)
                        .resizable()
                        .scaledToFill()
                        .accessibilityLabel(altText)
                } else if failedKey == cacheKey as String {
                    ContentUnavailableView("이미지를 찾지 못했어요", systemImage: "photo")
                        .accessibilityLabel("\(altText), 이미지 누락")
                } else {
                    ProgressView()
                        .accessibilityLabel("\(altText), 이미지 여는 중")
                }
            }
            .task(id: cacheKey) {
                guard pixelSize > 0 else { return }
                if loadedAssetName != assetName {
                    image = nil
                    loadedAssetName = nil
                }
                failedKey = nil

                if let cached = BundledMythImageCache.images.object(forKey: cacheKey) {
                    image = cached
                    loadedAssetName = assetName
                    return
                }
                guard let url = BundledAssetLocator.imageURL(named: assetName) else {
                    failedKey = cacheKey as String
                    return
                }
                let thumbnail = await Task.detached(priority: .userInitiated) {
                    downsampledCGImage(at: url, maxPixelSize: pixelSize)
                }.value
                guard !Task.isCancelled, let thumbnail else {
                    if !Task.isCancelled { failedKey = cacheKey as String }
                    return
                }
                let decoded = UIImage(cgImage: thumbnail)
                let cost = thumbnail.bytesPerRow * thumbnail.height
                BundledMythImageCache.images.setObject(decoded, forKey: cacheKey, cost: cost)
                image = decoded
                loadedAssetName = assetName
            }
        }
    }

    private func decodePixelSize(for size: CGSize) -> Int {
        let requested = max(size.width, size.height) * displayScale * 1.35
        guard requested.isFinite, requested > 0 else { return 0 }
        let bucket = 160.0
        return Int(ceil(requested / bucket) * bucket)
    }
}

nonisolated private func downsampledCGImage(at url: URL, maxPixelSize: Int) -> CGImage? {
    let sourceOptions = [kCGImageSourceShouldCache: false] as CFDictionary
    guard let source = CGImageSourceCreateWithURL(url as CFURL, sourceOptions) else { return nil }
    let options = [
        kCGImageSourceCreateThumbnailFromImageAlways: true,
        kCGImageSourceCreateThumbnailWithTransform: true,
        kCGImageSourceShouldCacheImmediately: true,
        kCGImageSourceThumbnailMaxPixelSize: maxPixelSize,
    ] as CFDictionary
    return CGImageSourceCreateThumbnailAtIndex(source, 0, options)
}

@MainActor
private enum BundledMythImageCache {
    static let images: NSCache<NSString, UIImage> = {
        let cache = NSCache<NSString, UIImage>()
        cache.countLimit = 48
        cache.totalCostLimit = 32 * 1_024 * 1_024
        return cache
    }()
}
