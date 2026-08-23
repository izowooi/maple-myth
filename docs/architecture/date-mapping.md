# 날짜 매핑 결정

## 결정

Dataset은 평년의 365개 날짜와 365명을 1:1로 연결한다. Calendar year가 바뀌어도 같은 `MM-dd`에는 같은 인물을 보여 준다.

## 윤년

상한이 365명이므로 2월 29일 전용 366번째 인물은 만들지 않는다.

- 2월 29일은 2월 28일에 배정된 인물을 한 번 더 보여 준다.
- 3월 1일 이후의 mapping은 평년과 같으며 하루씩 밀리지 않는다.
- UI는 2월 29일임을 그대로 표시하고 반복 정책을 숨기지 않는다.

## Resolver 규칙

1. 사용자의 local time zone을 유지하되 month/day는 Gregorian calendar로 계산한다.
2. `02-29`이면 `02-28` key로 normalize한다.
3. 나머지는 `MM-dd` key를 그대로 조회한다.
4. 누락 또는 중복 결과는 fallback character로 숨기지 않고 content error로 처리한다.

Android unit test는 평년 365일 전체 coverage와 윤년 경계를 검증한다. iOS unit test는 같은 평년·윤년 규칙에 더해 12월 31일/1월 1일 이동과 사용자의 기본 calendar가 Gregorian이 아닌 경우도 검증한다. 실제 system time-zone 변경 반응은 lifecycle/device journey에서 확인한다.
