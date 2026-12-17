# -*- coding: utf-8 -*-
"""구글 문서 원고 → build.py 가 읽는 drafts/ 폴더.

    py pull.py              내려받아 drafts/ 를 덮는다
    py pull.py --to DIR     DIR 에 내려받는다(비교용)
    py pull.py --done "NN 제목"   발행한 글 - 문서에 '발행: 오늘' 을 넣고 원고/ → 발행/

원고 원본은 구글 드라이브 '루위즈 블로그'다(2026-11-29 대표님 - 옵시디언과 구글 문서 두 곳이 귀찮다).
  발행/  → 과거/      원고/ → 맨 위      글감/ 은 안 받는다
drafts/ 는 사본이다(git 에 안 올린다, 2026-12-12 옵시디언에서 옮김). 거기서 고치면 다음 pull 에 덮인다.

구글이 내보내는 마크다운을 원래 꼴로 되돌린다.
  - 제목 밑 '쓴 날 · 발행 · 분류' 줄 → 앞머리(---)
  - 문서에 박힌 그림(base64) → img/파일.png. 파일은 설명(alt)으로 찾는다 - 이미 발행한 HTML 과 img/ 옆 alt.json
    새 그림은 문서에 박고 img/alt.json 에 설명: 파일 한 줄을 더한다(글로 `![설명](img/파일.png)` 한 줄도 된다)
"""
import io
import json
import os
import re
import sys

from google.oauth2 import service_account
from googleapiclient.discovery import build as gbuild

KEY = r"C:\Users\Lenovo\.secrets\luwiz-docs-1673d9ff74e2.json"
OBS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drafts", "")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "루위즈 블로그"
WHERE = {"발행": "과거/", "원고": ""}
META = ("쓴 날", "발행", "분류")


def alt_map():
    """그림 설명 → 파일 이름. 발행한 글의 <figure> 에서 모은다."""
    m = {}
    d = os.path.join(HERE, "blog")
    for f in os.listdir(d):
        if f.endswith(".html"):
            for src, alt in re.findall(r'<img src="/blog/img/([^"]+)" alt="([^"]*)"', io.open(os.path.join(d, f), encoding="utf-8").read()):
                m[alt.replace("&amp;", "&").replace("&quot;", '"')] = src
    j = os.path.join(OBS, "img", "alt.json")   # 아직 발행 안 한 글의 박힌 그림 - 설명: 파일
    if os.path.exists(j):
        m.update(json.load(io.open(j, encoding="utf-8")))
    return m


def tidy(md, alts):
    md = md.replace("\r\n", "\n")
    md = re.split(r"^#+ 링크드인", md, 1, flags=re.M)[0]                        # 맨 끝 링크드인 글 칸은 홈페이지에 안 싣는다
    md = re.sub(r"^\[image\d+\]: <data:[^>]*>.*$", "", md, flags=re.M)      # 박힌 그림 본체(뒤에 "제목"이 붙기도 한다)
    md = re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", md)                # 구글이 붙인 \* \_ \~ … (글로 적은 그림 줄도 여기서 풀린다)
    md = re.sub(r"^(#+ )\*\*(.+?)\*\*\s*$", r"\1\2", md, flags=re.M)         # 제목 줄 전체 굵게는 뗀다

    def pic(m):
        f = alts.get(m.group(1))
        if not f:
            raise SystemExit(f"그림 파일을 못 찾음: {m.group(1)} - 문서에 `![설명](img/파일.png)` 한 줄로 적어 주세요")
        return f"![{m.group(1)}](img/{f})"
    md = re.sub(r"!\[([^\]]*)\]\[image\d+\]", pic, md)
    lines = [ln.rstrip() for ln in md.split("\n")]
    lines = [ln for ln in lines if ln != ">"]                                 # 인용 안 빈 줄
    # 제목 밑 앞머리 줄
    head, i = [], 1
    while i < len(lines) and (not lines[i] or lines[i].split(":")[0] in META):
        if lines[i]:
            head.append(lines[i])
        i += 1
    body = [lines[0]] + lines[i:]
    # 목록 · 인용 사이 빈 줄은 뺀다 - build.py 는 이어진 줄만 한 덩이로 본다
    out = []
    for k, ln in enumerate(body):
        nxt = body[k + 1] if k + 1 < len(body) else ""
        if not ln and out and (re.match(r"^[*-] ", out[-1]) and re.match(r"^[*-] ", nxt) or out[-1].startswith("> ") and nxt.startswith("> ")):
            continue
        out.append(ln)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n") + "\n"
    return ("---\n" + "\n".join(head) + "\n---\n" if head else "") + text


def main():
    to = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else OBS
    cr = service_account.Credentials.from_service_account_file(KEY, scopes=["https://www.googleapis.com/auth/drive.readonly"])
    drive = gbuild("drive", "v3", credentials=cr)
    q = lambda s: drive.files().list(q=s, fields="files(id,name)", pageSize=200).execute()["files"]
    root = q(f"name='{ROOT}' and mimeType='application/vnd.google-apps.folder' and trashed=false")[0]["id"]
    alts = alt_map()
    n = 0
    for sub, rel in WHERE.items():
        fid = q(f"'{root}' in parents and name='{sub}' and trashed=false")[0]["id"]
        os.makedirs(os.path.join(to, rel), exist_ok=True)
        for f in q(f"'{fid}' in parents and mimeType='application/vnd.google-apps.document' and trashed=false"):
            md = drive.files().export(fileId=f["id"], mimeType="text/markdown").execute().decode("utf-8")
            f["name"] = f["name"].replace("/", "_")         # 'LTV/CAC' 처럼 / 가 든 제목은 파일 이름이 못 된다
            io.open(os.path.join(to, rel, f["name"] + ".md"), "w", encoding="utf-8", newline="\n").write(tidy(md, alts))
            n += 1
            old = os.path.join(to, f["name"] + ".md")       # 발행한 글 - 원고 때 맨 위에 받은 사본은 휴지통으로
            if rel and os.path.exists(old):
                from send2trash import send2trash
                send2trash(os.path.normpath(old))           # 슬래시 경로는 윈도 휴지통이 못 읽는다
                print(f"원고 사본 휴지통: {f['name']}")
    print(f"{n}편 → {to}")


def done(name):
    """발행한 글: 문서 '쓴 날' 줄 밑에 '발행: 오늘' 을 넣고 원고/ → 발행/ 으로 옮긴다."""
    import datetime
    cr = service_account.Credentials.from_service_account_file(KEY, scopes=["https://www.googleapis.com/auth/drive", "https://www.googleapis.com/auth/documents"])
    drive, docs = gbuild("drive", "v3", credentials=cr), gbuild("docs", "v1", credentials=cr)
    q = lambda s: drive.files().list(q=s, fields="files(id,name,parents)", pageSize=200).execute()["files"]
    root = q(f"name='{ROOT}' and mimeType='application/vnd.google-apps.folder' and trashed=false")[0]["id"]
    sub = {f["name"]: f["id"] for f in q(f"'{root}' in parents and trashed=false")}
    f = [x for x in q(f"'{sub['원고']}' in parents and trashed=false") if x["name"] == name]
    if not f:
        raise SystemExit(f"원고/ 에 '{name}' 문서가 없어요")
    fid = f[0]["id"]
    d = docs.documents().get(documentId=fid).execute()
    text = lambda p: "".join(e.get("textRun", {}).get("content", "") for e in p["paragraph"]["elements"])
    paras = [p for p in d["body"]["content"] if "paragraph" in p]
    if not any(re.search(r"(^|\v)발행:", text(p)) for p in paras):
        p = next(p for p in paras if re.search(r"(^|\v)쓴 날:", text(p)))
        today = datetime.date.today().isoformat()
        docs.documents().batchUpdate(documentId=fid, body={"requests": [
            {"insertText": {"location": {"index": p["endIndex"] - 1}, "text": f"\v발행: {today}"}}]}).execute()
    drive.files().update(fileId=fid, addParents=sub["발행"], removeParents=sub["원고"]).execute()
    print(f"{name} → 발행/")


def demo():
    a = {"모양": "x.png"}
    t = tidy("# 제목\n\n쓴 날: 2026-10-02  \n분류: 회계 이야기\n\n본문\n\n* 하나\n\n* 둘\n\n![모양][image1]\n\n[image1]: <data:image/png;base64,AAA> \"모양\"\n", a)
    assert t.startswith("---\n쓴 날: 2026-10-02\n분류: 회계 이야기\n---\n# 제목\n"), t
    assert "* 하나\n* 둘\n" in t and "![모양](img/x.png)" in t and "data:" not in t, t
    assert "![새 그림](img/y.png)" in tidy("# 제목\n\n!\\[새 그림\\]\\(img/y.png\\)\n", a)
    assert "링크드인" not in tidy("# 제목\n\n본문\n\n## 링크드인 글\n\n짧은 글\n", a)
    print("ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        demo()
    elif "--done" in sys.argv:
        done(sys.argv[sys.argv.index("--done") + 1])
    else:
        main()
