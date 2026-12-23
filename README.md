# 단세 사이클링

단세사이클링 라이드 & 투어 기록 사이트입니다.

**사이트 주소:** https://danse-cycling.github.io/

## 진입점이 없는 페이지

홈에는 라이드 & 투어 글만 나열됩니다. 아래 페이지는 사이트 안에 링크가 없어 주소로 직접 들어가야 합니다.

| 페이지 | 설명 | 주소 |
|---|---|---|
| 2027 국내 자전거 대회 | 대회 일정과 접수 상태 | [/cycling-events/](https://danse-cycling.github.io/cycling-events/) |
| 기어 속도 계산기 | 기어 조합과 케이던스별 속도 계산 | [/utility/gear-speed-calculator.html](https://danse-cycling.github.io/utility/gear-speed-calculator.html) |
| Climb CAT 그래프 | 거리와 경사도로 보는 업힐 등급 | [/utility/hill_climb_category/](https://danse-cycling.github.io/utility/hill_climb_category/) |
| 단세 라이드 인포그래픽 | 라이드 기록 통계 (2023-07-04 ~ 2025-12-14) | [/utility/infographic_danse_ride.html](https://danse-cycling.github.io/utility/infographic_danse_ride.html) |

## 사이클링 뉴스

매일 뉴스: [/news/](https://danse-cycling.github.io/news/)

원본 기사와 이미지는 로컬 뉴스 폴더에서 관리하고, `python3 scripts/publish_cycling_news.py`로 공개용 `news/`에 반영합니다. 새 기사는 `YYMMDD/YYMMDD_HHMMSS-01-slug.md`처럼 날짜 폴더에 기사별 Markdown 파일로 저장하고 `# 제목`으로 시작합니다. 같은 수집의 기사는 번호순으로, 새 수집의 기사는 먼저 표시됩니다. 브리핑 파일은 새로 만들지 않습니다. 기존 브리핑은 이전 주소와 분리된 기사 페이지를 유지합니다. 발행 시 기사마다 독립 페이지가 생성됩니다. 뉴스 목록에는 최신 기사부터 날짜와 제목을 한 줄씩 표시합니다. 일일 브리핑 주소는 뉴스 목록의 해당 날짜 기사로 연결됩니다. 기존 브리핑에 한해 `##` 제목 또는 묶음 아래 `###` 제목을 기사로 분리합니다. 수집 상태·관심 브랜드 설정·디스코드 파일은 공개하지 않습니다.
