# 업무 SQL 실행 결과

Windows의 SQLite 3.53.1에서 실행한 표준 출력입니다. `NULL`은 SQL의 빈 값, `rows=N`은 반환 행 수입니다. [업무 질문과 SQL](queries.sql)

[일정 조회](#q01-12월-회차-4개) · [조인 비교](#q03-회차와-유효-예약의-inner-join) · [좌석 집계](#q06-회차별-잔여-좌석) · [수정과 삭제](#q09-대기-예약-확정)

```sh
python -X utf8 run_lab.py queries
```

## Q01 12월 회차 4개

같은 시각인 201번과 202번은 회차 ID 순서로 비교합니다. 운영자는 출력 순서대로 가장 이른 회차를 안내할 수 있습니다.

<!-- result:Q01:start -->

```text
session_id|starts_at|seat_limit
201|2026-12-19 10:00|6
202|2026-12-19 10:00|8
203|2026-12-20 14:00|4
204|2026-12-22 18:30|8
rows=4
```

<!-- result:Q01:end -->

## Q02 여러 좌석을 잡은 확정 예약

좌석 수로 정렬해 함께 세팅할 좌석이 많은 팀을 먼저 확인합니다.

<!-- result:Q02:start -->

```text
booking_id|session_id|seat_count
311|206|4
305|202|3
301|201|2
rows=3
```

<!-- result:Q02:end -->

## Q03 회차와 유효 예약의 INNER JOIN

확정·대기 예약이 연결되는 회차만 출력합니다. 결과는 16행입니다. [같은 조건의 LEFT JOIN](#q05-같은-조건의-left-join)

<!-- result:Q03:start -->

```text
session_id|booking_id|booking_state
201|301|confirmed
201|302|confirmed
201|303|pending
202|304|confirmed
202|305|confirmed
203|307|confirmed
204|308|confirmed
204|309|pending
205|310|confirmed
206|311|confirmed
206|312|confirmed
207|313|confirmed
208|314|confirmed
209|315|confirmed
209|316|pending
210|317|confirmed
rows=16
```

<!-- result:Q03:end -->

## Q04 12월에 편성된 강좌

101번 강좌의 두 회차는 같은 강좌로 묶습니다. 기간 내 홍보할 강좌는 7개입니다.

<!-- result:Q04:start -->

```text
workshop_id|title
101|손으로 빚는 컵
102|실 제본 노트
103|나무 트레이
104|리놀륨 판화
105|천연색 손수건
106|유약 색 견본
107|가죽 카드 지갑
rows=7
```

<!-- result:Q04:end -->

## Q05 같은 조건의 LEFT JOIN

Q03과 같은 `sessions`와 `bookings`를 조인합니다. 유효 예약 조건을 `ON`에 두면 취소 건만 있는 211번과 예약이 없는 212번도 회차 행으로 남고, 연결할 `booking_id`와 `booking_state`만 `NULL`이 됩니다. 이 두 행이 더해져 Q05는 18행, Q03은 16행입니다.

<!-- result:Q05:start -->

```text
session_id|booking_id|booking_state
201|301|confirmed
201|302|confirmed
201|303|pending
202|304|confirmed
202|305|confirmed
203|307|confirmed
204|308|confirmed
204|309|pending
205|310|confirmed
206|311|confirmed
206|312|confirmed
207|313|confirmed
208|314|confirmed
209|315|confirmed
209|316|pending
210|317|confirmed
211|NULL|NULL
212|NULL|NULL
rows=18
```

<!-- result:Q05:end -->

## Q06 회차별 잔여 좌석

회차별로 `confirmed_bookings`는 확정 예약 행을 세고, `confirmed_seats`는 그 예약들이 신청한 좌석을 합산합니다. `seats_left`는 회차 정원에서 확정 좌석을 뺀 값입니다. 회차 201은 정원 6석에 확정 2건이 3석을 쓰므로 3석이 남습니다. 211번은 확정 예약과 확정 좌석이 모두 0입니다. [대표 4회차 좌석 도표](README.md#회차별-좌석-현황)

<!-- result:Q06:start -->

```text
session_id|confirmed_bookings|confirmed_seats|seats_left
201|2|3|3
202|2|4|4
203|1|2|2
204|1|2|6
205|1|1|5
206|2|6|4
207|1|2|3
208|1|1|5
209|1|2|8
210|1|1|3
211|0|0|8
212|0|0|12
rows=12
```

<!-- result:Q06:end -->

## Q07 강좌별 예상 매출

확정 신청의 좌석 수와 예약 당시 단가를 곱해 합산했습니다. 105번 강좌에는 확정 좌석 6석이 있어 162,000원입니다.

<!-- result:Q07:start -->

```text
workshop_id|title|confirmed_revenue_krw
105|천연색 손수건|162000
101|손으로 빚는 컵|156000
103|나무 트레이|84000
102|실 제본 노트|76000
106|유약 색 견본|60000
108|유리구슬 목걸이|48000
109|은실 반지|48000
107|가죽 카드 지갑|36000
104|리놀륨 판화|26000
rows=9
```

<!-- result:Q07:end -->

## Q08 평균보다 정원이 큰 회차

- **안쪽 쿼리**는 `AVG(seat_limit)`으로 12개 회차의 평균 정원 `7.25`를 구합니다.
- **바깥 쿼리**는 그 값을 `WHERE seat_limit > (...)`의 기준으로 사용해 정원 8석 이상인 회차 6개를 출력합니다. 공방 운영자는 이 회차부터 공간을 확인할 수 있습니다.

<!-- result:Q08:start -->

```text
session_id|seat_limit
212|12
206|10
209|10
202|8
204|8
211|8
rows=6
```

<!-- result:Q08:end -->

## Q09 대기 예약 확정

209번은 Q06에서 8석이 남았습니다. 두 자리를 신청한 316번의 상태가 `pending`에서 `confirmed`로 바뀌었습니다.

<!-- result:Q09:start -->

```text
booking_id|session_id|seat_count|booking_state
316|209|2|confirmed
rows=1
```

<!-- result:Q09:end -->

## Q10 실습용 취소 예약 삭제

`RETURNING`이 삭제한 318번의 직전 값을 반환했습니다. 다음 재현을 위해 Q09와 Q10은 결과를 얻은 뒤 같은 트랜잭션에서 되돌렸습니다.

<!-- result:Q10:start -->

```text
booking_id|session_id|booking_state
318|211|cancelled
rows=1
```

<!-- result:Q10:end -->
