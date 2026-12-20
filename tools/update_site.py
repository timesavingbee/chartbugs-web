"""매크로 대시보드 빌드 결과를 사이트 폴더로 옮긴다.

사용:
    python tools/update_site.py --src <대시보드 output 폴더>

- <src>/macro_kr_us_2000.html -> index.html (머리 메타, 사이드 메뉴, 꼬리말을 붙임)
- <src>/macro_kr_us_2000.csv  -> macro_kr_us_2000.csv (그대로)
대시보드 자체는 macro-kr-us-dashboard 스킬(build_dashboard.py)로 만든다.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path

from site_shell import CSS_LINK, MACRO_ITEMS, nav_html, write_sitemap

SITE = Path(__file__).resolve().parents[1]
URL = "https://chartbugs.com/"
TITLE = "한·미 금리와 주가지수 | 차트벅스"
DESC = "미국·한국 정책금리, 국채금리와 나스닥·S&P 500·코스피 등 주가지수를 1980년부터 한 화면에서 비교하는 무료 매크로 대시보드"

HEAD = """<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="차트벅스">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{url}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32">
<link rel="icon" href="/favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{ld}</script>
"""

FOOTER = """<footer class="cb-site-footer" style="max-width:1200px;margin:32px auto 24px;padding:16px;border-top:1px solid rgba(127,127,127,.3);font-size:13px;line-height:1.6;color:#777">
<p style="margin:0 0 4px"><strong>차트벅스</strong> · 무료 공개 매크로 대시보드 · 데이터 기준일 {asof}</p>
<p style="margin:0 0 4px">이 페이지는 일반적인 시장 정보를 제공하며 투자 권유나 종목 추천이 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p>
<p style="margin:0">각 지표의 원천은 위 "지표별 데이터 범위와 출처" 표에 적었습니다. 지수 자료의 권리는 각 지수 산출 기관에 있습니다.</p>
</footer>
"""


# 사이트 전용 화면 조정 (스킬 템플릿은 그대로 두고 빌드 결과에만 적용)
# - 한미 정책 금리합(KR_US_POLICY_SUM)을 화면에서 뺀다 (CSV에는 남는다)
# - 처음 켜지는 지표는 미국 정책금리와 나스닥뿐이다
DEFAULT_ON = ("US_POLICY", "NASDAQ")
PATCHES = [
    ("series=payload.series;",
     "series=payload.series.filter(s=>s.id!=='KR_US_POLICY_SUM');"),
    ('<span class="sum-key">한미 정책 금리합 · 보라</span>', ""),
    (" 한미 정책 금리합은 해당 날짜의 한국 정책금리와 미국 정책금리를 더한 값입니다. 양국의 마지막 확인 정책금리를 적용하되 미국 정책금리 관측일에만 계산했습니다.", ""),
    (" 한미 정책 금리합은 두 정책금리에서 계산되므로 두 성분과의 상관에는 구성상 관계가 포함됩니다.", ""),
    ('["KR_US_POLICY_SUM", "KR_POLICY",', '["KR_POLICY",'),
    ("compareMarked=new Set(['KR_US_POLICY_SUM','US_10Y','KOSPI','SP500']);",
     "compareMarked=new Set(%s);" % json.dumps(list(DEFAULT_ON))),
    ("legend(options,s,s.color,marked,s.default,redraw);",
     "legend(options,s,s.color,marked,%s.includes(s.id),redraw);" % json.dumps(list(DEFAULT_ON))),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path, help="대시보드 output 폴더")
    a = ap.parse_args()

    src_html = a.src / "macro_kr_us_2000.html"
    src_csv = a.src / "macro_kr_us_2000.csv"
    s = src_html.read_text(encoding="utf-8")

    m = re.search(r'"asof":"(\d{4}-\d{2}-\d{2})"', s)
    if not m:
        raise SystemExit("기준일(asof)을 찾지 못했습니다")
    asof = m.group(1)

    for marker in ("</title>", "</body>"):
        if s.count(marker) != 1:
            raise SystemExit(f"{marker} 가 정확히 한 번 있어야 합니다")
    if "cb-site-footer" in s:
        raise SystemExit("이미 사이트 요소가 붙은 파일입니다. 대시보드 원본 output을 지정하세요")

    for old, new in PATCHES:
        if s.count(old) != 1:
            raise SystemExit(f"화면 조정 위치를 찾지 못했습니다 (대시보드 템플릿이 바뀌었는지 확인): {old[:60]}")
        s = s.replace(old, new, 1)

    s = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(TITLE)}</title>", s)
    ld = json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": "한·미 금리와 주가지수", "description": DESC, "url": URL,
        "dateModified": asof, "inLanguage": "ko", "isAccessibleForFree": True,
        "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                          "contentUrl": URL + "macro_kr_us_2000.csv"}],
    }, ensure_ascii=False).replace("</", "<\\/")
    head = HEAD.format(title=html.escape(TITLE), desc=html.escape(DESC), url=URL, ld=ld)
    s = s.replace("</title>", "</title>\n" + head, 1)
    # 사이드 메뉴: 메뉴가 가리키는 위치가 화면에 있는지 확인한 뒤 붙인다
    for anchor, label in MACRO_ITEMS:
        if s.count(f'id="{anchor}"') != 1:
            raise SystemExit(f"메뉴 '{label}' 이 가리키는 위치({anchor})가 없습니다")
    if s.count("</head><body>") != 1:
        raise SystemExit("메뉴를 붙일 위치를 찾지 못했습니다")
    s = s.replace("</head><body>", CSS_LINK + "</head><body>\n" + nav_html("macro"), 1)
    s = s.replace("</body>", FOOTER.format(asof=asof) + "</body>", 1)

    (SITE / "index.html").write_text(s, encoding="utf-8", newline="\n")
    shutil.copyfile(src_csv, SITE / "macro_kr_us_2000.csv")
    write_sitemap(asof)
    (SITE / "site.json").write_text(
        json.dumps({"asof": asof, "source": "macro-kr-us-dashboard"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"index.html 갱신 (기준일 {asof}), CSV {src_csv.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
