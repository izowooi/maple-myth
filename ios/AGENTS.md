# Project AGENTS.md

이 문서는 `ios/` 하위의 native iOS client에 적용한다.
저장소 공통 content·license·Git·보안 규칙은 상위 `AGENTS.md`를 따른다.

## 프로젝트 목적

공통 로컬 콘텐츠를 SwiftUI로 제공하는 iOS native client다.
오늘·라이브러리·즐겨찾기·상세·설정 화면, 접근성 표시와 선택형 Firebase Messaging을 지원한다.

## 기술 스택

- Swift 6.0, SwiftUI, Observation, Codable, ImageIO
- iOS 26.4 deployment target, Xcode 26.6, iOS 26.5 SDK
- Swift Testing unit test, XCTest UI test
- FirebaseCore·FirebaseMessaging Swift Package 12.18.0 이상

## 주요 파일

- `maplemyth.xcodeproj/project.pbxproj`: app·unit-test·UI-test target과 Swift Package 설정
- `maplemyth.xcodeproj/xcshareddata/xcschemes/maplemyth.xcscheme`: shared build/test scheme
- `maplemyth/maplemythApp.swift`: app entrypoint와 environment 구성
- `maplemyth/Data/MythContentStore.swift`: bundled JSON load와 content 상태 관리
- `maplemyth/Data/DailyMythResolver.swift`: 날짜를 `dayIndex` 1...365로 변환
- `maplemyth/Firebase/FirebaseBootstrap.swift`: 선택형 Firebase bootstrap과 알림 상태 전이
- `maplemyth/UI/BundledMythImage.swift`: local WebP thumbnail decode와 memory cache
- `maplemythTests/`: shipping bundle·날짜·설정 unit test
- `maplemythUITests/`: 주요 사용자 journey UI test

## 실행

아래 명령은 repository root에서 실행한다.

```bash
open ios/maplemyth.xcodeproj
```

Xcode에서 `maplemyth` shared scheme과 호환되는 iOS Simulator를 선택해 실행한다.

## 테스트

호환되는 iOS 26.5 Simulator runtime이 설치된 환경에서 실행한다.

```bash
xcodebuild test \
  -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -destination 'platform=iOS Simulator,name=<installed simulator>'
```

현재 workstation은 iOS 26.5 SDK와 최대 iOS 26.4 installed runtime의 차이로 scheme runtime test가 destination 판정 전에 종료된다.
이 경우 실패를 test failure로 해석하지 말고 아래 app·unit-test·UI-test target source build와 수동 검증 결과를 각각 기록한다.

## 빌드

먼저 target과 shared scheme을 확인한다.

```bash
xcodebuild -list -project ios/maplemyth.xcodeproj
```

현재 workstation에서는 다음 검증용 build를 세 target에 각각 실행해 app source와 resource packaging, unit-test source, UI-test source를 확인한다.

```bash
set -e
mkdir -p /tmp/maplemyth-xcode/Build \
  /tmp/maplemyth-xcode/Intermediates \
  /tmp/maplemyth-xcode/Precompiled

for target in maplemyth maplemythTests maplemythUITests; do
  xcodebuild -project ios/maplemyth.xcodeproj \
    -target "$target" \
    -configuration Debug \
    -sdk iphonesimulator26.5 \
    -arch arm64 \
    CODE_SIGNING_ALLOWED=NO \
    SYMROOT=/tmp/maplemyth-xcode/Build \
    OBJROOT=/tmp/maplemyth-xcode/Intermediates \
    SHARED_PRECOMPS_DIR=/tmp/maplemyth-xcode/Precompiled \
    EXCLUDED_SOURCE_FILE_NAMES='*.xcassets' \
    build
done
```

`EXCLUDED_SOURCE_FILE_NAMES='*.xcassets'`는 SDK/runtime 불일치 환경의 compile 검증 전용이다.
호환 runtime이 준비되면 이 제외를 제거하고 AppIcon을 포함한 full build를 다시 검증한다.

## 배포

production signing과 App Store 제출 절차는 현재 정의되지 않았다.
검증용 unsigned simulator build를 배포 성공으로 간주하지 않는다.

## 작업 규칙

- `shared/app-assets/`의 JSON·WebP를 `ios/`에서 직접 수정하지 않고 root content pipeline으로 생성한다.
- content model, decoder 또는 resource membership 변경 시 shipping bundle의 365명·365개 image 검증을 유지한다.
- 알림 opt-in 변경 시 permission·subscribe·unsubscribe 결과가 확정된 경우에만 저장 상태를 바꾼다.
- 일시적 Firebase configuration/network 실패에서는 기존 알림 선택을 보존한다.
- `GoogleService-Info.plist`는 source control에 추가하거나 commit하지 않고 파일 내용도 출력하지 않는다.
- Firebase-enabled local build에서는 ignored `maplemyth/GoogleService-Info.plist`가 file-system synchronized app resource로 bundle에 포함될 수 있으며, 별도 tracked file reference를 추가하지 않는다.
- signing certificate와 provisioning profile을 project file에 포함하거나 commit하지 않는다.

## Mock / Dry-run 규칙

- Unit/UI test에서는 실제 APNs 등록이나 FCM topic subscribe를 수행하지 않는다.
- 알림 상태 전이는 `NotificationUpdateResult`의 확정·실패 결과로 검증한다.
- Firebase 설정이 없는 build에서도 offline content와 나머지 화면이 동작해야 한다.
- 실제 push delivery는 local ignored Firebase 설정과 사용자의 명시적 opt-in이 있는 수동 환경에서만 확인한다.

## 환경 변수

필수 환경 변수는 없다.
선택형 Firebase Messaging은 local ignored `maplemyth/GoogleService-Info.plist`를 사용한다.
Firebase-enabled build에서는 이 파일이 app bundle resource로 포함될 수 있지만 source control에는 절대 commit하지 않으며, 파일 내용이나 registration identifier를 출력하지 않는다.

## 자주 깨지는 부분

- Xcode target·shared scheme·Swift Package 연결과 file-system synchronized resource membership
- 공통 JSON decode, schema version, `dayIndex` 1...365 및 leap-day 처리
- shipping bundle의 JSON과 365개 WebP 포함 여부
- image asset별 thumbnail cache key와 view 크기 기반 decode
- notification permission·topic subscription·저장 상태 간 일관성
- iOS Simulator SDK/runtime와 asset catalog toolchain 호환성

## 수동 검증 방법

```text
1. 호환되는 iOS Simulator에서 maplemyth shared scheme을 실행한다.
2. 오늘 카드의 날짜 이동·상세 진입과 라이브러리 search를 확인한다.
3. 즐겨찾기와 읽기 수준·font·light/dark 설정의 persistence를 확인한다.
4. 작은 iPhone과 iPad에서 긴 이름·설명, image crop, Dynamic Type와 VoiceOver label을 확인한다.
5. Firebase 설정이 없는 build에서 offline 흐름이 유지되는지 확인한다.
6. 실행하지 못한 scheme test 또는 push delivery와 환경 제약을 결과에 기록한다.
```

## 기타 관례

- `ios/maplemyth.xcodeproj`가 바로 열리는 flattened 경로를 유지한다.
- platform 동작과 환경 제약은 `docs/platform/ios.md`, 검증 결과는 `docs/quality/testing.md`와 동기화한다.
