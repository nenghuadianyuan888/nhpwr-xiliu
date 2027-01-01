# -*- coding: utf-8 -*-
"""xiliu.nhpwr.com API 外链发布：dpaste.com / envs.sh（云主机可达的纯文本直出平台）。

用法: python3 tools/backlink_publish_api.py dpaste 10
      python3 tools/backlink_publish_api.py envs 10
结果写入 tools/backlinks_extra.json（与 Windows 端 Telegraph/graph.org 台账同结构）。
"""
import json, os, random, re, sys, time, html, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
BASE = 'https://xiliu.nhpwr.com'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
S = requests.Session()
S.headers.update({'User-Agent': UA})

plat = (sys.argv[1] if len(sys.argv) > 1 else 'dpaste').lower()
N = int(sys.argv[2]) if len(sys.argv) > 2 else 5

ledger = json.load(open(LEDGER, encoding='utf-8')) if os.path.exists(LEDGER) else []
used = {x.get('note') for x in ledger if x.get('note')}

# 从本地 sitemap 收集文章 URL
sm = []
for i in range(1, 6):
    p = os.path.join(DOCS, 'sitemap-%d.xml' % i)
    if os.path.exists(p):
        sm += re.findall(r'<loc>([^<]+)</loc>', open(p, encoding='utf-8').read())
news = [u for u in sm if '/news/' in u and u.endswith('.html') and u not in used]
random.seed(20270107 + (0 if plat == 'dpaste' else 1))
random.shuffle(news)
picked, seen = [], {}
for u in news:
    suf = u.rsplit('-', 1)[-1].replace('.html', '')
    if seen.get(suf, 0) >= 5:
        continue
    seen[suf] = seen.get(suf, 0) + 1
    picked.append(u)
    if len(picked) >= N:
        break
print('pool', len(news), 'picked', len(picked), flush=True)


def meta(u):
    slug = u.rsplit('/', 1)[-1][:-5]
    p = os.path.join(DOCS, 'news', slug + '.html')
    title, desc = '', ''
    if os.path.exists(p):
        t = open(p, encoding='utf-8', errors='ignore').read()
        m = re.search(r'<title>([^<]+)</title>', t)
        d = re.search(r'<meta name="description" content="([^"]+)"', t)
        if m:
            title = html.unescape(m.group(1)).split('_能华机电')[0].strip()
        if d:
            desc = html.unescape(d.group(1)).strip()
    title = title or '系留无人机地面电源选型与维护'
    desc = desc or ('%s：系留无人机地面电源 DC 0–2000V 与机载电源 DC 0–1000V 的选型、配置与维护说明。' % title)
    return title, desc


def build(u, title, desc):
    L = []
    L.append(title)
    L.append('=' * 40)
    L.append(desc)
    L.append('')
    L.append('围绕「%s」，本文从工程选型、系统配置与现场维护三个角度梳理，便于应急照明、通信中继、消防救援、电力巡检与安防值守等场景的工程师判断地面系留电源与机载电源的配套关系。' % title)
    L.append('')
    L.append('济南能华机电提供地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW）与机载 DC-DC 电源 DC 0–1000V（3–40kW），支持恒压恒流、RS485/CAN/以太网监控与并机扩容；具体参数以项目技术协议、研发确认书与出厂检验报告为准。')
    L.append('')
    L.append('原文： %s' % u)
    L.append('产品中心： %s/product.html' % BASE)
    L.append('官网首页： %s/' % BASE)
    L.append('')
    L.append('作者：Jinan Nenghua Electromechanical Equipment Co., Ltd.  日期：%s' % time.strftime('%Y-%m-%d'))
    return '\n'.join(L)


made = 0
for u in picked:
    if made >= N:
        break
    title, desc = meta(u)
    body = build(u, title, desc)
    try:
        if plat == 'dpaste':
            r = S.post('https://dpaste.com/api/v2/', data={'content': body, 'expiry_days': 365, 'title': title[:100]}, timeout=40)
            url = r.text.strip()
            if r.status_code not in (200, 201) or not url.startswith('http'):
                print('ERR dpaste', r.status_code, r.text[:120], flush=True)
                time.sleep(3)
                continue
            url = url + '.txt' if not url.endswith('.txt') else url
        elif plat == 'envs':
            r = S.post('https://envs.sh', files={'file': ('xiliu-%s.txt' % time.strftime('%H%M%S'), body.encode('utf-8'), 'text/plain')}, timeout=40)
            url = r.text.strip()
            if r.status_code != 200 or not url.startswith('http'):
                print('ERR envs', r.status_code, r.text[:120], flush=True)
                time.sleep(3)
                continue
        elif plat == 'glanote':
            # glanote.com：POST JSON {title, content(markdown)}，每 IP 每小时约 10 篇
            md = '\n\n'.join([
                desc,
                '围绕「%s」，本文从工程选型、系统配置与现场维护三个角度梳理，便于应急照明、通信中继、消防救援、电力巡检与安防值守等场景的工程师判断地面系留电源与机载电源的配套关系。' % title,
                '济南能华机电提供地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW）与机载 DC-DC 电源 DC 0–1000V（3–40kW），支持恒压恒流、RS485/CAN/以太网监控与并机扩容；具体参数以项目技术协议、研发确认书与出厂检验报告为准。',
                '原文：[%s](%s)' % (title, u),
                '产品中心：[系留电源产品中心](%s/product.html) ｜ 官网：[济南能华机电系留无人机电源](%s/)' % (BASE, BASE),
                '作者：Jinan Nenghua Electromechanical Equipment Co., Ltd.  日期：%s' % time.strftime('%Y-%m-%d'),
            ])
            r = S.post('https://glanote.com/api/articles', json={'title': title[:120], 'content': md}, timeout=40)
            if r.status_code not in (200, 201):
                print('ERR glanote', r.status_code, r.text[:150], flush=True)
                if r.status_code == 429:
                    print('glanote rate-limited, stop', flush=True)
                    break
                time.sleep(3)
                continue
            url = r.json().get('url') or ''
            if not url.startswith('http'):
                print('ERR glanote no url', r.text[:150], flush=True)
                continue
        else:
            print('unknown platform', plat)
            sys.exit(1)
    except Exception as e:
        print('EXC', str(e)[:100], flush=True)
        time.sleep(3)
        continue
    ok = False
    try:
        g = S.get(url, timeout=30)
        ok = g.status_code == 200 and 'xiliu.nhpwr.com' in g.text
    except Exception:
        pass
    ledger.append({'platform': plat, 'url': url, 'title': title, 'link_ok': ok, 'note': u, 'date': time.strftime('%Y-%m-%d')})
    json.dump(ledger, open(LEDGER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('OK' if ok else 'NOLINK', url, flush=True)
    made += 1
    time.sleep(2.0)
print('DONE', made, 'total ledger', len(ledger), flush=True)
