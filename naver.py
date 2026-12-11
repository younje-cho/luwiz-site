# -*- coding: utf-8 -*-
"""원고(drafts/) → 네이버 블로그에 붙여 넣을 HTML.

    py naver.py "04 AI는 정리된 숫자에서 시작한다"
    py naver.py --all

홈페이지는 `build.py` 가 뽑는다. 네이버는 모양이 달라서 따로 만든다 -
네이버 편집기가 빈 줄을 먹어서 `<p>&nbsp;</p>` 로 띄워야 간격이 산다.

뽑으면 브라우저가 바로 열린다. 전체 선택 · 복사해서 네이버 글쓰기에 붙여 넣는다.
네이버는 완결된 글을 좋아하고 외부 링크가 많으면 노출이 떨어져서,
전문을 올리고 끝에 luwiz.co.kr 한 줄만 붙인다.
"""
import html
import os
import re
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drafts", "")
OUT = "C:/Users/Lenovo/Downloads/회사/Luwiz/08_영업 참고자료/블로그 붙여넣기/"

HEAD = ("<!doctype html><meta charset=utf-8><title>%s</title><style>"
        "body{font-family:'맑은 고딕',sans-serif;max-width:720px;margin:40px auto;"
        "line-height:1.9;font-size:16px;color:#222}"
        "h1{font-size:26px;margin:40px 0 20px}h2{font-size:20px;margin:36px 0 12px}"
        "h3{font-size:17px;margin:28px 0 10px}"
        "blockquote{border-left:3px solid #ccc;margin:16px 0;padding:4px 0 4px 16px;color:#555}"
        "pre{background:#f5f5f5;padding:14px 16px;font-family:'D2Coding',monospace;"
        "font-size:14px;line-height:1.7;white-space:pre-wrap}li{margin:6px 0}"
        "table{border-collapse:collapse;margin:16px 0}"
        "th,td{border:1px solid #ddd;padding:8px 12px;text-align:left}"
        "th{background:#f7f7f7}</style>\n")
FOOT = ('<hr style="border:0;border-top:1px solid #ddd;margin:44px 0 20px">'
        '<p style="color:#666">루위즈 — 연결결산 · FP&amp;A 도구를 만듭니다. '
        '<a href="https://luwiz.co.kr">luwiz.co.kr</a></p>\n')
GAP = "<p>&nbsp;</p>\n"


def inline(s):
    """줄 안의 서식. 이스케이프를 먼저 하고 마크업을 연다."""
    s = html.escape(s, quote=True)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    # [글 제목](https://luwiz.co.kr/blog/…) → 같은 제목의 네이버 글로. 외부 링크는 노출을 깎는다(2026-11-14 글 20)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                  lambda m: '<a href="%s">%s</a>' % (naver_url(m.group(1), m.group(2)), m.group(1)), s)


_POSTS = None


def naver_url(title, fallback):
    """네이버 블로그 luwiz 에서 제목이 같은 글 주소. 못 찾으면 원래 주소."""
    global _POSTS
    if _POSTS is None:
        import urllib.parse
        import urllib.request
        _POSTS = {}
        try:
            req = urllib.request.Request("https://blog.naver.com/PostTitleListAsync.naver?blogId=luwiz"
                                         "&currentPage=1&countPerPage=30", headers={"User-Agent": "Mozilla/5.0"})
            t = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
            for no, ti in re.findall(r'"logNo":"(\d+)","title":"([^"]*)"', t):
                _POSTS[urllib.parse.unquote_plus(ti)] = "https://blog.naver.com/luwiz/" + no
        except Exception as e:
            print("네이버 글 목록 못 받음 - 홈페이지 주소로 둔다:", e)
    return _POSTS.get(html.unescape(title), fallback)


NUM = re.compile(r"^[(+\-]?[\d,.]+\s*[억만원%]*\)?$")
RULE = re.compile(r"^[\s─━—\-=]+$")


def grid(lines):
    """코드 블록 → 테두리 없는 표. 네이버 편집기는 <pre> 의 줄바꿈을 먹는다(2026-10-07 글 07 - 표가 한 줄로 붙었다).
    두 칸 이상 띄운 곳에서 이름 · 값을 가르고, 값이 숫자면 오른쪽 정렬, ─── 줄은 다음 줄 위 테두리로, 들여쓰기는 왼쪽 여백으로."""
    rows, top = [], False
    for ln in lines:
        if not ln.strip():
            continue
        if RULE.match(ln):
            top = True
            continue
        indent = len(ln) - len(ln.lstrip(" "))
        cells = re.split(r"\s{2,}", ln.strip(), maxsplit=1)
        name, val = cells[0], (cells[1] if len(cells) > 1 else "")
        line = "border-top:1px solid #999;" if top else ""
        pad = "padding:4px 16px 4px %dpx;" % (4 + indent * 8)
        right = "text-align:right;" if NUM.match(val) else "text-align:left;"
        rows.append('<tr><td style="%sborder:0;%s">%s</td>'
                    '<td style="%spadding:4px 4px 4px 24px;border:0;%swhite-space:nowrap">%s</td></tr>'
                    % (pad, line, html.escape(name), right, line, html.escape(val)))
        top = False
    return ('<table style="border-collapse:collapse;margin:8px 0;font-size:15px;background:#f7f7f7">%s</table>'
            % "".join(rows))


def convert(md):
    body = md.split("---\n", 2)[2] if md.startswith("---\n") else md
    out, lines, i = [], body.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        t = ln.strip()
        if not t:
            i += 1
            continue
        if t.startswith("```"):                                   # 코드 블록
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            out.append(grid(buf))
        elif t.startswith("#"):                                   # 제목
            n = len(t) - len(t.lstrip("#"))
            out.append("<h%d>%s</h%d>" % (n, inline(t.lstrip("# ")), n))
        elif t.startswith("!["):                                  # 그래프
            m = re.match(r"!\[(.*?)\]\((.+?)\)", t)
            src = m.group(2)
            if not src.startswith("http"):
                src = "https://luwiz.co.kr/blog/img/" + os.path.basename(src)
            out.append('<p><img src="%s" alt="%s" style="max-width:100%%"></p>'
                       % (src, html.escape(m.group(1))))
        elif t.startswith("|"):                                   # 표
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            cells = []
            # 숫자 열은 오른쪽 - 네이버 편집기는 붙여 넣은 뒤 정렬을 바꿔도 칸 안 서식이 이겨서 처음부터 박는다(2026-10-16)
            body = [r for k, r in enumerate(rows) if k and not all(set(c) <= set(" -:") for c in r)]
            num = [bool(body) and all(re.fullmatch(r"[−+\-—]?[\d,.]*\d[\d,.]*\s*(%p?|건|원|명|배)?|—|-", c)
                                      for c in (r[j] for r in body if j < len(r)))
                   for j in range(len(rows[0]))]
            for k, r in enumerate(rows):
                if k == 1 and all(set(c) <= set(" -:") for c in r):   # 구분선
                    continue
                tag = "th" if k == 0 else "td"
                cells.append("<tr>%s</tr>" % "".join(
                    "<%s%s>%s</%s>" % (tag, ' style="text-align:right"' if j < len(num) and num[j] else "",
                                       inline(c), tag) for j, c in enumerate(r)))
            out.append("<table>%s</table>" % "".join(cells))
        elif re.match(r"^[-*•]\s", t):                            # 목록
            items = []
            while i < len(lines) and re.match(r"^[-*•]\s", lines[i].strip()):
                items.append("<li>%s</li>" % inline(re.sub(r"^[-*•]\s+", "", lines[i].strip())))
                i += 1
            i -= 1
            out.append("<ul>%s</ul>" % "".join(items))
        elif t.startswith(">"):                                   # 인용
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(inline(lines[i].strip().lstrip("> ")))
                i += 1
            i -= 1
            out.append("<blockquote>%s</blockquote>" % "<br>".join(buf))
        else:                                                     # 문단
            out.append("<p>%s</p>" % inline(t))
        i += 1
    return out


def make(name):
    p = os.path.join(SRC, "과거", name + ".md")  # 발행한 글은 과거/ 에 내려받힌다(pull.py) - 맨 위 옛 사본보다 먼저
    if not os.path.exists(p):
        p = os.path.join(SRC, name + ".md")
    md = open(p, encoding="utf-8").read()
    blocks = convert(md)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".html")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEAD % html.escape(name))
        f.write(GAP.join(b + "\n" for b in blocks))
        f.write(FOOT)
    return path, len(blocks)


def demo():
    b = convert("---\nx: 1\n---\n# 제목\n**굵게** 와 `코드`\n\n- 하나\n- 둘\n")
    assert b[0] == "<h1>제목</h1>", b
    assert "<strong>굵게</strong>" in b[1] and "<code>코드</code>" in b[1], b
    assert b[2] == "<ul><li>하나</li><li>둘</li></ul>", b
    assert "&amp;" in convert("A & B\n")[0]          # 이스케이프가 먼저다
    g = convert("```\n받은 돈        120억\n  감가상각비   +5억\n            ──────\n영업활동    간접법 — 거꾸로\n```\n")[0]
    assert "<pre" not in g and g.count("<tr>") == 3, g                    # 줄마다 한 행 · 구분선은 행이 아니다
    assert "text-align:right" in g.split("<tr>")[1] and "padding:4px 16px 4px 20px" in g, g   # 금액 오른쪽 · 들여쓰기
    assert "border-top:1px solid #999" in g.split("<tr>")[3] and "text-align:left" in g.split("<tr>")[3], g
    print("ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        demo()
    elif "--all" in sys.argv:
        for f in sorted(os.listdir(SRC)):
            if f.endswith(".md"):
                print("%s  블록 %d" % make(f[:-3]))
    elif len(sys.argv) > 1:
        path, n = make(sys.argv[1])
        print("%s  블록 %d" % (path, n))
        os.startfile(path)                     # 바로 띄운다 - 어차피 열어서 복사한다
    else:
        print(__doc__)
