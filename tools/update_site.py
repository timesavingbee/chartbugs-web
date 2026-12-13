"""매크로 대시보드 빌드 결과를 사이트 폴더로 옮긴다.

사용:
    python tools/update_site.py --src <대시보드 output 폴더>

- <src>/macro_kr_us_2000.html -> index.html (머리 메타와 꼬리말을 붙임)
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
<meta name="twitter:card" content="summary">
"""

FOOTER = """<footer class="cb-site-footer" style="max-width:1200px;margin:32px auto 24px;padding:16px;border-top:1px solid rgba(127,127,127,.3);font-size:13px;line-height:1.6;color:#777">
<p style="margin:0 0 4px"><strong>차트벅스</strong> · 무료 공개 매크로 대시보드 · 데이터 기준일 {asof}</p>
<p style="margin:0 0 4px">이 페이지는 일반적인 시장 정보를 제공하며 투자 권유나 종목 추천이 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p>
<p style="margin:0">각 지표의 원천은 위 "지표별 데이터 범위와 출처" 표에 적었습니다. 지수 자료의 권리는 각 지수 산출 기관에 있습니다.</p>
</footer>
"""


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

    s = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(TITLE)}</title>", s)
    head = HEAD.format(title=html.escape(TITLE), desc=html.escape(DESC), url=URL)
    s = s.replace("</title>", "</title>\n" + head, 1)
    s = s.replace("</body>", FOOTER.format(asof=asof) + "</body>", 1)

    (SITE / "index.html").write_text(s, encoding="utf-8", newline="\n")
    shutil.copyfile(src_csv, SITE / "macro_kr_us_2000.csv")
    (SITE / "site.json").write_text(
        json.dumps({"asof": asof, "source": "macro-kr-us-dashboard"}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"index.html 갱신 (기준일 {asof}), CSV {src_csv.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
