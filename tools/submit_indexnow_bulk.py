#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IndexNow 全量提交：读取 docs/sitemap.xml（支持 sitemapindex 分片）里的全部 URL，按批 POST 到 api.indexnow.org。
用法: python3 tools/submit_indexnow_bulk.py [--batch 500] [--dry-run] [--only-news]
说明: 按 IndexNow 协议，单次请求 URL 数量上限 10000；批量 500/批更稳，失败自动重试 3 次。
"""
import os, re, sys, json, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
DOCS = os.path.join(ROOT, "docs")
CFG = json.load(open(os.path.join(TOOLS, "indexnow.json"), encoding="utf-8"))
KEY = os.environ.get("INDEXNOW_KEY") or CFG["key"]
HOST = CFG["host"]
DOMAIN = "https://" + HOST
ENDPOINT = "https://api.indexnow.org/indexnow"


def sitemap_urls():
    sm = open(os.path.join(DOCS, "sitemap.xml"), encoding="utf-8").read()
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    if "<sitemapindex" in sm:
        out = []
        for su in locs:
            fn = su[len(DOMAIN):].lstrip("/")
            fp = os.path.join(DOCS, fn)
            if not os.path.exists(fp):
                print("missing shard:", fn)
                continue
            out += re.findall(r"<loc>(.*?)</loc>", open(fp, encoding="utf-8").read())
        return out
    return locs


def post(urls):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{DOMAIN}/{KEY}.txt", "urlList": urls}).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", "ignore")[:120]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            return e.code, e.read().decode("utf-8", "ignore")[:120]
        except Exception as e:
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            return 0, str(e)[:120]


def main():
    batch, dry, only_news = 500, False, False
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--batch":
            batch = int(args[i + 1])
        if a == "--dry-run":
            dry = True
        if a == "--only-news":
            only_news = True
    urls = sitemap_urls()
    if only_news:
        urls = [u for u in urls if "/news/" in u]
    urls = list(dict.fromkeys(urls))
    print("urls:", len(urls), "batch:", batch, "dry:", dry)
    if dry:
        return
    ok = 0
    stat = {}
    for i in range(0, len(urls), batch):
        part = urls[i:i + batch]
        code, msg = post(part)
        stat[code] = stat.get(code, 0) + 1
        if code in (200, 202):
            ok += len(part)
        print(f"[IndexNow] {i + 1}-{i + len(part)}/{len(urls)} -> {code} {msg}")
        time.sleep(0.4)
    print("done: submitted", ok, "/", len(urls), "status counts:", stat)


if __name__ == "__main__":
    main()
