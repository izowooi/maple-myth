# Project AGENTS.md

이 문서는 `ios/` 하위의 native iOS client에 적용한다.
저장소 공통 content·license·Git·보안 규칙은 상위 `AGENTS.md`를 따른다.

## 프로젝트 목적

공통 로컬 콘텐츠를 SwiftUI로 제공하는 iOS native client다.
오늘·라이브러리·즐겨찾기·상세·설정 화면, 접근성 표시와 선택형 Firebase Messaging을 지원한다.

## 기술 스택

- Swift 6.0, SwiftUI, Observation, Codable, ImageIO
- iOS 26.4 deployment target, Xcode가 선택한 generic iOS SDK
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
xcodebuild -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -showdestinations
```

Xcode에서 `maplemyth` shared scheme과 `-showdestinations`에 표시된 실제 available destination을 선택해 실행한다.
Project와 shared scheme은 특정 SDK 또는 runtime version을 pin하지 않는다.
iOS 26.4.x destination 명시는 최소 지원 test에서만 사용한다.

## 테스트

최소 지원 호환성은 설치된 iOS 26.4.x Simulator에서 scheme test로 검증한다.
아래 destination은 현재 available한 기준 예시이며, 없으면 `-showdestinations`에 표시된 다른 iOS 26.4.x destination으로 교체한다.

```bash
xcodebuild test \
  -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -destination 'platform=iOS Simulator,OS=26.4.1,name=iPhone 17 Pro'
```

최신 available iOS Simulator 또는 physical device 검증은 최소 버전 검증과 별도로 실행한다.
Unit test와 UI test 결과를 분리해 기록하고, 실행되지 않은 test를 전체 scheme test PASS로 기록하지 않는다.

## 빌드

먼저 target, shared scheme과 destination을 확인한다.

```bash
xcodebuild -list -project ios/maplemyth.xcodeproj
xcodebuild -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -showdestinations
```

Xcode가 선택한 generic Simulator SDK와 destination으로 AppIcon을 포함한 full scheme build를 실행한다.

```bash
xcodebuild build \
  -project ios/maplemyth.xcodeproj \
  -scheme maplemyth \
  -configuration Debug \
  -destination 'generic/platform=iOS Simulator' \
  CODE_SIGNING_ALLOWED=NO
```

최신 physical device 검증은 `-showdestinations`의 해당 device를 선택해 Debug build·sign·install·launch를 모두 확인한다.
SDK 또는 platform component가 없다는 오류가 나면 deployment target을 바꾸지 말고 Xcode Components와 설치 runtime을 먼저 복구한다.

```bash
xcrun simctl list runtimes
xcodebuild -downloadPlatform iOS
```

## 배포

production signing과 App Store 제출 절차는 현재 정의되지 않았다.
검증용 unsigned simulator build를 배포 성공으로 간주하지 않는다.

## 작업 규칙

- content model, decoder 또는 resource membership 변경 시 shipping bundle의 365명·365개 image 검증을 유지한다.
- 알림 opt-in 변경 시 permission·subscribe·unsubscribe 결과가 확정된 경우에만 저장 상태를 바꾼다.
- 일시적 Firebase configuration/network 실패에서는 기존 알림 선택을 보존한다.
- Firebase-enabled local build에서는 ignored `maplemyth/GoogleService-Info.plist`가 file-system synchronized app resource로 bundle에 포함될 수 있으며, 별도 tracked file reference를 추가하지 않는다.
- signing certificate와 provisioning profile을 project file에 포함하거나 commit하지 않는다.

## Mock / Dry-run 규칙

- Unit/UI test에서는 실제 APNs 등록이나 FCM topic subscribe를 수행하지 않는다.
- 알림 상태 전이는 `NotificationUpdateResult`의 확정·실패 결과로 검증한다.
- 실제 push delivery는 local ignored Firebase 설정과 사용자의 명시적 opt-in이 있는 수동 환경에서만 확인한다.

## 환경 변수

필수 환경 변수는 없다.
선택형 Firebase Messaging은 local ignored `maplemyth/GoogleService-Info.plist`를 사용한다.

## 자주 깨지는 부분

- Xcode target·shared scheme·Swift Package 연결과 file-system synchronized resource membership
- 공통 JSON decode, schema version, `dayIndex` 1...365 및 leap-day 처리
- shipping bundle의 JSON과 365개 WebP 포함 여부
- image asset별 thumbnail cache key와 view 크기 기반 decode
- notification permission·topic subscription·저장 상태 간 일관성
- Xcode가 선택한 SDK와 설치된 platform component·Simulator runtime의 가용성

## 수동 검증 방법

```text
1. iOS 26.4.x Simulator에서 maplemyth shared scheme을 실행해 최소 지원 버전을 검증한다.
2. 최신 available Simulator 또는 physical device에서 별도로 launch를 검증한다.
3. 오늘 카드의 날짜 이동·상세 진입과 라이브러리 search를 확인한다.
4. 즐겨찾기와 읽기 수준·font·light/dark 설정의 persistence를 확인한다.
5. 작은 iPhone과 iPad에서 긴 이름·설명, image crop, Dynamic Type와 VoiceOver label을 확인한다.
6. Firebase 설정이 없는 build에서 offline 흐름이 유지되는지 확인한다.
7. 각 destination의 OS와 build·sign·install·launch·unit·UI test 결과를 구분해 기록한다.
```

## 기타 관례

- `ios/maplemyth.xcodeproj`가 바로 열리는 flattened 경로를 유지한다.
- platform 동작과 환경 제약은 `docs/platform/ios.md`, 검증 결과는 `docs/quality/testing.md`와 동기화한다.
