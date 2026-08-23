# Android

## Stack과 제약

- Kotlin, Jetpack Compose, Material 3
- application ID `com.izowooi.maplemyth`
- `minSdk = 36`, `targetSdk = 36`, `compileSdk = 36`
- `shared/app-assets/`를 Gradle `main` asset source로 직접 bundle

Version catalog는 base API 36에서 AAR metadata가 호환되는 최신 stable 범위로 고정한다. 현재 Android Studio Otter 3과 맞는 AGP 9.0.1·Gradle 9.1·Core 1.17을 유지하고, API 37을 요구하지 않는 Kotlin 2.2.10, Compose BOM 2026.06.01, Lifecycle 2.10, Activity 1.12.4를 사용한다. 상위 lint 제안은 IDE와 compile SDK를 함께 올리는 별도 migration으로 다룬다.

## 기준 명령

Android Studio bundled JBR을 사용하는 local 예시다.

```bash
cd android
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" ./gradlew testDebugUnitTest assembleDebug
```

Firebase 설정이 없는 clean-clone 경로는 `-PmapleMyth.disableFirebase=true`로 검증한다. `google-services.json`이 local에 있을 때만 Google Services plugin과 FCM topic 구독을 활성화한다.
[FCM 25.1의 `onRegistered()` callback](https://firebase.google.com/docs/reference/kotlin/com/google/firebase/messaging/FirebaseMessagingService)에서는 identifier를 저장하거나 출력하지 않고, 기존 DataStore opt-in이 true일 때만 `myth_daily_ko` topic을 복원한다. 구독 해제 실패 시에는 꺼짐으로 잘못 저장하지 않고 기존 활성 상태와 오류 안내를 유지한다.

## 구조

- `data/`: JSON parser/validator, 365일 resolver, 검색, DataStore 설정·즐겨찾기
- `notifications/`: optional Firebase Messaging과 foreground notification channel
- `ui/screens/`: 오늘, 검색어·종류·story filter 탐색, 즐겨찾기, detail
- `ui/settings/`: 왼쪽 drawer의 글자 크기·설명 수준·알림·theme
- `src/test/`: parser, 날짜, 검색, 365개 production asset integrity

목록과 hero image loader는 측정된 view pixel 크기로 WebP를 downsample하고 제한된 `LruCache`를 사용한다. 오늘 날짜를 따라가는 동안 lifecycle resume와 Android date/time/time-zone broadcast를 함께 처리한다.
