# 인물 탐색과 설정

## Library

- 한글·영문 이름과 alias를 검색한다.
- deity, hero, mortal, monster, spirit 같은 종류를 filter한다.
- Trojan War, Odyssey, Argonautica 등 story tag를 독립 filter로 제공하고 본문도 통합 검색한다.
- 검색어·종류·story filter는 함께 적용되며 detail을 보고 돌아와도 Android 탐색 상태를 유지한다.
- 결과에서 detail로 이동하고 즐겨찾기를 바꿀 수 있다.
- Empty search result와 content error를 구분한다.

## Settings

첫 화면을 단순하게 유지하기 위해 platform에 맞는 drawer, sheet 또는 side panel 안에 둔다.

- 설명 수준: 어린이용 / 성인용
- font scale: 작게 / 기본 / 크게
- theme: system / light / dark
- daily notification opt-in

Audio와 podcast setting은 이번 release에 만들지 않는다. Firebase가 설정되지 않은 build에서는 notification 기능의 제한을 명확히 표시하고 content 기능은 그대로 제공한다.
