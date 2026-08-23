# iOS

## Stack과 제약

- Swift, SwiftUI, Codable bundled content
- bundle ID `com.izowooi.maplemyth`
- deployment target iOS 26.4, Xcode가 선택한 generic iOS SDK
- Firebase Swift Package는 local config가 있을 때만 bootstrap

## 목표 경로

```text
ios/
├── maplemyth.xcodeproj/
├── maplemyth/
├── maplemythTests/
└── maplemythUITests/
```

기존 중간 container를 안전하게 평탄화한 뒤 `ios/maplemyth.xcodeproj`를 바로 연다.

## 기준 명령

```bash
xcodebuild -list -project ios/maplemyth.xcodeproj
xcodebuild -project ios/maplemyth.xcodeproj -scheme maplemyth -showdestinations
xcodebuild build \
  -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -configuration Debug \
  -destination 'generic/platform=iOS Simulator' \
  CODE_SIGNING_ALLOWED=NO
```

`shared/app-assets/`는 Xcode file-system synchronized resource group으로 app target에 연결된다. `GoogleService-Info.plist`이 bundle에 있을 때만 Firebase를 초기화하고, 없으면 offline content는 그대로 실행한다.

Bundled image loader는 view 크기와 display scale을 기준으로 ImageIO thumbnail을 생성하고 32MiB 이내 memory cache를 사용한다. Unit test target은 synthetic fixture뿐 아니라 shipping bundle의 JSON과 365개 image를 직접 검증한다.

Project와 shared scheme 및 일반 build는 특정 SDK 또는 Simulator runtime version을 pin하지 않는다. 최소 지원 호환성 test에서만 `-showdestinations`로 확인한 iOS 26.4.x destination을 명시하고, 최신 available Simulator 또는 physical device 검증은 별도로 실행한다. 현재 Xcode 26.6의 iOS 26.5 platform component를 복구한 뒤 iOS 26.6.1 iPhone 15 Plus에서 Debug build·sign·install·launch가 성공했고, 생성된 app의 `MinimumOSVersion`은 26.4다.
