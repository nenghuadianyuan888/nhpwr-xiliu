#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""万篇扩词文章批量生成（离线跑一次，产物进仓库）
流程: 关键词矩阵选词(N) → 逐篇合成 → 合规与去重质检 → 写入 tools/archive/news-XX.json.gz
用法: python3 tools/bulk_xiliu.py [--count 20000] [--date 2026-12-31] [--no-write]
说明: 生成的归档由 content.py 自动并入 news，build.py 构建后即上线；daily_publish.py 日常增量仍写 extra_news.json。
"""
import os, sys, json, gzip, time, random, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
import xl_article as X  # noqa

ARCHIVE = os.path.join(TOOLS, "archive")
SHARD = 2000
BANNED = ["最", "第一", "唯一", "国家级", "军工级", "大疆", "极飞", "DJI", "电话", "微信", "QQ", "手机号"]
REQUIRED_NOTE = "研发确认书"


def grams(s):
    s = re.sub(r"\s+", "", s)
    return set(s[i:i + 4] for i in range(len(s) - 3))


def plain(a):
    return a["title"] + "\n" + a["desc"] + "\n" + "\n".join(h + "\n" + "\n".join(ps) for h, ps in a["body"])


def qa(arts, sample_pairs=800):
    lens = [sum(len(x) for h, ps in a["body"] for x in ps) for a in arts]
    gs = [grams(a["title"] + "".join(x for h, ps in a["body"] for x in ps)) for a in arts]
    rnd = random.Random(20261231)
    js = []
    for _ in range(sample_pairs):
        i, j = rnd.sample(range(len(gs)), 2)
        js.append(len(gs[i] & gs[j]) / max(1, len(gs[i] | gs[j])))
    js.sort()
    txt = "\n".join(plain(a) for a in arts)
    banned = {w: txt.count(w) for w in BANNED if txt.count(w)}
    kw_miss_title = sum(1 for a in arts if a["kw"] not in a["title"])
    kw_miss_first = sum(1 for a in arts if a["kw"] not in a["body"][0][1][0])
    rep = dict(count=len(arts), avg_chars=round(sum(lens) / max(1, len(lens)), 1), min_chars=min(lens), max_chars=max(lens),
               title_max=max(len(a["title"]) for a in arts), title_min=min(len(a["title"]) for a in arts),
               desc_min=min(len(a["desc"]) for a in arts), desc_max=max(len(a["desc"]) for a in arts),
               titles_unique=len({a["title"] for a in arts}), slugs_unique=len({a["slug"] for a in arts}),
               descs_unique=len({a["desc"] for a in arts}),
               jaccard_median=round(js[len(js) // 2], 3), jaccard_p90=round(js[int(len(js) * 0.9)], 3),
               jaccard_max=round(js[-1], 3), banned=banned,
               kw_miss_title=kw_miss_title, kw_miss_first=kw_miss_first,
               by_cat=dict(collections.Counter(a["cat"] for a in arts)),
               note_ok=sum(1 for a in arts if REQUIRED_NOTE in plain(a)))
    return rep


def main():
    count, date, write = 20000, "2026-12-31", True
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--count":
            count = int(args[i + 1])
        if a == "--date":
            date = args[i + 1]
        if a == "--no-write":
            write = False
    t0 = time.time()
    recs, counts = X.select(count)
    print("keywords selected:", len(recs), counts, "%.1fs" % (time.time() - t0))
    arts, seen_slug, seen_title = [], set(), set()
    skipped = 0
    for i, r in enumerate(recs):
        a = X.make_article(r, i, date)
        if not a or a["slug"] in seen_slug or a["title"] in seen_title:
            skipped += 1
            continue
        seen_slug.add(a["slug"])
        seen_title.add(a["title"])
        arts.append(a)
    # 补齐数量（若有个别被跳过，就从剩余候选里续取）
    print("articles:", len(arts), "skipped:", skipped, "gen %.1fs" % (time.time() - t0))
    rep = qa(arts)
    rep.update(dict(date=date, skipped=skipped, elapse_s=round(time.time() - t0, 1)))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    if not write:
        return
    os.makedirs(ARCHIVE, exist_ok=True)
    for f in os.listdir(ARCHIVE):
        if f.startswith("news-") and f.endswith(".json.gz"):
            os.remove(os.path.join(ARCHIVE, f))
    shards = []
    for i in range(0, len(arts), SHARD):
        fn = "news-%02d.json.gz" % (i // SHARD + 1)
        data = json.dumps(arts[i:i + SHARD], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fp = os.path.join(ARCHIVE, fn)
        with gzip.open(fp, "wb", compresslevel=9) as f:
            f.write(data)
        shards.append(dict(file=fn, count=len(arts[i:i + SHARD]), bytes=os.path.getsize(fp)))
    idx = dict(count=len(arts), date=date, shard_size=SHARD, shards=shards, updated=date)
    json.dump(idx, open(os.path.join(ARCHIVE, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(rep, open(os.path.join(TOOLS, "bulk_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("archive shards:", len(shards), "total gz bytes:", sum(s["bytes"] for s in shards), "%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
