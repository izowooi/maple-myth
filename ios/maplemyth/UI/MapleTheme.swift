import SwiftUI
import UIKit

enum MaplePalette {
    static let navy = Color(red: 0.025, green: 0.075, blue: 0.145)
    static let gold = Color(uiColor: UIColor { traits in
        traits.userInterfaceStyle == .dark
            ? UIColor(red: 0.82, green: 0.64, blue: 0.29, alpha: 1)
            : UIColor(red: 0.47, green: 0.31, blue: 0.05, alpha: 1)
    })
    static let goldOnDark = Color(red: 0.87, green: 0.70, blue: 0.36)
    static let ivory = Color(red: 0.96, green: 0.94, blue: 0.88)
}

struct MapleCardModifier: ViewModifier {
    func body(content: Content) -> some View {
        content
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 28, style: .continuous))
            .overlay {
                RoundedRectangle(cornerRadius: 28, style: .continuous)
                    .stroke(.white.opacity(0.13), lineWidth: 1)
            }
            .shadow(color: MaplePalette.navy.opacity(0.12), radius: 24, y: 12)
    }
}

extension View {
    func mapleCard() -> some View {
        modifier(MapleCardModifier())
    }
}
