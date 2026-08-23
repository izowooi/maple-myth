# 제품 요구사항

## 목적과 사용자

오늘의 신화는 Greek/Roman mythology의 수많은 신·영웅·인물·괴물을 매일 한 명씩 쉽고 흥미롭게 학습하는 offline mobile app이다.

- 어린이는 짧고 쉬운 설명으로 핵심 이야기를 이해한다.
- 성인은 같은 인물의 배경과 관계, 이야기의 맥락을 상세 설명으로 읽는다.
- 사용자는 365명 규모의 catalogue를 검색하고 관심 인물을 다시 찾을 수 있다.

## 필수 범위

- Android: Kotlin + Jetpack Compose
- iOS: Swift + SwiftUI
- application/bundle ID: `com.izowooi.maplemyth`
- 인물 수: 최소 300명, 최대 365명. 초기 목표는 정확히 365명이다.
- 평년 날짜 365개와 인물 365명을 1:1로 배정한다.
- 한 날짜에는 인물을 정확히 한 명만 배정한다.
- Trojan War와 Odyssey의 주요 등장인물을 빠짐없이 포함한다.
- 영화·TV·게임 등 대중 media로 친숙해진 고전 신화 인물도 우선 포함한다. 현대 저작권 character 자체는 포함하지 않는다.
- 각 인물은 어린이용 `easy`와 성인용 `detail` 설명을 모두 가진다.
- 본문과 image는 app binary에 bundle하며 읽기에 network가 필요하지 않다.
- 첫 화면은 오늘의 인물에 집중하고 font·설명 수준·알림 같은 설정은 drawer/sheet에 둔다.
- catalogue 검색, story/category filter, 즐겨찾기를 제공한다.
- audio와 podcast는 이번 release에서 제외한다.
- Firebase config와 signing credential은 repository에 commit하지 않는다.

## 완료 조건

1. 두 platform app이 같은 365명 dataset을 decode하고 같은 날짜 규칙으로 인물을 선택한다.
2. 모든 인물의 `easy`, `detail`, local image, source, license/attribution metadata가 유효하다.
3. Zeus, Hera, Hermes, Achilles, Odysseus를 포함한 필수 roster validator가 통과한다.
4. app 실행 중 content/image를 CDN에서 가져오지 않는다.
5. Android unit test와 debug build, iOS compile/build와 가능한 test가 통과한다.
6. secret scanner와 staged diff 확인 뒤 허용된 파일만 commit/push한다.
