# 공방 수업 예약 장부

공방 운영자가 날짜별 수업, 좌석, 대기 예약, 강좌별 예상 매출을 확인하는 SQLite 실습입니다. 회원과 예약을 분리했을 때 이메일 변경 결과가 어떻게 달라지는지 같은 데이터로 확인합니다.

**테이블 4개 · 1:N 관계 3개 · 가상 데이터 50행 · 업무 SQL 10개**

<!-- codyssey:toc:start -->
[실행 방법](#실행-방법) · [ERD와 설계](#erd와-설계) · [업무 질문과 결과](#업무-질문과-결과) · [보너스 과제](#보너스-과제) · [테스트](#테스트)
<!-- codyssey:toc:end -->

## 실행 방법

SQLite 3.37 이상을 사용합니다. 아래 명령은 Python 표준 라이브러리의 `sqlite3`로 새 실습 DB에 `schema.sql`, `sample_data.sql`, 선택한 실습을 순서대로 실행합니다.

```sh
python -X utf8 run_lab.py queries
python -X utf8 run_lab.py observations
python -X utf8 run_lab.py bonuses
```

실습마다 같은 샘플에서 시작합니다. `queries`는 Q09·Q10의 변경 행을 반환한 뒤 트랜잭션을 되돌립니다. 출력의 `NULL`은 SQL의 빈 참조 값이며 `rows=N`은 행 수입니다. [SQL과 결과 주석](queries.sql) · [출력 원문](results.md)

<details>
<summary>SQLite 셸에서 파일로 열기</summary>

프로젝트 폴더에서 새 이름으로 `sqlite3 workshop.db`를 실행하고 아래 명령을 입력합니다. `schema.sql`과 `sample_data.sql`은 파일에 반영되고, 조회 및 수정·삭제 실습만 `ROLLBACK`으로 되돌립니다. [SQLite 공식 셸 안내](https://www.sqlite.org/cli.html)

```text
.bail on
.headers on
.mode column
.read schema.sql
.read sample_data.sql
BEGIN;
.read queries.sql
ROLLBACK;
.quit
```

</details>

## ERD와 설계

![공방 예약 ERD. 강좌에서 회차로, 회원과 회차에서 각각 예약으로 일대다 관계가 연결됩니다.](erd.svg)

| 테이블 | 저장하는 정보 | 샘플 행 |
| --- | --- | ---: |
| `learners` | 회원과 유일한 연락 이메일 | 10 |
| `workshops` | 강좌 제목, 분야, 기준 수강료 | 10 |
| `sessions` | 강좌별 일시와 정원 | 12 |
| `bookings` | 신청 회원, 회차, 좌석 수, 예약 당시 단가와 상태 | 18 |

회원 1은 예약 301·304·308로, 강좌 101은 회차 201·204로 연결됩니다. 회차 212와 회원 10에는 예약이 없고 강좌 110에는 편성된 회차가 없습니다. 각각의 외래 키와 재현 가능한 데이터를 스크립트에서 확인할 수 있습니다. [ERD 원본](erd.svg) · [스키마](schema.sql) · [샘플 데이터](sample_data.sql)

이메일은 회원 행에서 한 번만 관리합니다. 기준 수강료와 실제 예약 단가는 서로 다른 업무 값으로 저장합니다. 강좌 101의 기준 수강료는 32,000원이고, 예약 301은 좌석당 30,000원으로 기록되어 예상 매출 집계에 그 단가를 사용합니다. 시간은 공방의 현지 일시로 저장하며, 정원과 확정 좌석의 합계는 Q06에서 확인합니다. [설계와 제약조건 관찰 기록](observations.md)

## 업무 질문과 결과

| 쿼리 | 운영자가 확인하는 것 |
| --- | --- |
| Q01–Q02 일반 조회 | 빠른 12월 회차 4개와 좌석을 여러 개 잡은 확정 예약 3건 |
| Q03–Q05 조인 | 유효 예약 명단, 12월에 실제 편성한 강좌, 추가 모집이 필요한 회차 |
| Q06–Q07 집계 | 회차별 남은 좌석과 강좌별 확정 예약 매출 전망 |
| Q08 서브쿼리 | 평균 정원보다 큰 회차 |
| Q09–Q10 수정·삭제 | 대기 예약 316 확정과 실습용 취소 예약 318 삭제 |

같은 회차와 예약을 조인했을 때 `INNER JOIN`은 16행, `LEFT JOIN`은 18행이었습니다. 취소 건만 있는 211번과 예약이 한 건도 없는 212번이 `LEFT JOIN`에 남았습니다. [10개 쿼리의 실행 결과](results.md)

## 보너스 과제

| 과제 | 확인한 결과 |
| --- | --- |
| `G-001` 인덱스 전후 비교 | 같은 Q02에서 `bookings.seat_count` 인덱스 적용 후 전체 스캔이 인덱스 탐색으로 바뀌었습니다. 반환한 3행은 같았습니다. [두 실행 계획](bonuses.md#인덱스-전후-비교) |
| `G-002` 조인과 서브쿼리 비교 | Q04를 `INNER JOIN`과 `EXISTS`로 실행한 결과, 12월 편성 강좌 7행이 같은 순서로 나왔습니다. [두 SQL과 결과](bonuses.md#조인과-서브쿼리-비교) |

## 테스트

```sh
python -X utf8 -m unittest discover -s tests -v
```

ERD·스키마의 열, 샘플 외래 키, 네 제약 위반, 쿼리 결과 및 보너스 실험을 검사합니다. [테스트 코드](tests/test_lab.py)
