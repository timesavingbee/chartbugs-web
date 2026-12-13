# chartbugs-web

https://chartbugs.com 의 정적 사이트입니다. GitHub Pages(main 브랜치, 루트)로 서빙합니다.

- 무료·비상업 공개 페이지입니다. 투자 권유나 종목 추천이 아닙니다.
- `index.html`: 한·미 금리와 주가지수 매크로 대시보드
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
