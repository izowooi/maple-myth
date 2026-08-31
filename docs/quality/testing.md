# 검증 전략

## 공통 content gate

- 인물 수 정확히 365
- unique `id`, `slug`, `dayIndex`
- `dayIndex` 1...365와 `MM-dd` 평년 날짜 365개 완전 coverage
- 필수 Trojan War, Odyssey, 주요 deity/hero roster
- 두 설명 non-empty와 적정 길이
- image file, license, attribution, source link 완전성
- Wikimedia/AI-generated source type별 license 또는 generation metadata·SHA-256 완전성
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
- Build gate: project/scheme과 available destination 확인, AppIcon을 포함한 full scheme build, unit·UI test 결과
- 최소 지원 호환성은 iOS 26.4.x Simulator에서 검증하고 최신 available OS 또는 physical device 검증은 별도로 실행한다.
- Build·sign·install·launch와 unit·UI test 결과를 destination별로 구분하며, 실행되지 않은 test는 PASS로 기록하지 않는다.

## 수동 visual QA

- 작은 phone과 tablet에서 first screen가 과밀하지 않은지 확인
- light/dark mode, Dynamic Type 또는 font 3단계 확인
- 긴 상세 설명과 긴 한글 이름에서 clipping 확인
- image가 다양한 비율이어도 crop의 핵심 피사체가 유지되는지 확인
- AI-generated image의 named figure, 대표 상징, 장면 적합성, text/watermark 부재를 시각 확인
- VoiceOver/TalkBack label과 touch target 확인

## 최근 통합 검증

2026-08-23 local workstation 기준 결과다.

- Content builder와 validator: 365명, 365일, 365개 WebP, attribution/license/SHA-256 모두 PASS
- Android: unit test 19개 PASS, Compose journey test compile PASS, debug APK와 minified unsigned release APK PASS
- Android lint: 0 errors. 남은 8 warnings는 API 36·Android Studio Otter 3 호환 범위로 고정한 toolchain/dependency의 newer-version 안내다.
- Android package: debug/release 모두 최종 JSON SHA 일치, image 365개, secret-like filename 0개
- iOS package: app, unit-test, UI-test target의 simulator source build PASS. App bundle의 최종 JSON SHA와 image 365개 확인
- iOS simulator launch: iOS 26.4 iPhone 17 Pro와 iPad mini에서 launch 및 light/dark layout을 수동 확인. 오늘 hero의 detail 진입 UI도 최종 build에서 확인
- iOS scheme test: iOS 26.4.1 iPhone 17 Pro Simulator에서 19 executions, 0 failures PASS
- iOS UI journey: 주요 journey 단일 test 1 PASS, 0 FAIL
- iOS physical device: Xcode 26.6의 iOS 26.5 platform component 복구 후 iOS 26.6.1 iPhone 15 Plus에서 Debug build·sign·install·launch PASS. App의 `MinimumOSVersion`은 26.4
- 제한: Android AVD가 없어 Compose journey는 device에서 실행하지 못했다.

2026-09-01 NovelAI V5 canary 결과:

- Token/model probe: persistent token과 `nai-diffusion-5-full` 사용 가능, account identifier 미출력
- Prompt plan: 365개 unique visual brief·positive/negative prompt·deterministic seed PASS
- Tool/queue unit test: 24개 PASS; `n_samples=1`, exact human-action, params v4, Karras, WebP decode·request reconcile·promotion preflight, CSRF·Host·next-ID·path traversal·thread/process parallel request 차단 확인
- Local queue smoke: pending 364, next `hera`, Zeus image route SHA 일치, sensitive HTML 0건 PASS
- Zeus canary: 1024×1024 WebP, seed 일치, SHA-256·metadata PASS, 26 Anlas 차감
- Content builder/validator: generated 1 + Wikimedia 364 mixed provenance PASS
- Android: unit test·instrumentation compile·debug/release APK·lint PASS, APK image 365개와 Zeus SHA 일치
- iOS: generic Simulator build와 iOS 26.4.1 전체 scheme test 19 executions/0 failures PASS, app image 365개와 Zeus SHA 일치
