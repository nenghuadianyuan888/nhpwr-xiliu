#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高压直流电源站 SEO/GEO/AI 自检脚本（参考 GitHub 上的 GEO/SEO skill 检查项）：
- 标题/描述长度与重复
- canonical / hreflang / OG
- 每页 banner（page-hero/hero）与客服飘窗、页脚索引链接
- JSON-LD 可解析
- 站内链接 404
- sitemap 与 llms.txt / llms-full.txt / ai-index.json / rss.xml 完整性
用法: python3 tools/seo_audit.py  (退出码 1 表示有硬错误)
"""
import os, re, sys, json, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
DOMAIN = "https://xiliu.nhpwr.com"
errors, warns = [], []
titles, descs = {}, {}


def read(f):
    return open(f, encoding="utf-8", errors="ignore").read()


def rel(p):
    return os.path.relpath(p, DOCS)


pages = sorted(glob.glob(os.path.join(DOCS, "**", "*.html"), recursive=True))
html_set = {os.path.relpath(p, DOCS).replace(os.sep, "/") for p in pages}

# 1. per page checks
for f in pages:
    s = read(f)
    r = rel(f)
    is_en = r.startswith("en/")
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    title = html.unescape(m.group(1).strip()) if m else ""
    m = re.search(r'<meta name="description" content="(.*?)"', s)
    desc = html.unescape(m.group(1)) if m else ""
    if not title:
        errors.append(f"{r}: 缺少 title")
    else:
        titles.setdefault(title, []).append(r)
        if len(title) > (75 if is_en else 65):
            warns.append(f"{r}: title 过长 {len(title)} 字")
        if len(title) < 18 and r != "404.html":
            warns.append(f"{r}: title 过短 {len(title)} 字")
    if not desc:
        errors.append(f"{r}: 缺少 description")
    else:
        descs.setdefault(desc, []).append(r)
        if len(desc) < 60:
            warns.append(f"{r}: description 过短 {len(desc)} 字")
        if len(desc) > 165:
            warns.append(f"{r}: description 过长 {len(desc)} 字")
    if 'rel="canonical"' not in s:
        errors.append(f"{r}: 缺少 canonical")
    if re.search(r'<h1[\s>]', s) is None:
        errors.append(f"{r}: 缺少 H1")
    if r != "404.html" and 'page-hero' not in s and 'class="hero"' not in s:
        errors.append(f"{r}: 缺少 banner 区")
    if 'class="service"' not in s:
        errors.append(f"{r}: 缺少客服飘窗")
    if 'llms-full.txt' not in s or 'ai-index.json' not in s:
        errors.append(f"{r}: 页脚缺少 AI/GEO 索引链接")
    if r != "404.html":
        if "page-hero" not in s and r not in ("index.html", "en/index.html"):
            warns.append(f"{r}: 无 page-hero 头图")
    # JSON-LD
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(block)
        except Exception as e:
            errors.append(f"{r}: JSON-LD 解析失败 {e}")
    # page-hero image exists
    for img in re.findall(r'<img[^>]+src="([^"]+)"', s):
        if img.startswith("http"):
            continue
        p = img.split("?")[0]
        target = os.path.normpath(os.path.join(DOCS, p.lstrip("/")) if p.startswith("/") else os.path.join(os.path.dirname(f), p))
        if not os.path.exists(target):
            errors.append(f"{r}: 图片缺失 {img}")

# 2. duplicate titles/descs
for t, rs in titles.items():
    if len(rs) > 1:
        warns.append("title 重复: " + t[:30] + " -> " + ", ".join(rs[:4]))
for d, rs in descs.items():
    if len(rs) > 1:
        warns.append("description 重复: " + d[:30] + " -> " + ", ".join(rs[:4]))

# 3. internal links
link_re = re.compile(r'href="([^"#?]+)')
for f in pages:
    s = read(f)
    r = rel(f)
    for href in link_re.findall(s):
        if href.startswith(("http", "mailto:", "tel:", "javascript:", "//")):
            continue
        p = href.split("#")[0]
        if not p:
            continue
        if p.startswith("/"):
            target = os.path.join(DOCS, p.lstrip("/"))
        else:
            target = os.path.join(os.path.dirname(f), p)
        target = os.path.normpath(target)
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not os.path.exists(target):
            errors.append(f"{r}: 内链失效 {href}")
        elif target.endswith(".html"):
            tr = os.path.relpath(target, DOCS).replace(os.sep, "/")
            if tr not in html_set:
                errors.append(f"{r}: 内链不在页面集 {href}")

# 4. sitemap（支持单文件 urlset 与 sitemapindex 分片）
def load_sitemap_locs():
    sm = read(os.path.join(DOCS, "sitemap.xml"))
    locs = set()
    if "<sitemapindex" in sm:
        for su in re.findall(r"<loc>(.*?)</loc>", sm):
            if not su.startswith(DOMAIN):
                errors.append("sitemapindex 非本站 URL: " + su)
                continue
            fn = su[len(DOMAIN):].lstrip("/")
            fp = os.path.join(DOCS, fn)
            if not os.path.exists(fp):
                errors.append("sitemap 分片缺失: " + su)
                continue
            for u in re.findall(r"<loc>(.*?)</loc>", read(fp)):
                locs.add(u)
    else:
        for u in re.findall(r"<loc>(.*?)</loc>", sm):
            locs.add(u)
    return locs


locs = load_sitemap_locs()
for u in locs:
    if not u.startswith(DOMAIN):
        errors.append("sitemap 非本站 URL: " + u)
        continue
    p = u[len(DOMAIN):].lstrip("/") or "index.html"
    if p not in html_set:
        errors.append("sitemap 指向不存在的页面: " + u)
for h in html_set:
    if h == "404.html":
        continue
    if f"{DOMAIN}/{h}" not in locs:
        warns.append("页面未进 sitemap: " + h)

# 5. AI/GEO 索引文件
for name in ("robots.txt", "llms.txt", "llms-full.txt", "ai-index.json", "rss.xml", "CNAME"):
    fp = os.path.join(DOCS, name)
    if not os.path.exists(fp) or os.path.getsize(fp) < (8 if name == "CNAME" else 20):
        errors.append("缺少或过小的索引文件: " + name)
try:
    ai = json.load(open(os.path.join(DOCS, "ai-index.json"), encoding="utf-8"))
    ai_pages = list(ai.get("pages", []))
    ai_shards = ai.get("shards", [])
    for sh in ai_shards:
        fp = os.path.join(DOCS, sh.get("file", ""))
        if not os.path.exists(fp):
            errors.append("ai-index 分片缺失: " + str(sh.get("file")))
            continue
        sub = json.load(open(fp, encoding="utf-8"))
        if len(sub.get("pages", [])) != sh.get("count"):
            warns.append("ai-index 分片条数不一致: " + str(sh.get("file")))
        ai_pages += sub.get("pages", [])
    if ai_shards and ai.get("total") and ai["total"] != len(ai_pages):
        warns.append(f"ai-index total={ai.get('total')} 与分片合计 {len(ai_pages)} 不一致")
    if len(ai_pages) < len(locs):
        warns.append(f"ai-index 页面数 {len(ai_pages)} 少于 sitemap {len(locs)}")
    for pg in ai_pages:
        u = pg["url"]
        p = u[len(DOMAIN):].lstrip("/")
        if p not in html_set:
            errors.append("ai-index 指向不存在的页面: " + u)
            if len(errors) > 200:
                break
    ll = read(os.path.join(DOCS, "llms.txt"))
    for u in re.findall(r"https://xiliu\.nhpwr\.com/[^\s）)]+\.html", ll):
        p = u[len(DOMAIN):].lstrip("/")
        if p not in html_set:
            errors.append("llms.txt 链接不存在: " + u)
except Exception as e:
    errors.append("ai-index 解析失败: " + str(e))

print(f"页面总数: {len(html_set)}   sitemap: {len(locs)}   title: {len(titles)}   desc: {len(descs)}")
print(f"硬错误: {len(errors)}   警告: {len(warns)}")
for x in errors[:60]:
    print("  ERROR", x)
for x in warns[:40]:
    print("  WARN ", x)
sys.exit(1 if errors else 0)
