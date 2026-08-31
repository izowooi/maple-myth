# 오늘의 신화 문서 인덱스

이 파일은 사람과 AI agent가 함께 사용하는 canonical 문서 진입점이다. 구현을 바꾸면 관련 source code와 아래 leaf 문서를 같은 변경에서 함께 갱신한다.

## 제품

- [제품 요구사항](product/requirements.md): 목표 사용자, 핵심 범위, 완료 조건
- [오늘의 인물](features/today.md): 날짜 이동, 두 단계 설명, 즐겨찾기
- [인물 탐색과 설정](features/library-and-settings.md): 검색, filter, font, 알림

## Architecture와 content

- [전체 architecture](architecture/overview.md): Android/iOS/shared 경계와 offline 원칙
- [Content schema](architecture/content-schema.md): 365명 roster, 날짜 배정, image attribution 계약
- [날짜 매핑 결정](architecture/date-mapping.md): 평년 365일과 윤년 2월 29일 처리
- [자료 수집과 이미지 provenance](content/sourcing-and-attribution.md): Wikimedia license와 AI 생성 metadata 검증
- [콘텐츠 편집 가이드](content/editorial-style.md): 어린이·성인 원고의 문체와 검수 기준

## Platform

- [Android](platform/android.md): Jetpack Compose 구조와 명령
- [iOS](platform/ios.md): SwiftUI 구조와 명령

## Quality와 security

- [검증 전략](quality/testing.md): build, unit/UI test, content validator
- [보안](security.md): Firebase 설정과 commit 금지 파일

## 문서 동기화 규칙

| 변경 | 함께 갱신할 문서 |
|---|---|
| 사용자 기능 또는 UI | `features/*` + 해당 `platform/*` |
| JSON field 또는 날짜 규칙 | `architecture/content-schema.md` 또는 `date-mapping.md` |
| 인물·image·source | `content/sourcing-and-attribution.md` + collection report |
| build/test 명령 | 해당 `platform/*` + `quality/testing.md` |
| credential/Firebase 처리 | `security.md` |
| 폴더 또는 책임 경계 | `architecture/overview.md` + 이 index |

상세 문서를 추가하거나 이름을 바꾸면 이 파일의 link가 유효한지도 확인한다.
