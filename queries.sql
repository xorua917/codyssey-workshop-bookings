-- 공방 수업 예약 장부 · 업무 질문과 실행 순서
-- 사용 대상: 여러 강좌와 날짜별 회차를 관리하는 공방 운영자.
-- 업무 문제: 같은 회원 정보를 한 곳에서 관리하며 회차 배정, 대기 확정, 좌석 및 예상 매출을 확인한다.
-- Q01 다음에 안내할 12월 회차 4개는?                     [편성표 안내]
-- Q02 여러 좌석을 예약한 확정 건 중 상위 3건은?          [단체 준비]
-- Q03 회차에 연결된 유효 예약은?                         [참가 명단]
-- Q04 12월에 실제로 편성된 강좌는?                        [홍보 대상]
-- Q05 유효 예약이 아직 없는 회차까지 포함하면?            [추가 모집]
-- Q06 회차별 확정 건수·확정 좌석·남은 좌석은?             [대기 배정]
-- Q07 강좌별 확정 좌석의 예상 매출은?                      [매출 전망]
-- Q08 전체 회차 평균보다 정원이 높은 회차는?               [공간 준비]
-- Q09 잔여 좌석을 확인한 뒤 대기 예약 316을 확정한다.
-- Q10 테스트용 취소 예약 318을 지운다.
-- 질문은 일정 안내·홍보, 수업 준비, 모집·대기 배정, 예상 매출·공간 판단에 바로 쓰이는지로 골랐다.
-- Q06에서 회차별 정원이 필요해 강좌와 회차를 분리하고, 예약을 session_id로 연결했다.
-- Q01~Q08은 변경 전 상태를 읽고 Q09~Q10은 실습 트랜잭션에서 실행한다.

-- [Q01] 일반 조회 · 안내할 12월 회차를 시작 순으로 4개 조회한다.
SELECT session_id, starts_at, seat_limit
FROM sessions
WHERE starts_at >= '2026-12-01 00:00' AND starts_at < '2027-01-01 00:00'
ORDER BY starts_at, session_id
LIMIT 4;
-- result:Q01:start
-- session_id|starts_at|seat_limit
-- 201|2026-12-19 10:00|6
-- 202|2026-12-19 10:00|8
-- 203|2026-12-20 14:00|4
-- 204|2026-12-22 18:30|8
-- rows=4
-- result:Q01:end

-- [Q02] 일반 조회 · 두 자리 이상인 확정 예약을 좌석 수순으로 3개 조회한다.
SELECT booking_id, session_id, seat_count
FROM bookings
WHERE booking_state = 'confirmed' AND seat_count >= 2
ORDER BY seat_count DESC, booking_id
LIMIT 3;
-- result:Q02:start
-- booking_id|session_id|seat_count
-- 311|206|4
-- 305|202|3
-- 301|201|2
-- rows=3
-- result:Q02:end

-- [Q03] INNER JOIN · 회차별 확정·대기 예약을 참가 명단에 표시한다.
SELECT s.session_id, b.booking_id, b.booking_state
FROM sessions AS s
INNER JOIN bookings AS b
    ON b.session_id = s.session_id AND b.booking_state IN ('confirmed', 'pending')
ORDER BY s.session_id, b.booking_id;
-- result:Q03:start
-- session_id|booking_id|booking_state
-- 201|301|confirmed
-- 201|302|confirmed
-- 201|303|pending
-- 202|304|confirmed
-- 202|305|confirmed
-- 203|307|confirmed
-- 204|308|confirmed
-- 204|309|pending
-- 205|310|confirmed
-- 206|311|confirmed
-- 206|312|confirmed
-- 207|313|confirmed
-- 208|314|confirmed
-- 209|315|confirmed
-- 209|316|pending
-- 210|317|confirmed
-- rows=16
-- result:Q03:end

-- [Q04] INNER JOIN · 12월에 편성된 강좌를 홍보할 강좌당 한 줄로 조회한다.
SELECT DISTINCT w.workshop_id, w.title
FROM workshops AS w
INNER JOIN sessions AS s ON s.workshop_id = w.workshop_id
WHERE s.starts_at >= '2026-12-01 00:00' AND s.starts_at < '2027-01-01 00:00'
ORDER BY w.workshop_id;
-- result:Q04:start
-- workshop_id|title
-- 101|손으로 빚는 컵
-- 102|실 제본 노트
-- 103|나무 트레이
-- 104|리놀륨 판화
-- 105|천연색 손수건
-- 106|유약 색 견본
-- 107|가죽 카드 지갑
-- rows=7
-- result:Q04:end

-- [Q05] LEFT JOIN · Q03 조건에서 유효 예약이 없는 회차까지 조회한다.
SELECT s.session_id, b.booking_id, b.booking_state
FROM sessions AS s
LEFT JOIN bookings AS b
    ON b.session_id = s.session_id AND b.booking_state IN ('confirmed', 'pending')
ORDER BY s.session_id, b.booking_id;
-- result:Q05:start
-- session_id|booking_id|booking_state
-- 201|301|confirmed
-- 201|302|confirmed
-- 201|303|pending
-- 202|304|confirmed
-- 202|305|confirmed
-- 203|307|confirmed
-- 204|308|confirmed
-- 204|309|pending
-- 205|310|confirmed
-- 206|311|confirmed
-- 206|312|confirmed
-- 207|313|confirmed
-- 208|314|confirmed
-- 209|315|confirmed
-- 209|316|pending
-- 210|317|confirmed
-- 211|NULL|NULL
-- 212|NULL|NULL
-- rows=18
-- result:Q05:end

-- [Q06] 집계 · 회차별 확정 건수와 좌석 수를 세고 잔여 좌석을 구한다.
-- JOIN을 사용하며 집계 쿼리 1개로 센다.
SELECT s.session_id,
       COUNT(b.booking_id) AS confirmed_bookings,
       COALESCE(SUM(b.seat_count), 0) AS confirmed_seats,
       s.seat_limit - COALESCE(SUM(b.seat_count), 0) AS seats_left
FROM sessions AS s
LEFT JOIN bookings AS b
    ON b.session_id = s.session_id AND b.booking_state = 'confirmed'
GROUP BY s.session_id, s.seat_limit
ORDER BY s.session_id;
-- result:Q06:start
-- session_id|confirmed_bookings|confirmed_seats|seats_left
-- 201|2|3|3
-- 202|2|4|4
-- 203|1|2|2
-- 204|1|2|6
-- 205|1|1|5
-- 206|2|6|4
-- 207|1|2|3
-- 208|1|1|5
-- 209|1|2|8
-- 210|1|1|3
-- 211|0|0|8
-- 212|0|0|12
-- rows=12
-- result:Q06:end

-- [Q07] 집계 · 예약 당시 단가로 강좌별 확정 예약의 예상 매출을 구한다.
-- JOIN을 사용하며 집계 쿼리 1개로 센다.
SELECT w.workshop_id, w.title,
       SUM(b.seat_count * b.unit_fee_krw) AS confirmed_revenue_krw
FROM bookings AS b
INNER JOIN sessions AS s ON s.session_id = b.session_id
INNER JOIN workshops AS w ON w.workshop_id = s.workshop_id
WHERE b.booking_state = 'confirmed'
GROUP BY w.workshop_id, w.title
ORDER BY confirmed_revenue_krw DESC, w.workshop_id;
-- result:Q07:start
-- workshop_id|title|confirmed_revenue_krw
-- 105|천연색 손수건|162000
-- 101|손으로 빚는 컵|156000
-- 103|나무 트레이|84000
-- 102|실 제본 노트|76000
-- 106|유약 색 견본|60000
-- 108|유리구슬 목걸이|48000
-- 109|은실 반지|48000
-- 107|가죽 카드 지갑|36000
-- 104|리놀륨 판화|26000
-- rows=9
-- result:Q07:end

-- [Q08] 서브쿼리 · 전체 평균보다 정원이 큰 회차를 찾는다.
SELECT session_id, seat_limit
FROM sessions
WHERE seat_limit > (SELECT AVG(seat_limit) FROM sessions)
ORDER BY seat_limit DESC, session_id;
-- result:Q08:start
-- session_id|seat_limit
-- 212|12
-- 206|10
-- 209|10
-- 202|8
-- 204|8
-- 211|8
-- rows=6
-- result:Q08:end

-- [Q09] UPDATE · Q06의 잔여 좌석을 확인한 대기 예약 316을 확정한다.
-- RETURNING은 SQLite 3.35+에서 실제 변경 행을 돌려준다.
UPDATE bookings
SET booking_state = 'confirmed'
WHERE booking_id = 316 AND booking_state = 'pending'
RETURNING booking_id, session_id, seat_count, booking_state;
-- result:Q09:start
-- booking_id|session_id|seat_count|booking_state
-- 316|209|2|confirmed
-- rows=1
-- result:Q09:end

-- [Q10] DELETE · 실습용 취소 예약 318을 삭제한다.
-- RETURNING은 삭제 직전의 값을 돌려준다.
DELETE FROM bookings
WHERE booking_id = 318 AND booking_state = 'cancelled'
RETURNING booking_id, session_id, booking_state;
-- result:Q10:start
-- booking_id|session_id|booking_state
-- 318|211|cancelled
-- rows=1
-- result:Q10:end
