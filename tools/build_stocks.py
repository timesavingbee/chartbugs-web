"""종목 분석 화면을 만든다: tools/stocks.json -> stocks/<종목코드>/index.html

사용:
    python tools/build_stocks.py

주의: 이 저장소는 공개다. stocks.json 에는 결론과 등급만 적는다.
      신호의 실제 설정값, 조건 조합, 신호 날짜, 세부 백테스트 숫자는 적지 않는다.
"""
from __future__ import annotations

import html
import json

from site_shell import CSS_LINK, SITE, URL, load_stocks, nav_html, write_sitemap

GRADES = {"best": "가장 나음", "good": "나은 편", "none": "차이 없음", "bad": "못함"}
e = html.escape


def paras(lines: list[str]) -> str:
    return "".join(f"<p>{e(t)}</p>" for t in lines)


def page(s: dict, asof: str) -> str:
    url = f"{URL}stocks/{s['code']}/"
    title = f"{s['name']} 기법 분석 | 차트벅스"
    desc = f"{s['name']} 10년 자료로 거래량, 수급, 캔들, 보조지표를 같은 종목 아무 날 매수와 비교한 결과"
    rows = "".join(
        f'<tr><td>{e(n)}</td><td><span class="grade g-{g}">{GRADES[g]}</span></td><td>{e(t)}</td></tr>'
        for n, g, t in s["ranking"])
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="차트벅스">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{URL}og.png">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/stock.css">
{CSS_LINK}</head><body>
{nav_html(s['code'])}<main>
<header><h1>{e(s['name'])}</h1><p>{e(s['period'])} 자료로 검토한 결과</p></header>
<section id="summary"><h2>결론</h2><p class="lead">{e(s['lead'])}</p>{paras(s['summary'])}</section>
<section id="volume"><h2>거래량</h2>{paras(s['volume'])}</section>
<section id="breakout"><h2>매석봉</h2>{paras(s['breakout'])}</section>
<section id="ranking"><h2>기법별 평가</h2>
<p class="muted">같은 종목을 아무 날에 샀을 때와 비교한 등급입니다.</p>
<div class="scroll"><table><thead><tr><th>기법</th><th>평가</th><th>설명</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section id="method"><h2>검토 방법</h2>
<p>신호가 나온 다음 날 사서 약 석 달 보유한 결과를, 같은 종목을 아무 날에 사서 석 달 보유한 결과와 비교했습니다. 시장 지수와는 비교하지 않았습니다.</p>
<dl class="base"><div><dt>아무 날에 샀을 때 석 달 평균</dt><dd>{e(s['base']['avg'])}</dd></div><div><dt>그중 수익이 난 비율</dt><dd>{e(s['base']['win'])}</dd></div></dl>
<p>종목마다 잘 맞는 방법이 달라서 이 결과는 {e(s['name'])}에만 해당합니다. 신호의 구체적인 기준과 조합은 공개하지 않습니다.</p>
<p>과거 자료에서 고른 결과이므로 앞으로도 같다는 보장이 없습니다. 2025~2026년 급등의 영향이 크고, 사례가 적은 기법도 있으며, 배당은 넣지 않았습니다.</p></section>
</main>
<footer class="cb-site-footer"><p><strong>차트벅스</strong> · 무료 공개 자료 · 데이터 기준일 {asof}</p>
<p>이 페이지는 과거 자료를 분석한 일반적인 정보이며 투자 권유나 종목 추천이 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p></footer>
</body></html>
"""


def main() -> None:
    data = load_stocks()
    for s in data["stocks"]:
        out = SITE / "stocks" / s["code"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(s, data["asof"]), encoding="utf-8", newline="\n")
        print("작성", out.relative_to(SITE))
    # 사이트맵의 매크로 날짜는 마지막 매크로 갱신 값을 그대로 쓴다
    write_sitemap(json.loads((SITE / "site.json").read_text(encoding="utf-8"))["asof"])


if __name__ == "__main__":
    main()
