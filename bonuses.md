# 보너스 과제 검증

SQLite 3.53.1에서 [같은 스키마](schema.sql)와 [샘플 데이터](sample_data.sql)를 적용해 실행했습니다.

```sh
python -X utf8 run_lab.py bonuses
```

## 인덱스 전후 비교

선택한 질문은 Q02의 **좌석을 두 개 이상 확정한 예약 상위 3건**입니다. 스키마에 기본 키나 `UNIQUE` 제약으로 선언하지 않은 `bookings.seat_count`를 대상으로 삼았습니다. 두 번의 실험은 [queries.sql](queries.sql)의 Q02를 그대로 사용합니다.

```sql
SELECT booking_id, session_id, seat_count
FROM bookings
WHERE booking_state = 'confirmed' AND seat_count >= 2
ORDER BY seat_count DESC, booking_id
LIMIT 3;
```

### 적용 전

SQLite의 `EXPLAIN QUERY PLAN`과 Q02의 실행 결과입니다.

<!-- result:without-index:start -->

```text
id|parent|notused|detail
4|0|216|SCAN bookings
21|0|0|USE TEMP B-TREE FOR ORDER BY
rows=2

booking_id|session_id|seat_count
311|206|4
305|202|3
301|201|2
rows=3
```

<!-- result:without-index:end -->

### 적용 후

```sql
CREATE INDEX idx_bookings_seat_count ON bookings (seat_count DESC);
```

<!-- result:with-index:start -->

```text
id|parent|notused|detail
5|0|203|SEARCH bookings USING INDEX idx_bookings_seat_count (seat_count>?)
rows=1

booking_id|session_id|seat_count
311|206|4
305|202|3
301|201|2
rows=3
```

<!-- result:with-index:end -->

적용 전에는 `bookings`를 스캔한 뒤 임시 B-트리로 정렬했습니다. 적용 후에는 `seat_count` 범위를 인덱스로 찾고 같은 3행을 반환했으며 실행 계획에서 임시 정렬이 사라졌습니다. 예약 상태는 여전히 조건으로 확인합니다. 실습 데이터 18행에서는 실행 시간 차이를 평가하기 어려우므로 계획만 비교했습니다. 운영에서는 이 조회가 자주 실행되고 예약이 늘어날 때 인덱스의 유지 비용과 함께 검토할 만합니다. 실험이 끝나면 인덱스를 되돌려 기본 스키마로 돌아갑니다. [SQLite 실행 계획 해설](https://www.sqlite.org/eqp.html)

## 조인과 서브쿼리 비교

질문은 Q04와 같은 **12월에 실제로 회차가 편성된 강좌**입니다.

### INNER JOIN

```sql
SELECT DISTINCT w.workshop_id, w.title
FROM workshops AS w
INNER JOIN sessions AS s ON s.workshop_id = w.workshop_id
WHERE s.starts_at >= '2026-12-01 00:00' AND s.starts_at < '2027-01-01 00:00'
ORDER BY w.workshop_id;
```

<!-- result:join:start -->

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

<!-- result:join:end -->

### EXISTS 서브쿼리

```sql
SELECT w.workshop_id, w.title
FROM workshops AS w
WHERE EXISTS (
    SELECT 1
    FROM sessions AS s
    WHERE s.workshop_id = w.workshop_id
      AND s.starts_at >= '2026-12-01 00:00' AND s.starts_at < '2027-01-01 00:00'
)
ORDER BY w.workshop_id;
```

<!-- result:exists:start -->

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

<!-- result:exists:end -->

두 쿼리의 열, 순서, 7개 강좌가 일치했습니다. 101번 강좌처럼 12월 회차가 여러 개인 경우 `JOIN`은 회차 수만큼 생긴 행을 `DISTINCT`로 합칩니다. 이 질문에는 회차의 존재만 필요하므로 `EXISTS`가 질문의 뜻을 더 직접 표현합니다. 회차 날짜도 결과에 표시하는 보고서에는 `JOIN`이 읽기 쉽습니다.
