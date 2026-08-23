# Architecture overview

## 책임 경계

```text
maple-myth/
├── android/       Jetpack Compose application과 platform test
├── ios/           SwiftUI application과 platform test
├── shared/        canonical roster, app-assets, research, license manifest, branding
├── tools/         Wikimedia collector와 content validator
└── docs/          이 index를 시작점으로 한 llm-wiki
```

`shared/`가 content의 source of truth다. Gradle과 Xcode는 `shared/app-assets/`를 각각 asset/resource root로 직접 package하며, platform source 안에서 JSON이나 365개 image를 복제·수정하지 않는다.

## Runtime 원칙

- UI는 native framework만 사용한다.
- Static mythology data는 bundled JSON으로 decode한다.
- Image는 bundled WebP/PNG를 사용한다.
- 목록 image는 view의 실제 pixel 크기에 맞춰 downsample하고 작은 memory cache를 사용한다.
- 설정과 즐겨찾기는 device-local storage에 보관한다.
- Firebase는 config가 있을 때만 guarded bootstrap한다. Content 읽기는 Firebase나 network에 의존하지 않는다.
- Audio, podcast, CDN client는 포함하지 않는다.

## 주요 흐름

```text
bundled JSON + images
        ↓
content loader → invariant validation → repository
        ↓                              ↓
daily resolver                  search/filter/favorites
        ↓                              ↓
오늘의 인물 UI  ← shared settings →  library/detail UI
```

Build 전에 content validator가 count, 날짜, 필수 roster, 설명, image와 license를 검사한다. Runtime loader도 decode 실패를 조용히 숨기지 않고 사용자가 이해할 수 있는 error state를 표시한다.
