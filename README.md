# chartbugs-web

https://chartbugs.com 의 정적 사이트입니다. GitHub Pages(main 브랜치, 루트)로 서빙합니다.

- 무료·비상업 공개 페이지입니다. 투자 권유나 종목 추천이 아닙니다.
- `index.html`: 한·미 금리와 주가지수 매크로 대시보드
- `stocks/<종목코드>/`: 종목 분석 (`tools/stocks.json` → `python tools/build_stocks.py`)
- `stocks/<종목코드>/charts/`: 캔들 차트 그림. 엔진 저장소의 `scripts/export_web_charts.py`가 만들고, 그다음 `build_stocks.py`를 실행합니다
- `assets/`, `tools/site_shell.py`: 공통 사이드 메뉴
- `macro/`: `/`로 넘기는 주소
- `macro_kr_us_2000.csv`: 대시보드 시계열 (`series,date,value`)

## 갱신

대시보드는 별도 도구(`macro-kr-us-dashboard`)로 만듭니다.

```
python scripts/refresh_data.py --as-of YYYY-MM-DD --out output/refresh/normalized.csv
python scripts/build_dashboard.py --out-dir output --csv output/refresh/normalized.csv --as-of YYYY-MM-DD
python tools/update_site.py --src <macro-kr-us-dashboard>/output
```

그다음 커밋하고 푸시하면 몇 분 안에 반영됩니다.

종목을 추가하면 모든 화면의 메뉴가 바뀌므로 `build_stocks.py`와 `update_site.py`를 둘 다 실행합니다.
이 저장소는 공개입니다. 시세 숫자, 신호의 설정값, 조건 조합, 전체 신호 날짜, 세부 백테스트 숫자는 올리지 않습니다.
