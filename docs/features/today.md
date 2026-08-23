# 오늘의 인물

## 목표

앱을 열자마자 오늘 배정된 인물 한 명과 이야기에 집중한다. 첫 화면에는 학습에 필요한 요소만 두고 상세 설정은 drawer 또는 sheet로 숨긴다.

## 동작

- local 날짜의 `MM-dd`로 인물을 선택한다.
- 날짜, 인물 이름, 한 줄 hook, bundled image, 본문을 표시한다.
- 어린이용/성인용 설명을 즉시 전환한다.
- 이전/다음 button과 horizontal swipe로 하루씩 이동한다.
- 날짜를 직접 선택할 수 있다.
- 즐겨찾기 상태를 local에 저장한다.
- 현재 인물의 detail로 바로 이동해 관계·출처·image license·변경 고지를 확인할 수 있다.
- image alt text와 충분한 touch target을 제공한다.
- 날짜를 오늘에 둔 동안 자정·수동 시간 변경·time zone 변경을 감지해 오늘의 인물을 갱신한다.

2월 29일은 [날짜 매핑 결정](../architecture/date-mapping.md)을 따르며, 화면에 2월 28일 인물을 다시 보여 준다는 안내를 함께 표시한다. Content load에 실패하면 가짜 인물을 대신 보여 주지 않고 복구 가능한 error 화면을 표시한다.
