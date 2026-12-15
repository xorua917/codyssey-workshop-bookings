-- Synthetic contacts use the reserved example.invalid domain.
-- SQLite: enable foreign key checks even in a new client connection.
PRAGMA foreign_keys = ON;

BEGIN;

INSERT INTO learners (learner_id, display_name, contact_email) VALUES
    (1,  '회원 01', 'member01@example.invalid'),
    (2,  '회원 02', 'member02@example.invalid'),
    (3,  '회원 03', 'member03@example.invalid'),
    (4,  '회원 04', 'member04@example.invalid'),
    (5,  '회원 05', 'member05@example.invalid'),
    (6,  '회원 06', 'member06@example.invalid'),
    (7,  '회원 07', 'member07@example.invalid'),
    (8,  '회원 08', 'member08@example.invalid'),
    (9,  '회원 09', 'member09@example.invalid'),
    (10, '회원 10', 'member10@example.invalid');

INSERT INTO workshops (workshop_id, workshop_code, title, category, base_fee_krw) VALUES
    (101, 'CLAY', '손으로 빚는 컵', '도예', 32000),
    (102, 'BOOK', '실 제본 노트', '종이', 19000),
    (103, 'WOOD', '나무 트레이', '목공', 42000),
    (104, 'INK',  '리놀륨 판화', '인쇄', 26000),
    (105, 'DYE',  '천연색 손수건', '섬유', 27000),
    (106, 'GLAZ', '유약 색 견본', '도예', 30000),
    (107, 'LEAT', '가죽 카드 지갑', '가죽', 36000),
    (108, 'BEAD', '유리구슬 목걸이', '공예', 24000),
    (109, 'METL', '은실 반지', '금속', 48000),
    (110, 'LAMP', '종이 조명', '종이', 25000);

INSERT INTO sessions (session_id, workshop_id, starts_at, seat_limit) VALUES
    (201, 101, '2026-12-19 10:00',  6),
    (202, 102, '2026-12-19 10:00',  8),
    (203, 103, '2026-12-20 14:00',  4),
    (204, 101, '2026-12-22 18:30',  8),
    (205, 104, '2026-12-23 14:00',  6),
    (206, 105, '2026-12-26 10:00', 10),
    (207, 106, '2026-12-27 11:00',  5),
    (208, 107, '2026-12-30 18:30',  6),
    (209, 108, '2027-01-02 13:00', 10),
    (210, 109, '2027-01-03 10:00',  4),
    (211, 102, '2027-01-06 18:30',  8),
    (212, 105, '2027-01-09 14:00', 12);

INSERT INTO bookings (booking_id, learner_id, session_id, seat_count, unit_fee_krw, booking_state) VALUES
    (301, 1, 201, 2, 30000, 'confirmed'),
    (302, 2, 201, 1, 32000, 'confirmed'),
    (303, 3, 201, 1, 32000, 'pending'),
    (304, 1, 202, 1, 19000, 'confirmed'),
    (305, 4, 202, 3, 19000, 'confirmed'),
    (306, 5, 202, 1, 19000, 'cancelled'),
    (307, 6, 203, 2, 42000, 'confirmed'),
    (308, 1, 204, 2, 32000, 'confirmed'),
    (309, 7, 204, 1, 32000, 'pending'),
    (310, 8, 205, 1, 26000, 'confirmed'),
    (311, 4, 206, 4, 27000, 'confirmed'),
    (312, 9, 206, 2, 27000, 'confirmed'),
    (313, 3, 207, 2, 30000, 'confirmed'),
    (314, 5, 208, 1, 36000, 'confirmed'),
    (315, 9, 209, 2, 24000, 'confirmed'),
    (316, 2, 209, 2, 24000, 'pending'),
    (317, 6, 210, 1, 48000, 'confirmed'),
    (318, 7, 211, 1, 19000, 'cancelled');

COMMIT;
