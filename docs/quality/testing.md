# 검증 전략

## 공통 content gate

- 인물 수 정확히 365
- unique `id`, `slug`, `dayIndex`
- `dayIndex` 1...365와 `MM-dd` 평년 날짜 365개 완전 coverage
- 필수 Trojan War, Odyssey, 주요 deity/hero roster
- 두 설명 non-empty와 적정 길이
- image file, license, attribution, source link 완전성
- audio/CDN URL 부재

```bash
python3 scripts/build_app_content.py
python3 tools/validate_content.py --write-report
```

## Android

- Pure unit test: JSON decode, date resolver, search/filter, settings model
- Compose journey test: 오늘 카드, drawer 설정, 설명 전환, 검색과 즐겨찾기
- Build gate: `testDebugUnitTest`, `assembleDebug`, `lintDebug`, minified `assembleRelease`
- Device가 있을 때 `connectedDebugAndroidTest`

## iOS

- Swift Testing: 실제 shipping bundle 365개 invariant, Gregorian/leap-day resolver, story search, settings persistence
- XCTest UI journey: 오늘 카드, swipe/date 이동, 설정, search/detail/favorite
- Build gate: project/scheme 확인, app target·test target simulator source compile
- 현재 deployment target과 설치 runtime이 다르면 compile 성공과 runtime test 미실행을 구분해 기록한다.

## 수동 visual QA

- 작은 phone과 tablet에서 first screen가 과밀하지 않은지 확인
- light/dark mode, Dynamic Type 또는 font 3단계 확인
- 긴 상세 설명과 긴 한글 이름에서 clipping 확인
- image가 다양한 비율이어도 crop의 핵심 피사체가 유지되는지 확인
- VoiceOver/TalkBack label과 touch target 확인

## 최근 통합 검증

2026-08-23 local workstation 기준 결과다.

- Content builder와 validator: 365명, 365일, 365개 WebP, attribution/license/SHA-256 모두 PASS
- Android: unit test 19개 PASS, Compose journey test compile PASS, debug APK와 minified unsigned release APK PASS
- Android lint: 0 errors. 남은 8 warnings는 API 36·Android Studio Otter 3 호환 범위로 고정한 toolchain/dependency의 newer-version 안내다.
- Android package: debug/release 모두 최종 JSON SHA 일치, image 365개, secret-like filename 0개
- iOS: app, unit-test, UI-test target의 simulator source build PASS. App bundle의 최종 JSON SHA와 image 365개 확인
- iOS runtime: iOS 26.4 iPhone 17 Pro와 iPad mini에서 launch 및 light/dark layout을 수동 확인. 오늘 hero의 detail 진입 UI도 최종 build에서 확인
- 제한: Android AVD가 없어 Compose journey는 device에서 실행하지 못했다. Xcode 26.6은 iOS 26.5 SDK를 사용하지만 설치 runtime은 최대 26.4라 scheme test destination 판정 전에 종료된다.
