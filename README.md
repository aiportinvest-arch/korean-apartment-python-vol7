# 내 아파트 결정, 가정을 넣고 증거를 비교하라 — 파이썬 코드판 7권의 코드

지은이 Jason Lee. 책에 실린 실험 스크립트와 실행 결과를 장별로 모은 저장소입니다. 책이 따라가는 사이트는 https://aipropertyinvesting.com/ko/ 입니다.

## 구성

| 폴더 | 장 | 스크립트 | 실행 결과 |
|---|---|---|---|
| `ch01/` | 1장 이 책의 질문과 사이트 지도 | ch01_check.py, ch01_try.py | out/ |
| `ch02/` | 2장 시장 숫자 읽기: 지수·중위가·전세가율·미분양 | ch02_check.py, ch02_js.mjs, ch02_try.py | out/ |
| `ch03/` | 3장 금리와 대출 한도: 기준금리·LTV·DSR·스트레스 금리 | ch03_check.py, ch03_js.mjs, ch03_try.py | out/ |
| `ch04/` | 4장 매매: 사서 N년 보유하면 | ch04_check.py, ch04_try.py, ch04_try_b.py | out/ |
| `ch05/` | 5장 전월세: 전세냐 월세냐, 보증금은 안전한가 | ch05_check.py, ch05_try.py | out/ |
| `ch06/` | 6장 갭투자: 최악부터 본다 | ch06_check.py, ch06_try.py, ch06_try_b.py | out/ |
| `ch07/` | 7장 분양(청약): 가점과 자금 곡선 | ch07_check.py, ch07_try.py, ch07_try_b.py | out/ |
| `ch08/` | 8장 경매: 얼마까지 입찰하면 남는가 | ch08_check.py, ch08_try.py, ch08_try_b.py | out/ |
| `ch09/` | 9장 공매(온비드): 경매와 무엇이 다른가 | ch09_check.py, ch09_try.py, ch09_try_b.py | out/ |
| `ch10/` | 10장 재건축·재개발: 기간이 수익을 바꾼다 | ch10_check.py, ch10_try.py, ch10_try_b.py | out/ |
| `ch11/` | 11장 세금·자금 계획: 사고, 갖고, 파는 비용 | ch11_check.py, ch11_try.py, ch11_try_b.py | out/ |
| `ch12/` | 12장 미국판 나란히 보기: 같은 틀, 다른 규칙 | ch12_check.py, ch12_try.py, ch12_try_b.py | out/ |
| `ch13/` | 13장 맺음: 이 책과 사이트의 한계 | ch13_check.py, ch13_try.py, ch13_try_b.py | out/ |
| `ch14/` | 14장 시작 화면과 공통 요소 (M-1) | ch14_check.py, ch14_try.py | out/ |
| `ch15/` | 15장 시장 화면 (1): 시장 지도·시장 보드·지역 시장 (M-2~4) | ch15_check.py, ch15_try.py | out/ |
| `ch16/` | 16장 시장 화면 (2): 서울·경기 아파트 (M-5~8) | ch16_check.py, ch16_try.py | out/ |
| `ch17/` | 17장 판단 화면: 매매·대출·DSR·전월세·세금·비용 (M-9~12) | ch17_check.py, ch17_try.py, ch17_try_b.py | out/ |
| `ch18/` | 18장 투자 화면: 갭투자·경매·공매·분양·청약·재건축 (M-13~17) | ch18_check.py, ch18_try.py, ch18_try_b.py | out/ |
| `ch19/` | 19장 근거 화면: 자료·갱신·방법·한계·면책 (M-18~20) | ch19_check.py, ch19_try.py, ch19_try_b.py | out/ |
| `ch20/` | 20장 미국판 화면 (1): 시작·지역·구매력·BRRRR·매수 vs 임대·보유 비용 (M-21~27) | ch20_check.py, ch20_try.py, ch20_try_b.py | out/ |
| `ch21/` | 21장 미국판 화면 (2): 압류·세금유치·하우스 해킹·시장 보드·시장 지도·모기지·신축·금리 민감도 (M-28~34) | ch21_check.py, ch21_try.py, ch21_try_b.py | out/ |
| `ch22/` | 22장 미국판 화면 (3): 리파이낸스·리츠 vs 직접 보유·임대 분석·주·광역권 비교·근거 화면 (M-35~41) | ch22_check.py, ch22_try.py, ch22_try_b.py | out/ |

## 실행

환경: Python 3.10 이상(저자 환경 3.13.9). 표준 라이브러리만 씁니다. `requirements.txt` 에 추가로 설치할 것은 없습니다.

```
python -B ch04/ch04_try.py
```

- `chNN_try.py`, `chNN_try_b.py` 는 이 저장소만으로 돕니다. 입력은 설명용 가정이고, 사이트의 계산을 파이썬으로 다시 쓴 것입니다. 네트워크를 쓰지 않습니다.
- `chNN_check.py` 는 사이트의 자바스크립트 엔진을 node(v24에서 확인)로 돌려 파이썬 값과 맞춥니다. 사이트 소스는 이 저장소에 들어 있지 않습니다. 소스가 있으면 엔진 폴더를 환경 변수 `AIPORT_ENGINE` 으로, 일부 스크립트는 사이트 폴더를 `AIPORT_SITE` 로도 알려 주어야 돕니다(스크립트별 값은 책 부록 2절). 환경 변수가 없으면 안내 한 줄을 찍고 종료 코드 0으로 끝납니다. 그때는 `out/` 의 출력을 읽으십시오.
- `out/` 의 파일은 저자의 환경에서 실제로 돌려 얻은 출력입니다.
- 엔진을 불러오는 스크립트는 `PYTHONDONTWRITEBYTECODE=1` 을 주고 `python -B` 로 돌리십시오.
- 연구·교육용 계산이며 투자나 대출을 권하는 글이 아닙니다.

라이선스: MIT (LICENSE).
