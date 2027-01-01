# -*- coding: utf-8 -*-
"""输出仍需继续发布的平台数量（第 1 行）与明细（第 2 行），供 workflow 判断是否 re-dispatch。"""
import json, os
from collections import Counter

l = json.load(open('tools/backlinks_extra.json', encoding='utf-8'))
r = json.load(open('tools/api_platforms.json', encoding='utf-8'))
c = Counter(x.get('platform') for x in l)
t = int(os.environ.get('PER_TARGET', '10000'))
need = [k for k, v in r.items() if isinstance(v, dict) and not k.startswith('_') and v.get('enabled') and c.get(k, 0) < t]
print(len(need))
print('pending:', {k: c.get(k, 0) for k in need}, flush=True)
