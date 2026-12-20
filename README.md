# chartbugs-web

https://chartbugs.com 의 정적 사이트입니다. GitHub Pages(main 브랜치, 루트)로 서빙합니다.

- 무료·비상업 공개 페이지입니다. 투자 권유나 종목 추천이 아닙니다.
- `index.html`: 랜딩 (소개, 회원 등급, 유료 메뉴 설명)
- `stocks/`: 종목 목록과 종목 화면
- `members/`: 유료 전용 화면의 빈 틀. 내용은 회원 서버가 등급을 확인한 뒤 보냅니다
- 위 화면은 모두 `python tools/build_site.py`가 만듭니다 (글은 `tools/stocks.json`)
- `stocks/<종목코드>/chart.json`: 공개용 캔들 차트 자료(비회원 사례만). 회원용 사례와 현재 상태는 이 저장소에 넣지 않습니다. 엔진 저장소의 `scripts/export_web_charts.py`가 만들고, 그다음 `build_site.py`를 실행합니다
- `macro/`: 한·미 금리와 주가지수 대시보드 (`tools/update_site.py`)
- `assets/`, `tools/site_shell.py`: 공통 모양과 왼쪽 메뉴. 글꼴은 Pretendard(`assets/fonts/LICENSE.txt`)
- 화면 모드: 다크가 기본, 메뉴 위 버튼으로 라이트 선택(브라우저에 저장). 색은 `assets/site.css` 맨 위 변수, 매크로 지표 색은 `assets/macro.css`에서만 고친다
- `macro_kr_us_2000.csv`: 대시보드 시계열 (`series,date,value`)

## 갱신

대시보드는 별도 도구(`macro-kr-us-dashboard`)로 만듭니다.

```
python scripts/refresh_data.py --as-of YYYY-MM-DD --out output/refresh/normalized.csv
python scripts/build_dashboard.py --out-dir output --csv output/refresh/normalized.csv --as-of YYYY-MM-DD
python tools/update_site.py --src <macro-kr-us-dashboard>/output
```

그다음 커밋하고 푸시하면 몇 분 안에 반영됩니다.

종목을 추가하거나 `assets/`를 고치면 모든 화면이 바뀌므로 `build_site.py`와 `update_site.py`를 둘 다 실행합니다.
이 저장소는 공개입니다. 포착의 설정값과 조건 조합은 올리지 않습니다.
