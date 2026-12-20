"""사이트 공통 틀: 머리말, 왼쪽 메뉴, 꼬리말, 사이트맵.

update_site.py(매크로)와 build_site.py(랜딩·종목·유료 전용)가 함께 쓴다.
메뉴 항목을 늘릴 때는 MACRO_ITEMS / MEMBER_ITEMS / stocks.json 만 고친다.
"""
from __future__ import annotations

import hashlib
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
# 선으로 그린 아이콘 (24x24)
ICONS = {
    "home": "M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z",
    "macro": "M3 17l5-6 4 3 8-9M15 5h5v5",
    "stocks": "M7 4v3m0 8v5M5 7h4v8H5zM17 3v4m0 6v6M15 7h4v6h-4z",
    "guide": "M12 3l2.6 5.6 6 .7-4.4 4.2 1.1 6L12 16.600l-5.300 2.900 1.100-6L3.400 9.300l6-.7z",
    "today": "M4 12h3l3-7 4 14 3-7h3",
    "alerts": "M6 16V11a6 6 0 0 1 12 0v5l1.500 2h-15zM10 20.500h4",
    "sun": "M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8zM12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M5.300 18.700l1.400-1.400M17.300 6.700l1.400-1.400",
    "moon": "M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",
    "lock": "M7 11V8a5 5 0 0 1 10 0v3M5 11h14v9H5z",
}


def icon(name: str, cls: str = "i") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[name]}"/></svg>')


def load_stocks() -> dict:
    return json.loads((SITE / "tools" / "stocks.json").read_text(encoding="utf-8"))


def asset(name: str) -> str:
    """파일 주소 뒤에 내용으로 만든 짧은 표시를 붙인다. 파일을 고치면 방문자 브라우저가 새 파일을 받는다."""
    return f"/assets/{name}?v={hashlib.sha256((SITE / 'assets' / name).read_bytes()).hexdigest()[:10]}"


# 저장해 둔 화면 모드를 그리기 전에 적용한다 (기본은 다크, 늦게 적용하면 화면이 번쩍인다)
THEME = """<script>try{if(localStorage.getItem('cb-theme')==='light')document.documentElement.dataset.theme='light'}catch(e){}</script>\n"""


def css_links(*names: str) -> str:
    return THEME + "".join(f'<link rel="stylesheet" href="{asset(n)}">\n' for n in ("site.css", *names))


def head_meta(title: str, desc: str, url: str) -> str:
    """검색과 공유에 쓰는 머리말. 모든 공개 화면이 같은 틀을 쓴다."""
    t, d = html.escape(title), html.escape(desc)
    return f"""<meta name="description" content="{d}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="차트벅스">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{URL}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
{ICON_LINKS}"""


ICON_LINKS = """<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32">
<link rel="icon" href="/favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
"""


def nav_html(current: str) -> str:
    """왼쪽 메뉴. current: home, macro, stocks, 종목코드, today, alerts, m-종목코드

    유료 전용 묶음은 숨긴 채로 들어가고, member.js 가 유료 회원에게만 보여 준다.
    메뉴에 적힌 것은 화면 이름뿐이고, 내용은 서버가 등급을 확인한 뒤 보낸다.
    """
    stocks = load_stocks()["stocks"]

    def link(key: str, href: str, label: str, ico: str = "", cls: str = "") -> str:
        here = ' aria-current="page"' if key == current else ""
        return f'<a class="n-link {cls}" href="{href}"{here}>{icon(ico) if ico else ""}<span>{html.escape(label)}</span></a>'

    macro = ""
    if current == "macro":
        macro = "<ul>" + "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in MACRO_ITEMS) + "</ul>"
    free = "".join(link(s["code"], f"/stocks/{s['code']}/", s["name"], cls="n-sub") for s in stocks)
    paid = "".join(link("m-" + s["code"], f"/members/stocks/{s['code']}/", s["name"], cls="n-sub") for s in stocks)
    return f"""<nav class="cb-nav" aria-label="사이트 메뉴"><a class="cb-brand" href="/"><img src="/favicon-192.png" alt="" width="30" height="30">차트벅스</a>
<button type="button" class="cb-theme" aria-label="라이트 모드로 바꾸기">{icon("sun", "sun")}{icon("moon", "moon")}</button>
<details class="cb-menu" open><summary>메뉴</summary><div class="cb-groups">
{link("home", "/", "홈", "home")}
{link("macro", "/macro/", "매크로", "macro")}{macro}
{link("stocks", "/stocks/", "종목 분석", "stocks")}{free}
<div id="cb-guide">{link("guide", "/#membership", "유료 회원 안내", "guide")}</div>
<div id="cb-paid" hidden><p class="n-head">유료 전용</p>
{link("today", "/members/", "오늘의 상태", "today")}{paid}
{link("alerts", "/members/alerts/", "알림 기록", "alerts")}</div>
<div id="cb-me" hidden></div>
</div></details></nav>
<script src="{asset('site.js')}" defer></script>
<script src="{asset('member.js')}" defer></script>
"""


def write_sitemap(macro_asof: str) -> None:
    """유료 전용 화면은 검색에 나올 필요가 없어 넣지 않는다."""
    data = load_stocks()
    rows = [("", data["asof"], "monthly"), ("macro/", macro_asof, "weekly"), ("stocks/", data["asof"], "monthly")]
    rows += [(f"stocks/{s['code']}/", data["asof"], "monthly") for s in data["stocks"]]
    body = "".join(
        f"  <url><loc>{URL}{p}</loc><lastmod>{d}</lastmod><changefreq>{f}</changefreq></url>\n" for p, d, f in rows)
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body + "</urlset>\n", encoding="utf-8", newline="\n")
