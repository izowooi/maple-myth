# Project AGENTS.md

이 문서는 `android/` 하위 프로젝트에만 적용한다.

## 프로젝트 목적

공통 로컬 콘텐츠를 Jetpack Compose UI로 제공하는 Android native client다.
오늘·탐색·즐겨찾기·상세 화면, 접근성 설정, 선택형 Firebase Cloud Messaging을 지원한다.

## 기술 스택

- Kotlin 2.2.10, Java 17
- Jetpack Compose, Material 3, DataStore Preferences, Kotlin Coroutines
- Android Gradle Plugin 9.0.1, Gradle 9.1.0
- `compileSdk = 36`, `targetSdk = 36`, `minSdk = 36`
- Firebase BOM과 Firebase Messaging을 사용하되 Google Services plugin은 local 설정이 있을 때만 적용한다.

## 주요 파일

- `app/src/main/java/com/izowooi/maplemyth/MainActivity.kt`: Android entrypoint
- `app/src/main/java/com/izowooi/maplemyth/ui/MapleMythApp.kt`: app navigation과 화면 상태 조정
- `app/src/main/java/com/izowooi/maplemyth/data/`: JSON parser·validator, 날짜 mapping, 검색, 설정·즐겨찾기 저장
- `app/src/main/java/com/izowooi/maplemyth/notifications/`: optional Firebase Messaging과 notification 상태 처리
- `app/src/main/java/com/izowooi/maplemyth/ui/`: Compose 화면, 설정 drawer, 공통 component와 theme
- `app/src/test/`: parser, 날짜 mapping, 검색, 설정, shipping content와 image state unit test
- `app/src/androidTest/`: Compose 사용자 journey test
- `app/build.gradle.kts`: application 설정, dependency, 공통 asset source와 optional Firebase wiring
- `../shared/app-assets/`: Gradle이 app에 직접 bundle하는 최종 JSON과 image

## 실행

연결된 API 36 device 또는 emulator에 debug build를 설치한다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew installDebug
```

## 테스트

unit test와 device 없이 가능한 instrumentation source compile을 먼저 실행한다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew testDebugUnitTest compileDebugAndroidTestKotlin
```

device 또는 AVD가 준비되어 있으면 Compose journey를 실행한다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew connectedDebugAndroidTest
```

## 빌드

Firebase 설정이 없는 clean-clone 경로까지 포함한 기본 build gate다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew testDebugUnitTest compileDebugAndroidTestKotlin assembleDebug lintDebug assembleRelease -PmapleMyth.disableFirebase=true
```

local Firebase 설정을 사용해야 할 때만 property를 빼고 build한다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew testDebugUnitTest assembleDebug
```

## 배포

production signing과 Play Console 제출 절차는 현재 정의되지 않았다.
signing 설정이나 store 배포 명령을 추정하거나 실행하지 않는다.

## 작업 규칙

- app에 bundle되는 JSON과 image를 `android/` 안에 복제하거나 직접 편집하지 않는다.
- content 변경은 root authoring/build pipeline을 거치고 Android production asset integrity test로 검증한다.
- parser는 schema 오류나 누락 asset을 가짜 인물로 대체하지 않고 명시적 오류로 처리한다.
- Firebase 설정 유무와 관계없이 build되는 optional integration을 유지한다.
- notification opt-in, OS permission, topic subscription 결과를 서로 다른 상태로 유지한다.
- identifier나 registration token을 저장하거나 log로 출력하지 않는다.

## Mock / Dry-run 규칙

- runtime content API는 없으며 모든 신화 콘텐츠는 local asset에서 읽는다.
- 현재 알림 관련 unit test는 `UserSettings.notificationsEnabled` 기본값만 검증한다.
- 알림 동작을 변경하면 `MapleMythApp`의 permission callback·`LaunchedEffect`와 `NotificationCoordinator`의 구독·해제 성공 및 실패 경로를 device에서 수동 검증한다.
- Firebase가 필요하지 않은 build와 test에는 `-PmapleMyth.disableFirebase=true`를 사용한다.
- 실제 topic subscription은 local Firebase 설정과 사용자의 opt-in이 모두 있을 때만 허용한다.

## 환경 변수

필수 runtime 환경 변수는 없다.
CLI에서 system JDK를 찾지 못하면 `JAVA_HOME`에 Android Studio bundled JBR 경로를 지정한다.
Firebase 설정은 환경 변수가 아니라 ignored local file로만 제공한다.

## 자주 깨지는 부분

- 공통 JSON schema와 strict parser, `1...365` date mapping 및 윤년 2월 29일 처리
- `AssetImage`의 asset-keyed state, bitmap downsampling과 제한된 `LruCache`
- DataStore의 `UserSettings.notificationsEnabled`와 `MapleMythApp` permission callback·`LaunchedEffect`, `NotificationCoordinator` 간 상태 동기화
- Firebase 설정이 있는 build와 없는 clean-clone build의 조건부 Google Services wiring
- Compose journey test의 semantic selector와 실제 navigation label

## 수동 검증 방법

```text
1. API 36 device 또는 emulator에 debug APK를 설치한다.
2. 오늘 카드, 날짜 swipe와 picker, 탐색 검색·filter, 상세, 즐겨찾기를 확인한다.
3. drawer에서 글자 크기, 쉬운·상세 설명, light·dark theme를 전환한다.
4. TalkBack label, touch target, 긴 한국어 이름·본문과 다양한 image 비율을 확인한다.
5. Firebase 설정을 사용한 경우 opt-in·permission 거부·구독 실패·구독 해제 실패 상태를 확인한다.
6. 실패 시 Gradle test report와 `adb logcat`에서 application process 범위만 확인하되 identifier는 공유하지 않는다.
```

## 기타 관례

- `minSdk`, `targetSdk`, `compileSdk`는 현재 36을 유지한다.
- API 37을 요구하는 dependency update는 compile SDK와 IDE migration을 함께 다루는 별도 변경으로 진행한다.
- 평탄화된 공통 asset 경로 `../shared/app-assets/`와 app 내부 `content/...`, `images/...` lookup 계약을 유지한다.
- production signing 또는 store 배포가 정의되기 전에는 unsigned release build까지만 검증한다.
