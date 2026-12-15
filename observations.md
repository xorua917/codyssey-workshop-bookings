# 데이터 변경과 제약조건 관찰

Windows의 Python 3.12.14와 SQLite 3.53.1에서 실행했습니다. 실습은 매번 빈 SQLite DB에서 출발합니다.

```sh
python -X utf8 run_lab.py observations
```

## SQLite 선택과 샘플 데이터

별도 서버 없이 한 파일에 스키마와 값을 저장할 수 있고 Python 표준 라이브러리에서도 같은 SQL을 실행할 수 있어 SQLite를 선택했습니다. [SQLite 셸 안내](https://www.sqlite.org/cli.html)

`INTEGER`로 기본 키, 좌석 수, 원화 단가를 표현했습니다. `TEXT` 일시는 `YYYY-MM-DD HH:MM` 형식으로 정렬과 범위 비교에 사용합니다. SQLite의 `STRICT`와 `strftime()`으로 저장 타입과 일시 형식을 확인하고, `PRAGMA foreign_keys`로 연결마다 외래 키를 활성화합니다. `RETURNING`은 수정·삭제된 행을 확인하는 데, `EXPLAIN QUERY PLAN`은 인덱스 실험에 사용합니다. 해당 문장이 있는 SQL 파일과 실행 도구에 용도를 적었습니다. [테이블 정의](https://www.sqlite.org/lang_createtable.html) · [외래 키 설정](https://www.sqlite.org/foreignkeys.html)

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

`booking_id = 304`에서만 `contact_email`을 변경했습니다. 같은 회원의 예약에 예전 주소와 새 주소가 섞였습니다.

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

최초 이메일을 회원 테이블로 옮기고, 두 번째 테이블에는 예약과 `learner_id`를 넣어 동일한 시작 데이터를 구성했습니다. `learner_id = 1`인 회원 행 하나를 갱신한 뒤 조인하니 세 예약 모두 새 주소로 조회됐습니다. 예약 행에는 회원 번호만 사용합니다.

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

각 블록의 첫 줄은 시도한 `INSERT`이고, 둘째 줄은 SQLite가 돌려준 오류 메시지 원문입니다. 기본 키 오류도 `UNIQUE constraint failed`로 시작하므로 뒤의 열 이름으로 비키 열의 중복과 구분합니다.

### 기본 키

이미 사용 중인 `learner_id=1`을 새 회원에 부여하려는 시도입니다. 회원 번호가 가리키는 행을 하나로 유지합니다.

<!-- result:PRIMARY KEY:start -->

```text
INSERT INTO learners VALUES (1, '시험 회원', 'pk-probe@example.invalid');
UNIQUE constraint failed: learners.learner_id
```

<!-- result:PRIMARY KEY:end -->

### 외래 키

존재하지 않는 회원 번호 `999`로 예약을 추가하려는 시도입니다. 회원 정보와 연결할 수 없는 예약을 방지합니다.

<!-- result:FOREIGN KEY:start -->

```text
INSERT INTO bookings VALUES (390, 999, 201, 1, 32000, 'pending');
FOREIGN KEY constraint failed
```

<!-- result:FOREIGN KEY:end -->

### NOT NULL

표시 이름이 `NULL`인 회원 등록을 거부했습니다. 운영자가 이름 필드 없이 참가 명단을 받는 일을 방지합니다. 공백뿐인 이름은 별도의 `CHECK`에서 검사합니다.

<!-- result:NOT NULL:start -->

```text
INSERT INTO learners VALUES (91, NULL, 'required-probe@example.invalid');
NOT NULL constraint failed: learners.display_name
```

<!-- result:NOT NULL:end -->

### UNIQUE

다른 회원 번호에 이미 등록된 이메일을 넣으려는 시도입니다. 운영자가 같은 연락 식별자로 두 회원을 등록하는 일을 방지합니다.

<!-- result:UNIQUE:start -->

```text
INSERT INTO learners VALUES (92, '시험 회원', 'member01@example.invalid');
UNIQUE constraint failed: learners.contact_email
```

<!-- result:UNIQUE:end -->
