"""블로그 글의 표를 PNG 로 찍는다 - 링크드인 개인 계정 글에 붙일 그림.

py tables.py <slug>   →  blog/img/li/<slug>-표1.png, -표2.png …
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent
slug = sys.argv[1]
src = ROOT / "blog" / f"{slug}.html"
out = ROOT / "blog" / "img" / "li"
out.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 760, "height": 1000}, device_scale_factor=2)
    pg.goto(src.as_uri())
    for i, t in enumerate(pg.locator("table").all(), 1):
        f = out / f"{slug}-표{i}.png"
        t.scroll_into_view_if_needed()
        x = t.bounding_box()
        m = 12  # 여백 - 크면 위 제목이 끼어 찍힌다
        pg.screenshot(path=str(f), full_page=True,
                      clip={"x": max(x["x"] - m, 0), "y": max(x["y"] + pg.evaluate("scrollY") - m, 0),
                            "width": x["width"] + 2 * m, "height": x["height"] + 2 * m})
        print(f)
    b.close()
