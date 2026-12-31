#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IndexNow 增量提交：只推送本次提交里发生变化的 HTML 页面（新增/修改/删除）。

用法（CI 中在 push 后执行）：
  python3 tools/indexnow_changed.py [--rev HEAD~1] [--max 10000]
逻辑：
  git diff --name-only <rev> HEAD -- docs  →  取 docs/*.html
  →  映射成 https://<host>/<path>  →  分批 POST 到 api.indexnow.org
环境变量：
  INDEXNOW_KEY 可选，未设置时读取 tools/indexnow.json
"""
import os, sys, json, time, subprocess, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "tools", "indexnow.json"), encoding="utf-8"))
KEY = os.environ.get("INDEXNOW_KEY") or CFG["key"]
HOST = CFG["host"]
DOMAIN = "https://" + HOST
ENDPOINT = "https://api.indexnow.org/indexnow"


def changed_pages(rev="HEAD~1"):
    try:
        out = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", rev, "HEAD", "--", "docs"],
                             capture_output=True, text=True, check=True).stdout
    except Exception as e:
        print("git diff fail:", e)
        return []
    urls = []
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("docs/") or not line.endswith(".html"):
            continue
        rel = line[len("docs/"):]
        if rel.startswith("en/"):
            continue  # 英文站随机提交，不占用配额
        urls.append(f"{DOMAIN}/{rel}")
    return urls


def post(urls):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{DOMAIN}/{KEY}.txt", "urlList": urls}).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except Exception as e:
            if attempt == 2:
                return str(e)
            time.sleep(3 * (attempt + 1))


def main():
    rev = "HEAD~1"
    mx = 10000
    args = sys.argv[1:]
    if "--rev" in args:
        rev = args[args.index("--rev") + 1]
    if "--max" in args:
        mx = int(args[args.index("--max") + 1])
    urls = changed_pages(rev)[:mx]
    if not urls:
        print("no changed html")
        return
    B = 500
    ok = 0
    for i in range(0, len(urls), B):
        st = post(urls[i:i + B])
        print(f"batch {i // B + 1}: {len(urls[i:i + B])} urls -> {st}")
        if st in (200, 202):
            ok += len(urls[i:i + B])
    print(f"indexnow changed: {ok}/{len(urls)} accepted")


if __name__ == "__main__":
    main()
