# 데이터 변경과 제약조건 관찰

Windows의 Python 3.12.14와 SQLite 3.53.1에서 실행했습니다. 실습은 매번 빈 SQLite DB에서 출발합니다.

```sh
python -X utf8 run_lab.py observations
```

## SQLite 선택과 샘플 데이터

별도 서버 없이 한 파일에 스키마와 값을 저장할 수 있고 Python 표준 라이브러리에서도 같은 SQL을 실행할 수 있어 SQLite를 선택했습니다. [SQLite 셸 안내](https://www.sqlite.org/cli.html)

### 컬럼 타입을 고른 이유

| 컬럼 | 타입과 이유 |
| --- | --- |
| 각 테이블의 PK와 FK | `INTEGER`로 행을 식별하고 같은 형태의 번호로 부모와 자식을 연결합니다. |
| `sessions.starts_at` | `TEXT`에 공방 현지 일시를 `YYYY-MM-DD HH:MM`으로 저장합니다. 형식을 검사해 문자열 정렬과 시간 범위 조회가 일치하게 합니다. |
| `sessions.seat_limit`, `bookings.seat_count` | `INTEGER`로 좌석을 한 석 단위로 세고, 1석 이상만 허용합니다. |
| `workshops.base_fee_krw`, `bookings.unit_fee_krw` | `INTEGER`로 원 단위를 저장해 단가와 좌석 수를 곱하고 합산합니다. |
| `learners.display_name`, `learners.contact_email`, `bookings.booking_state` | 이름과 주소, `pending` 같은 상태를 `TEXT`로 기록합니다. 이메일의 유일성과 예약 상태의 허용값은 제약으로 확인합니다. |

### SQLite 구문과 이식 시 차이

- `PRAGMA foreign_keys = ON`은 SQLite에서 실습 연결의 참조 검사를 활성화합니다. [SQLite 외래 키 설정](https://www.sqlite.org/foreignkeys.html#fk_enable)
- `STRICT`는 선언된 컬럼 타입으로 변환할 수 없는 입력을 거부합니다. [SQLite STRICT 테이블](https://www.sqlite.org/stricttables.html)
- `strftime()`으로 `TEXT` 일시의 형식을 검사합니다. PostgreSQL로 옮길 때는 `timestamp without time zone`으로 공방 현지 일시를 저장할 수 있습니다. [SQLite 날짜 함수](https://www.sqlite.org/lang_datefunc.html) · [PostgreSQL 날짜·시간 타입](https://www.postgresql.org/docs/current/datatype-datetime.html)
- 이 실습의 `RETURNING`은 Q09·Q10에서 바뀐 행을 확인하고, SQLite의 `EXPLAIN QUERY PLAN`은 보너스의 인덱스 전후 계획을 확인합니다. [쿼리](queries.sql) · [인덱스 실험](bonuses.md#인덱스-전후-비교)

[샘플 데이터](sample_data.sql)를 실행한 직후 얻은 행 수입니다.

<!-- result:row-counts:start -->

```text
table_name|row_count
learners|10
workshops|10
sessions|12
bookings|18
rows=4
```

<!-- result:row-counts:end -->

## 이메일 갱신 이상 재현

같은 회원의 예약 301·304·308에 이메일을 반복해 넣고, 304행만 고친 다음, 회원과 예약으로 나눠 같은 변경을 재현했습니다. [실험용 SQL](run_lab.py)

### 한 표에 넣은 최초 상태

예약마다 `member01@example.invalid`이 반복됩니다.

<!-- result:flat-before:start -->

```text
booking_id|session_id|contact_email
301|201|member01@example.invalid
304|202|member01@example.invalid
308|204|member01@example.invalid
rows=3
```

<!-- result:flat-before:end -->

### 한 행만 수정한 상태

`booking_id = 304`만 수정하자 같은 회원의 예약에 주소 두 개가 남았습니다. 예약별로 연락처를 읽으면 301·308의 안내 메일을 이전 주소로 보낼 수 있습니다.

<!-- result:flat-after:start -->

```text
booking_id|session_id|contact_email
301|201|member01@example.invalid
304|202|updated01@example.invalid
308|204|member01@example.invalid
rows=3
```

<!-- result:flat-after:end -->

### 회원과 예약을 두 표로 나눈 뒤

처음 이메일을 회원 테이블에 한 번 저장하고 예약은 `learner_id`로 연결했습니다. 같은 주소 변경에서 한 표는 예약 3건 중 1건만 새 주소를 보였고, 분리한 두 표는 회원 행 하나를 수정해 3건 모두 새 주소를 보였습니다.

<!-- result:normalized-after:start -->

```text
booking_id|session_id|contact_email
301|201|updated01@example.invalid
304|202|updated01@example.invalid
308|204|updated01@example.invalid
rows=3
```

<!-- result:normalized-after:end -->

## 제약조건이 막은 입력

사용한 빌드의 새 연결은 `foreign_keys=0`으로 시작했습니다. 같은 연결에서 `schema.sql`의 첫 번째 명령을 적용해 `1`을 확인한 뒤, 제출 스키마에 오류 입력을 각각 시도했습니다. 외래 키는 테이블을 만들 때 선언합니다. [SQLite 외래 키 활성화](https://www.sqlite.org/foreignkeys.html#fk_enable)

<!-- result:foreign-keys:start -->

```text
foreign_keys before=0
foreign_keys after=1
```

<!-- result:foreign-keys:end -->

각 블록의 첫 줄은 시도한 `INSERT`, 둘째 줄은 SQLite가 돌려준 오류 메시지 원문입니다. 기본 키는 같은 테이블에서 행 식별자가 겹치는 것을 막고, 외래 키는 다른 테이블에 연결 대상이 없는 참조를 막습니다. 기본 키 오류와 이메일 중복 오류는 `learners.learner_id`와 `learners.contact_email`로 구분합니다.

### 기본 키

새 회원에 `learner_id=1`을 넣어 이미 발급된 번호가 중복 등록되는지 확인합니다.

<!-- result:PRIMARY KEY:start -->

```text
INSERT INTO learners VALUES (1, '시험 회원', 'pk-probe@example.invalid');
UNIQUE constraint failed: learners.learner_id
```

<!-- result:PRIMARY KEY:end -->

### 외래 키

회원 999로 회차 201을 예약해 존재하지 않는 회원을 참조하는 행이 거부되는지 확인합니다.

<!-- result:FOREIGN KEY:start -->

```text
INSERT INTO bookings VALUES (390, 999, 201, 1, 32000, 'pending');
FOREIGN KEY constraint failed
```

<!-- result:FOREIGN KEY:end -->

### NOT NULL

표시 이름에 `NULL`을 넣어 참가 명단의 필수 정보가 빠진 회원 등록이 거부되는지 확인합니다. 공백뿐인 이름은 `CHECK`가 검사합니다.

<!-- result:NOT NULL:start -->

```text
INSERT INTO learners VALUES (91, NULL, 'required-probe@example.invalid');
NOT NULL constraint failed: learners.display_name
```

<!-- result:NOT NULL:end -->

### UNIQUE

새 회원 번호에 이미 등록된 이메일을 넣어 같은 연락처가 중복 등록되는지 확인합니다.

<!-- result:UNIQUE:start -->

```text
INSERT INTO learners VALUES (92, '시험 회원', 'member01@example.invalid');
UNIQUE constraint failed: learners.contact_email
```

<!-- result:UNIQUE:end -->

### 가장 중요하게 고른 제약은 외래 키

네 제약 중 **외래 키(FK)**를 이 설계의 핵심으로 골랐습니다. 예약은 실제 회원과 회차가 모두 있어야 안내와 좌석 배정에 사용할 수 있습니다. 실험에서 회원 999의 대기 예약이 들어갔다면 회차 201의 대기 명단에 연락할 회원이 없는 예약이 생깁니다. 외래 키가 등록을 즉시 거부하고, `ON DELETE RESTRICT`는 기존 예약이 참조하는 회원과 회차의 삭제도 막습니다. [예약 테이블의 외래 키](schema.sql#L33-L41)
