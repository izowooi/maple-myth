# 오늘의 신화 Android

Jetpack Compose Material 3로 만든 오프라인 Android 앱입니다. `minSdk`, `targetSdk`, `compileSdk`는 모두 36을 유지합니다.

## 실행과 검증

터미널에 system JDK가 없다면 Android Studio의 JBR을 사용합니다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" \
  ./gradlew testDebugUnitTest assembleDebug
```

Firebase 설정이 없는 clean clone과 같은 조건은 다음처럼 검증할 수 있습니다.

```bash
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" \
  ./gradlew clean testDebugUnitTest assembleDebug -PmapleMyth.disableFirebase=true
```

`app/google-services.json`이 로컬에 있을 때만 Google Services Gradle plugin과 실제 topic subscription이 활성화됩니다. 설정 파일은 `.gitignore` 대상이며 커밋하지 않습니다.

## 콘텐츠 계약

런타임 데이터는 repository 공용 `shared/app-assets/content/myth_figures.json`, 이미지는 `shared/app-assets/images/<imageAsset>`에 있습니다. Gradle이 이 폴더를 `main` asset source로 직접 bundle하므로 app 안에서는 기존처럼 `content/...`, `images/...`로 읽습니다. 앱은 누락되거나 잘못된 콘텐츠 대신 가짜 인물을 만들지 않고 오류 화면을 표시합니다.

최상위 JSON:

```json
{
  "version": 1,
  "count": 365,
  "figures": []
}
```

인물별 필드:

| 필드 | 필수 | 설명 |
|---|---:|---|
| `id`, `slug` | O | 영구 식별자. `id`는 365개 모두 unique |
| `dayIndex` | O | `1...365`를 중복·누락 없이 한 번씩 사용 |
| `nameKo`, `nameEn` | O | 한국어·영문 이름 |
| `romanName` |  | 로마식 이름 |
| `category` | O | 신, 영웅, 인간, 괴물 등 filter 값 |
| `oneLine` | O | 첫 카드의 한 줄 소개 |
| `simpleDescription` | O | 초등학생이 읽을 쉬운 설명 |
| `detailedDescription` | O | 성인이 읽을 상세 설명 |
| `imageAsset` |  | 생략 시 `<slug>.webp` |
| `imageAltKo` | O | 접근성을 위한 image 대체 설명 |
| `aliases`, `tags` |  | 검색·분류용 문자열 배열 |
| `sourceUrl` |  | 본문 참고 자료 URL |
| `imageSourceUrl` | O | Wikimedia Commons 파일 설명 또는 AI provider 생성 정보 URL |
| `imageAttribution` | O | 작가·기관 attribution |
| `imageLicense` | O | Public domain·재사용 license 또는 AI 생성물 이용 조건 |
| `imageLicenseUrl` | O | HTTPS license/rights link |
| `imageModification` | O | resize·WebP 재인코딩 또는 AI 생성 model·크기 고지 |

`wikipedia.url`과 `image.{sourceUrl,attribution,license}` nested metadata도 parser가 지원합니다. 이미지 파일명에는 경로를 넣을 수 없으며 WebP, PNG, JPG만 허용합니다.

`MythDayMapper`는 일반 해의 모든 날짜를 `1...365`에 1:1로 대응합니다. 윤년의 2월 29일만 2월 28일의 `dayIndex = 59`를 반복하며, 3월 1일 이후 매핑은 일반 해와 동일합니다.

## 주요 구조

- `data/`: JSON parser, content validator, 날짜 mapper, 검색, DataStore 설정·즐겨찾기
- `notifications/`: optional Firebase Messaging topic과 foreground notification
- `ui/screens/`: 오늘, 탐색, 즐겨찾기, detail
- `ui/settings/`: 왼쪽 drawer의 글자 크기·설명 수준·알림·테마
- `ui/components/`: 로컬 asset image loader와 공통 카드
- `src/test/`: 날짜 매핑, parser, 365개 integrity, 검색 테스트

오디오, 팟캐스트, CDN 의존성은 사용하지 않습니다.
