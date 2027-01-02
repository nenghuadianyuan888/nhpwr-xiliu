# -*- coding: utf-8 -*-
"""输出仍需继续发布的平台数量（第 1 行）与明细（第 2 行），供 workflow 判断是否 re-dispatch。

目标条数优先取平台注册表 api_platforms.json 的 target 字段，缺省回退环境变量 PER_TARGET。
chase=false 的平台不单独为它续跑；文章池已耗尽的平台也不再续跑。
"""
import json, os, re
from collections import Counter

l = json.load(open('tools/backlinks_extra.json', encoding='utf-8'))
r = json.load(open('tools/api_platforms.json', encoding='utf-8'))
c = Counter(x.get('platform') for x in l)
used = {}
for x in l:
    used.setdefault(x.get('platform'), set()).add(x.get('note'))

urls = []
for i in range(1, 7):
    p = 'docs/sitemap-%d.xml' % i
    if os.path.exists(p):
        urls += re.findall(r'<loc>([^<]+)</loc>', open(p, encoding='utf-8', errors='ignore').read())
pool = set(u for u in urls if '/news/' in u and u.endswith('.html'))

default_t = int(os.environ.get('PER_TARGET', '10000'))
need = []
detail = {}
for k, v in r.items():
    if k.startswith('_') or not isinstance(v, dict) or not v.get('enabled'):
        continue
    cnt = c.get(k, 0)
    t = int(v.get('target') or default_t)
    left = len(pool - used.get(k, set()))
    detail[k] = {'count': cnt, 'target': t, 'pool_left': left, 'chase': v.get('chase') is not False}
    if v.get('chase') is False:
        continue
    if cnt >= t or left <= 0:
        continue
    need.append(k)
print(len(need))
print('pending:', detail, flush=True)
