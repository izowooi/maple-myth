# iOS

## Stack과 제약

- Swift, SwiftUI, Codable bundled content
- bundle ID `com.izowooi.maplemyth`
- deployment target iOS 26.4, iOS 26.5 SDK compile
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
mkdir -p /tmp/maplemyth-xcode/Build /tmp/maplemyth-xcode/Intermediates /tmp/maplemyth-xcode/Precompiled
xcodebuild -project ios/maplemyth.xcodeproj -target maplemyth \
  -configuration Debug -sdk iphonesimulator26.5 -arch arm64 \
  CODE_SIGNING_ALLOWED=NO \
  SYMROOT=/tmp/maplemyth-xcode/Build \
  OBJROOT=/tmp/maplemyth-xcode/Intermediates \
  SHARED_PRECOMPS_DIR=/tmp/maplemyth-xcode/Precompiled \
  EXCLUDED_SOURCE_FILE_NAMES='*.xcassets' build
```

`shared/app-assets/`는 Xcode file-system synchronized resource group으로 app target에 연결된다. `GoogleService-Info.plist`이 bundle에 있을 때만 Firebase를 초기화하고, 없으면 offline content는 그대로 실행한다.

Bundled image loader는 view 크기와 display scale을 기준으로 ImageIO thumbnail을 생성하고 32MiB 이내 memory cache를 사용한다. Unit test target은 synthetic fixture뿐 아니라 shipping bundle의 JSON과 365개 image를 직접 검증한다.

현재 Xcode 26.6의 Simulator SDK는 26.5인데 설치 runtime은 최대 26.4이므로 scheme runtime test와 `actool`은 runtime 판정 단계에서 막힌다. 위 명령은 이 환경에서 asset catalog만 제외하고 Swift source·Firebase package·JSON·365개 WebP resource packaging을 검증한다. 26.5 runtime을 설치한 후 `EXCLUDED_SOURCE_FILE_NAMES`를 제거해 icon을 포함한 full build와 unit/UI scheme test를 실행한다.
