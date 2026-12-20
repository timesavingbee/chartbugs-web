"""랜딩, 종목, 유료 전용 화면을 만든다.

사용:
    python tools/build_site.py

읽는 것: tools/stocks.json(글), stocks/<종목코드>/chart.json(엔진의 export_web_charts.py 가 만든 공개 자료)
만드는 것:
    index.html                         랜딩
    stocks/index.html                  종목 목록
    stocks/<종목코드>/index.html        종목 화면 (모두에게 공개)
    members/...                        유료 전용 화면의 빈 틀

주의: 이 저장소는 공개다. 숨긴다고 화면에서 가리는 것은 소용이 없다.
      - stocks.json 에는 결론과 등급만 적는다. 포착의 설정값과 조건 조합은 적지 않는다.
      - 유료 전용 화면에는 틀만 있고, 내용은 회원 서버가 등급을 확인한 뒤 보낸다.
"""
from __future__ import annotations

import hashlib
import html
import json

from site_shell import ICON_LINKS, MACRO_ITEMS, SITE, URL, asset, css_links, head_meta, icon, load_stocks, nav_html, write_sitemap

GRADES = {"best": "가장 나음", "good": "나은 편", "none": "차이 없음", "bad": "못함"}
UP, DOWN = "var(--c-up)", "var(--c-down)"      # 색은 site.css 가 다크·라이트에 맞춰 정한다
e = html.escape


# ---------------------------------------------------------------- 공통 조각
def paras(lines: list[str]) -> str:
    return "".join(f"<p>{e(t)}</p>" for t in lines)


def btn(attrs: str, text: str) -> str:
    return f'<button type="button" {attrs}>{text}</button>'


def day_text(d: str) -> str:
    return f"{int(d[5:7])}월 {int(d[8:])}일"


def price_html(d: dict) -> str:
    """마지막 종가와 전날 대비"""
    c, p = d["c"][-1], d["c"][-2]
    cls, mark = ("k-up", "▲") if c > p else ("k-dn", "▼") if c < p else ("", "")
    return (f'<p class="price"><strong>{c:,}<small>원</small></strong> <span class="{cls}">{mark} {abs(c - p):,} ({(c / p - 1) * 100:+.2f}%)</span> '
            f'<span class="muted">{day_text(d["date"][-1])} 종가</span></p>')


def stats_html(t: dict) -> str:
    rows = (("포착", f"{t['n']}번"), ("수익이 난 비율", f"{t['win'] / t['n']:.0%}"), ("평균 결과", f"{t['avg']:+.1f}%"),
            ("손실", f"{t['n'] - t['win']}번"), ("가장 큰 손실", f"{t['worst']:+.1f}%"))
    return '<dl class="stats">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows) + "</dl>"


def spark(d: dict, n: int = 120, w: int = 260, h: int = 64) -> str:
    """최근 n거래일 종가 선"""
    v = d["c"][-n:]
    lo, hi = min(v), max(v)
    pts = " ".join(f"{i / (n - 1) * w:.1f},{h - 4 - (x - lo) / (hi - lo) * (h - 8):.1f}" for i, x in enumerate(v))
    color = UP if v[-1] >= v[0] else DOWN
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" aria-label="최근 {n}거래일 주가">'
            f'<polygon points="0,{h} {pts} {w},{h}" fill="{color}" opacity=".09"/><polyline points="{pts}" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>')


def case_svg(d: dict) -> str:
    """랜딩에 쓰는 공개 사례 캔들 그림. 비회원에게 공개하는 첫 사례만 그린다."""
    c = d["tech"]["cases"][0]
    i0, i1 = d["date"].index(c["d"]), d["date"].index(c["e"])
    a, b = i0 - 34, i1 + 6
    w, h, pb = 620, 330, 250
    bw = w / (b - a)
    lo, hi = min(d["l"][a:b]) * .995, max(d["h"][a:b]) * 1.005
    vm = max(x or 0 for x in d["v"][a:b])
    x, y = lambda i: (i - a + .5) * bw, lambda v: 34 + (hi - v) / (hi - lo) * (pb - 44)
    out = [f'<rect x="{x(i0) - bw / 2:.1f}" y="0" width="{(i1 - i0 + 1) * bw:.1f}" height="{h}" fill="var(--c-hold)"/>']
    for i in range(a, b):
        color = UP if d["c"][i] >= d["o"][i] else DOWN
        top, low = y(max(d["o"][i], d["c"][i])), y(min(d["o"][i], d["c"][i]))
        vh = (d["v"][i] or 0) / vm * 62
        hit = i == i0
        out.append(f'<path d="M{x(i):.1f} {y(d["h"][i]):.1f}V{y(d["l"][i]):.1f}" stroke="{color}"/>'
                   f'<rect x="{x(i) - bw * .34:.1f}" y="{top:.1f}" width="{bw * .68:.1f}" height="{max(1, low - top):.1f}" fill="{color}"/>'
                   f'<rect x="{x(i) - bw * .34:.1f}" y="{h - vh:.1f}" width="{bw * .68:.1f}" height="{vh:.1f}" fill="{"var(--c-hit)" if hit else color}" opacity="{1 if hit else .28}"/>')
    ty = y(d["l"][i0]) + 14
    out.append(f'<rect x="{x(i0) - 24:.1f}" y="{ty:.1f}" width="48" height="22" rx="11" fill="var(--c-hit)"/>'
               f'<text x="{x(i0):.1f}" y="{ty + 15.5:.1f}" text-anchor="middle" fill="#fff" font-size="12" font-weight="700">포착</text>')
    return f'<svg class="case" viewBox="0 0 {w} {h}" role="img" aria-label="{e(d["name"])} {c["d"]} 포착 뒤 석 달 동안의 캔들 차트">{"".join(out)}</svg>'


def read_chart(code: str) -> tuple[dict, str]:
    """공개 차트 자료와 그 주소. 자료가 바뀌면 주소도 바뀌어 예전 파일이 남지 않는다."""
    raw = (SITE / "stocks" / code / "chart.json").read_bytes()
    return json.loads(raw), f"/stocks/{code}/chart.json?v={hashlib.sha256(raw).hexdigest()[:10]}"


def document(title: str, desc: str, path: str, current: str, body: str, *, asof: str, css=(), js=(), attrs="", private=False, head="") -> str:
    """화면 하나의 전체 HTML. private 이면 검색에 나오지 않게 한다."""
    meta = f'<meta name="robots" content="noindex">\n{ICON_LINKS}' if private else head_meta(title, desc, URL + path)
    scripts = "".join(f'<script src="{asset(n)}" defer></script>\n' for n in js)
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
{head}{meta}{css_links(*css)}</head><body{attrs}>
{nav_html(current)}<main>
{body}
</main>
<footer class="cb-site-footer"><p><strong>차트벅스</strong> · 데이터 기준일 {asof}</p>
<p>과거 자료를 분석한 일반적인 정보이며 투자 권유나 종목 추천이 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p></footer>
{scripts}</body></html>
"""


# ---------------------------------------------------------------- 차트
def chart_html(code: str, name: str, src: str) -> str:
    frames = "".join(btn(f'data-tf="{k}"', t) for k, t in (("D", "일"), ("W", "주"), ("M", "월")))
    spans = "".join(btn(f'data-m="{k}"', t) for k, t in ((3, "3개월"), (6, "6개월"), (12, "1년"), (36, "3년"), (0, "전체")))
    return f"""<div id="cb-chart" data-src="{src}" data-code="{code}">
<div class="k-bar"><span class="k-set">{frames}</span><span class="k-set">{spans}</span>
<span class="k-set">{btn('class="k-out" aria-label="축소"', "−")}{btn('class="k-in" aria-label="확대"', "+")}</span>
<span class="k-set">{btn('class="k-prev"', "◀ 이전 사례")}{btn('class="k-next"', "다음 사례 ▶")}</span>
<input type="date" class="k-day" aria-label="날짜로 이동">
{btn('class="k-mark" aria-pressed="true"', "포착 표시")}{btn('class="k-log" aria-pressed="false"', "로그")}{btn('class="k-full"', "크게 보기")}</div>
<div class="k-read" aria-hidden="true"></div>
<canvas class="k-main" tabindex="0" role="img" aria-label="{e(name)} 캔들 차트. 좌우 방향키로 날짜를 옮기면 아래에 그날 내용이 나옵니다"></canvas>
<canvas class="k-nav" aria-hidden="true"></canvas>
<div class="k-info" aria-live="polite"></div></div>"""


CASES = """<div class="scroll k-list" tabindex="0" role="region" aria-label="포착 사례"><table><thead><tr><th>포착일</th><th id="cb-end-head">종료일</th><th>보유 기간</th><th>결과</th><th>구분</th></tr></thead><tbody id="cb-cases"></tbody></table></div>"""
HOW = {True: "포착과 종료 다음 거래일 시가에 사고판 결과입니다.", False: "포착 다음 거래일 시가에 사서 석 달(60거래일) 보유한 결과입니다."}
HELP = "끌면 좌우로 움직이고, 휠이나 두 손가락으로 확대합니다. 캔들을 누르면 그날 내용이 나옵니다."


def stock_page(s: dict, asof: str) -> str:
    d, src = read_chart(s["code"])
    t = d["tech"]
    flow = max(x for x, f in zip(d["date"], d["flow"]) if f[2] != "?")
    more = ""
    if d["more"]:
        more = (f'<a class="locked" href="/#membership">{icon("lock")}<span><b>기법 {"·".join(str(i + 2) for i in range(d["more"]))}</b>유료 회원 전용</span></a>')
    rows = "".join(f'<tr><td>{e(n)}</td><td><span class="grade g-{g}">{GRADES[g]}</span></td><td>{e(x)}</td></tr>' for n, g, x in s["ranking"])
    sell = f'<h3>매석봉</h3>{paras(s["breakout"])}' if "breakout" in s else ""      # 매석봉을 쓰지 않는 종목은 만들지 않는다
    body = f"""<header class="top"><div><p class="crumb"><a href="/stocks/">종목 분석</a> · {s['code']}</p><h1>{e(s['name'])}</h1>{price_html(d)}</div></header>
<div class="split">
<aside class="card side"><p class="chip">{"기법 1" if d["more"] else "기법"}</p><h2>{e(t['title'])}</h2><p>{e(s['lead'])}</p>
{stats_html(t['stats'])}
<p class="muted">{t['stats']['from']}년부터 끝난 포착을 모두 센 성과입니다.</p>{more}</aside>
<section class="card" id="chart"><h2 class="sr">캔들 차트</h2>
{chart_html(s['code'], s['name'], src)}
<p class="muted">{e(s['chart']['intro'])} {HELP}</p></section>
</div>
<div class="card tabbed" data-tabs>
<section id="signals"><h2>포착 사례</h2>
<p>가장 좋은 사례가 아니라 중간 정도의 수익과 손실에 가까운 것을 골랐습니다. 날짜를 누르면 차트가 그 자리로 이동합니다.</p>
{CASES}
<p id="cb-more">나머지 사례는 회원에게 공개할 예정입니다. 회원 기능은 준비 중입니다.</p>
<p class="muted">{HOW[t['kind'] == 'inst']} 며칠 사이에 이어진 포착도 각각 셌습니다. 비용과 배당은 넣지 않았습니다.</p></section>
<section id="summary"><h2>분석</h2>{paras(s['summary'])}
<h3>거래량</h3>{paras(s['volume'])}{sell}</section>
<section id="ranking"><h2>기법 평가</h2>
<p>같은 종목을 아무 날에 샀을 때와 비교한 등급입니다.</p>
<div class="scroll"><table><thead><tr><th>기법</th><th>평가</th><th>설명</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section id="method"><h2>검토 방법</h2>
<p>신호가 나온 다음 날 사서 약 석 달 보유한 결과를, 같은 종목을 아무 날에 사서 석 달 보유한 결과와 비교했습니다. 시장 지수와는 비교하지 않았습니다.</p>
<dl class="stats"><div><dt>아무 날에 샀을 때 석 달 평균</dt><dd>{e(s['base']['avg'])}</dd></div><div><dt>그중 수익이 난 비율</dt><dd>{e(s['base']['win'])}</dd></div></dl>
<p>{e(s['period'])} 자료로 검토했습니다. 종목마다 잘 맞는 방법이 달라서 이 결과는 {e(s['name'])}에만 해당합니다. 포착의 구체적인 기준과 조합은 공개하지 않습니다.</p>
<p>과거 자료에서 고른 결과이므로 앞으로도 같다는 보장이 없습니다. 2025~2026년 급등의 영향이 크고, 사례가 적은 기법도 있으며, 배당은 넣지 않았습니다.</p>
<p class="muted">가격은 KRX 정규장(액면분할 등 반영), 거래량은 KRX와 NXT를 합친 값입니다. 가격은 {d['date'][-1]}, 수급은 {flow}까지의 자료입니다.</p></section>
<section id="talk" hidden><h2>댓글</h2><ul id="cb-talk"></ul><div id="cb-write"></div></section>
</div>"""
    return document(f"{s['name']} 기법 분석 | 차트벅스", f"{s['name']} 10년 자료로 거래량, 수급, 캔들, 보조지표를 같은 종목 아무 날 매수와 비교한 결과",
                    f"stocks/{s['code']}/", s["code"], body, asof=asof, css=("stock.css",), js=("chart.js",),
                    attrs=f' data-page="stock" data-code="{s["code"]}"')


# ---------------------------------------------------------------- 랜딩과 목록
def stock_cards(stocks: list[dict]) -> str:
    out = []
    for s in stocks:
        d, _ = read_chart(s["code"])
        t = d["tech"]["stats"]
        out.append(f"""<a class="card stock" href="/stocks/{s['code']}/"><div class="stock-top"><div><h3>{e(s['name'])}</h3>{price_html(d)}</div>{spark(d)}</div>
<p class="chip">{e(d['tech']['title'])}</p>
<dl class="stats"><div><dt>포착</dt><dd>{t['n']}번</dd></div><div><dt>수익이 난 비율</dt><dd>{t['win'] / t['n']:.0%}</dd></div><div><dt>평균 결과</dt><dd>{t['avg']:+.1f}%</dd></div><div><dt>가장 큰 손실</dt><dd>{t['worst']:+.1f}%</dd></div></dl></a>""")
    return f'<div class="cards">{"".join(out)}</div>'


def list_page(data: dict) -> str:
    body = f"""<header class="top"><div><h1>종목 분석</h1><p>종목마다 가장 잘 맞는 기법을 따로 찾습니다. 분석을 마친 종목부터 올립니다.</p></div></header>
{stock_cards(data['stocks'])}
<p class="muted">성과는 2017년부터 끝난 포착을 모두 센 값입니다. 종목마다 기법과 보유 기간이 달라 종목끼리 비교할 수 없습니다.</p>"""
    return document("종목 분석 | 차트벅스", "삼성전자, SK하이닉스 등 종목별로 가장 잘 맞는 기법을 찾은 결과", "stocks/", "stocks", body, asof=data["asof"])


TIERS = [
    ("비회원", "바로 보기", ["매크로 대시보드", "종목 차트와 전체 성과", "포착 사례 1건", "댓글 읽기"], ""),
    ("무료 회원", "준비 중", ["비회원이 보는 것 모두", "실패를 포함한 사례 3건", "댓글 쓰기"], ""),
    ("유료 회원", "준비 중", ["종목의 모든 기법", "기법마다 사례 4건", "오늘의 상태와 알림", "댓글 없이 정보만 제공"], "pick"),
]


# 매크로가 첫 화면이던 때의 링크(유튜브 설명의 /#overlay-chart 등)를 매크로 화면으로 넘긴다
OLD_LINKS = f"<script>if({json.dumps(['#' + a for a, _ in MACRO_ITEMS])}.includes(location.hash))location.replace('/macro/'+location.hash)</script>\n"


def landing(data: dict) -> str:
    first = data["stocks"][0]
    d, _ = read_chart(first["code"])
    c, t = d["tech"]["cases"][0], d["tech"]["stats"]
    tiers = "".join(
        f'<div class="card tier {cls}"><h3>{n}</h3><p class="chip">{state}</p><ul>{"".join(f"<li>{e(x)}</li>" for x in items)}</ul></div>'
        for n, state, items, cls in TIERS)
    # 예시 화면: 실제 종목과 실제 포착을 쓰지 않는다
    mock = "".join(
        f'<li><b>예시 종목 {n}</b><span class="state {cls}">{state}</span></li>'
        for n, state, cls in (("A", "포착 없음", ""), ("B", "포착 후 12거래일째", "on"), ("C", "포착 없음", "")))
    body = f"""<section class="hero"><div><h1>종목마다<br>맞는 기법이 다릅니다</h1>
<p>차트벅스는 한 종목의 10년 자료를 따로 분석해, 그 종목에 가장 잘 맞았던 기법을 찾습니다.</p>
<p class="acts"><a class="cta" href="/stocks/">종목 분석 보기</a><a class="cta ghost" href="#membership">회원 등급 비교</a></p></div>
<figure class="card"><figcaption><b>{e(first['name'])} 공개 사례</b><span class="muted">{c['d']} 포착, 석 달 뒤 <b class="{"k-up" if c['r'] > 0 else "k-dn"}">{c['r']:+.1f}%</b></span></figcaption>
{case_svg(d)}
<p class="muted">전체 {t['n']}번 가운데 {t['n'] - t['win']}번은 손실이었고, 가장 큰 손실은 {t['worst']:+.1f}%였습니다.</p></figure></section>
<section><h2>분석한 종목</h2>{stock_cards(data['stocks'])}
<p class="muted">성과는 2017년부터 끝난 포착을 모두 센 값입니다. 종목마다 기법과 보유 기간이 달라 종목끼리 비교할 수 없습니다.</p></section>
<section><h2>분석 방법</h2><div class="cards three">
<div class="card"><h3>종목별로 따로</h3><p>모든 종목에 통하는 기법은 찾지 못했습니다. 그래서 종목마다 처음부터 다시 찾습니다.</p></div>
<div class="card"><h3>아무 날과 비교</h3><p>신호가 나온 날 산 결과를, 같은 종목을 아무 날에 산 결과와 비교합니다.</p></div>
<div class="card"><h3>손실도 공개</h3><p>끝난 포착을 모두 세고, 손실 횟수와 가장 큰 손실을 함께 적습니다.</p></div></div></section>
<section id="membership"><h2>회원 등급</h2><p>회원 기능은 준비 중이며, 지금은 결제를 받지 않습니다.</p><div class="cards three">{tiers}</div></section>
<section><h2>유료 회원 메뉴</h2><div class="cards two">
<div class="card"><h3>오늘의 상태</h3><p>분석한 모든 종목이 지금 포착 중인지 한 화면에서 봅니다.</p>
<div class="mock"><p class="chip">예시 화면</p><ul>{mock}</ul></div></div>
<div class="card menu"><div><h3>종목 상세</h3><p>공개하지 않은 기법까지 모두 보고, 기법마다 사례 4건과 현재 상태를 차트로 확인합니다.</p></div>
<div><h3>알림 기록</h3><p>새로 포착되면 알림을 보내고, 보낸 내용을 모두 남깁니다.</p></div>
<div><h3>한 방향 정보</h3><p>유료 전용 화면에는 댓글과 상담이 없습니다. 모든 유료 회원이 같은 정보를 받습니다.</p></div></div></div></section>
<section><h2>매크로</h2><a class="card wide" href="/macro/"><span><b>한·미 금리와 주가지수</b>1980년부터의 금리와 지수를 겹쳐 보고 상관계수를 확인합니다.</span><span class="go" aria-hidden="true">→</span></a></section>
<section class="note"><h2>꼭 읽어 주세요</h2><p>과거 자료에서 고른 결과이므로 앞으로도 같다는 보장이 없습니다. 2025~2026년 급등의 영향이 크고, 비용과 배당은 넣지 않았습니다. 투자 권유나 종목 추천이 아닙니다.</p></section>"""
    return document("차트벅스 | 종목마다 맞는 기법이 다릅니다", "한 종목의 10년 자료를 따로 분석해 가장 잘 맞았던 기법을 찾고, 성과와 손실을 함께 공개합니다",
                    "", "home", body, asof=data["asof"], attrs=' class="landing"', head=OLD_LINKS)


# ---------------------------------------------------------------- 유료 전용 (틀만)
LOCK = f"""<div class="card lock" id="cb-lock">{icon("lock")}<h2>유료 회원 전용입니다</h2><p>유료 회원은 준비 중입니다.</p><p><a class="cta" href="/#membership">유료 회원 안내 보기</a></p></div>"""


def member_page(kind: str, title: str, lead: str, inner: str, path: str, current: str, asof: str, code: str = "", js=(), css=()) -> str:
    attrs = f' data-page="{kind}"' + (f' data-code="{code}"' if code else "")
    body = f"""<header class="top"><div><p class="crumb">유료 전용</p><h1>{e(title)}</h1><p>{e(lead)}</p></div></header>
{LOCK}<div id="cb-body" hidden>{inner}</div>"""
    return document(f"{title} | 차트벅스", "", path, current, body, asof=asof, attrs=attrs, private=True, js=js, css=css)


def member_pages(data: dict) -> dict[str, str]:
    asof = data["asof"]
    out = {
        "members/": member_page("today", "오늘의 상태", "분석한 종목이 지금 포착 중인지 보여 줍니다.", '<div class="cards" id="cb-today"></div>', "members/", "today", asof),
        "members/alerts/": member_page("alerts", "알림 기록", "보낸 알림을 최근 것부터 모두 남깁니다.", '<div class="card" id="cb-alerts"></div>', "members/alerts/", "alerts", asof),
    }
    for s in data["stocks"]:
        _, src = read_chart(s["code"])
        inner = f"""<div class="seg" id="cb-techs" role="group" aria-label="기법 선택"></div>
<div class="split"><aside class="card side"><h2 id="cb-title"></h2><p id="cb-why"></p><div id="cb-state" class="now"></div>
<div id="cb-stats"></div><p class="muted" id="cb-how"></p></aside>
<section class="card"><h2 class="sr">캔들 차트</h2>{chart_html(s['code'], s['name'], src)}<p class="muted">{HELP}</p></section></div>
<section class="card"><h2>포착 사례</h2><p>가장 좋은 사례가 아니라 중간 정도의 수익과 손실에 가까운 것을 골랐습니다.</p>{CASES}</section>"""
        path = f"members/stocks/{s['code']}/"
        out[path] = member_page("member", s["name"], "모든 기법의 성과와 사례, 현재 상태입니다.", inner, path, "m-" + s["code"], asof, s["code"], ("chart.js",), ("stock.css",))
    return out


def main() -> None:
    data = load_stocks()
    # 꼬리말의 기준일은 차트에 실린 마지막 가격 날짜로 적는다
    data["asof"] = max(read_chart(s["code"])[0]["date"][-1] for s in data["stocks"])
    pages = {"": landing(data), "stocks/": list_page(data)} | member_pages(data)
    pages |= {f"stocks/{s['code']}/": stock_page(s, data["asof"]) for s in data["stocks"]}
    for path, text in pages.items():
        out = SITE / path / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print("작성", "/" + path)
    # 사이트맵의 매크로 날짜는 마지막 매크로 갱신 값을 그대로 쓴다
    write_sitemap(json.loads((SITE / "site.json").read_text(encoding="utf-8"))["asof"])


if __name__ == "__main__":
    main()
