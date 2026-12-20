"""사이트 공통 틀: 사이드 메뉴, 사이트맵.

update_site.py(매크로)와 build_stocks.py(종목)가 함께 쓴다.
메뉴 항목을 늘릴 때는 MACRO_ITEMS / STOCK_ITEMS / stocks.json 만 고친다.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
URL = "https://chartbugs.com/"

# 매크로 화면 안의 이동 위치 (대시보드 템플릿에 이미 있는 id)
MACRO_ITEMS = [
    ("overlay-chart", "금리·지수 비교"),
    ("rate-chart", "금리"),
    ("index-chart", "주가지수"),
    ("correlation-section", "상관계수"),
    ("combined-data", "통합 표"),
]
# 종목 화면 안의 이동 위치 (build_stocks.py 가 만드는 id)
STOCK_ITEMS = [
    ("summary", "결론"),
    ("chart", "캔들 차트"),
    ("volume", "거래량"),
    ("breakout", "매석봉"),
    ("ranking", "기법별 평가"),
    ("method", "검토 방법"),
]


def load_stocks() -> dict:
    return json.loads((SITE / "tools" / "stocks.json").read_text(encoding="utf-8"))


def nav_html(current: str) -> str:
    """사이드 메뉴. current 는 'macro' 또는 종목코드. 지금 보는 묶음만 펼친다."""
    groups = [("macro", "매크로", "/", MACRO_ITEMS)]
    groups += [(s["code"], s["name"], f"/stocks/{s['code']}/", STOCK_ITEMS) for s in load_stocks()["stocks"]]
    out = ['<nav class="cb-nav" aria-label="사이트 메뉴"><a class="cb-brand" href="/"><img src="/favicon-192.png" alt="" width="30" height="30">차트벅스</a>'
           '<details class="cb-menu" open><summary>메뉴</summary><div class="cb-groups">']
    for i, (key, label, href, items) in enumerate(groups):
        if i == 1:
            out.append('<p class="cb-head">종목 분석</p>')
        on = key == current
        here = ' aria-current="page"' if on else ""
        out.append(f'<div class="cb-group"><a class="cb-page" href="{href}"{here}>{html.escape(label)}</a>')
        if on:
            links = "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in items)
            out.append(f"<ul>{links}</ul>")
        out.append("</div>")
    out.append('</div></details></nav><script src="/assets/site.js" defer></script>\n')
    return "".join(out)


CSS_LINK = '<link rel="stylesheet" href="/assets/site.css">\n'


def write_sitemap(macro_asof: str) -> None:
    data = load_stocks()
    rows = [("", macro_asof, "weekly")]
    rows += [(f"stocks/{s['code']}/", data["asof"], "monthly") for s in data["stocks"]]
    body = "".join(
        f"  <url><loc>{URL}{p}</loc><lastmod>{d}</lastmod><changefreq>{f}</changefreq></url>\n" for p, d, f in rows)
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + "</urlset>\n", encoding="utf-8", newline="\n")
