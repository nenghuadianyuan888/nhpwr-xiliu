# -*- coding: utf-8 -*-
"""xiliu.nhpwr.com API 外链批量发布 worker（GitHub Actions 运行，断点续跑）。

- 读取 tools/api_platforms.json 平台注册表（enabled 的平台参与轮转；verified=null 的候选自动试发+索引性检查后决定去留）
- 读取 tools/backlinks_extra.json 台账（(platform,note) 去重，避免重复发布同一篇文章）
- 状态（telegraph token / 平台冷却 / 计数）写 tools/backlinks_bulk_state.json
用法: python3 tools/backlink_api_bulk.py --seconds 540 --max-pages 800 --target 10000
"""
import argparse, html, json, os, random, re, subprocess, sys, time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
STATE_F = os.path.join(ROOT, 'tools', 'backlinks_bulk_state.json')
REG_F = os.path.join(ROOT, 'tools', 'api_platforms.json')
BASE = 'https://xiliu.nhpwr.com'
AUTHOR = 'Jinan Nenghua Electromechanical Equipment Co., Ltd.'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
S = requests.Session()
S.headers.update({'User-Agent': UA})


def load_json(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def save_json(p, obj):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ---------------- 文章池 ----------------
def load_news():
    urls = []
    for i in range(1, 7):
        p = os.path.join(DOCS, 'sitemap-%d.xml' % i)
        if os.path.exists(p):
            urls += re.findall(r'<loc>([^<]+)</loc>', open(p, encoding='utf-8', errors='ignore').read())
    out = []
    for u in urls:
        if '/news/' in u and u.endswith('.html'):
            out.append(u)
    return out


def meta(u):
    slug = u.rsplit('/', 1)[-1][:-5]
    p = os.path.join(DOCS, 'news', slug + '.html')
    title = desc = ''
    if os.path.exists(p):
        t = open(p, encoding='utf-8', errors='ignore').read(200000)
        m = re.search(r'<title>([^<]+)</title>', t)
        d = re.search(r'<meta name="description" content="([^"]+)"', t)
        if m:
            title = html.unescape(m.group(1)).split('_能华机电')[0].strip()
        if d:
            desc = html.unescape(d.group(1)).strip()
    title = title or '系留无人机地面电源选型与维护'
    desc = desc or ('%s：系留无人机地面电源 DC 0–2000V 与机载 DC-DC 电源 DC 0–1000V 的选型与配置说明。' % title)
    return title, desc


def build_text(u, title, desc):
    return '\n'.join([
        title, '=' * 30, desc, '',
        '围绕「%s」，本文从工程选型、系统配置与现场维护三个角度梳理，便于应急照明、通信中继、消防救援、电力巡检与安防值守等场景的工程师判断地面系留电源与机载电源的配套关系。' % title, '',
        '济南能华机电提供地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW）与机载 DC-DC 电源 DC 0–1000V（3–40kW），支持恒压恒流、RS485/CAN/以太网监控与并机扩容；具体参数以项目技术协议、研发确认书与出厂检验报告为准。', '',
        '原文： %s' % u,
        '产品中心： %s/product.html' % BASE,
        '官网首页： %s/' % BASE, '',
        '作者：%s  日期：%s' % (AUTHOR, time.strftime('%Y-%m-%d'))])


def build_md(u, title, desc):
    return '\n\n'.join([
        desc,
        '围绕「%s」，本文从工程选型、系统配置与现场维护三个角度梳理，便于应急照明、通信中继、消防救援、电力巡检与安防值守等场景的工程师判断地面系留电源与机载电源的配套关系。' % title,
        '济南能华机电提供地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW）与机载 DC-DC 电源 DC 0–1000V（3–40kW），支持恒压恒流、RS485/CAN/以太网监控与并机扩容；具体参数以项目技术协议、研发确认书与出厂检验报告为准。',
        '原文：[%s](%s)' % (title, u),
        '产品中心：[系留电源产品中心](%s/product.html) ｜ 官网：[济南能华机电系留无人机电源](%s/)' % (BASE, BASE),
        '作者：%s  日期：%s' % (AUTHOR, time.strftime('%Y-%m-%d'))])


def build_blocks(u, title, desc):
    def P(ch):
        return {'tag': 'p', 'children': ch if isinstance(ch, list) else [ch]}
    return [
        P([desc]),
        P(['围绕“%s”这一主题，本文从工程选型、系统配置与现场维护三个角度梳理，便于应急照明、通信中继、消防救援、电力巡检与安防值守等场景的工程师判断地面系留电源与机载电源的配套关系。' % title]),
        P(['济南能华机电提供地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW）与机载 DC-DC 电源 DC 0–1000V（3–40kW），支持恒压恒流、RS485/CAN/以太网监控与并机扩容；具体参数以项目技术协议、研发确认书与出厂检验报告为准。']),
        P(['原文：', {'tag': 'a', 'attrs': {'href': u}, 'children': [title]}]),
        P(['产品中心：', {'tag': 'a', 'attrs': {'href': BASE + '/product.html'}, 'children': ['系留电源产品中心']}, ' ｜ ',
           {'tag': 'a', 'attrs': {'href': BASE + '/'}, 'children': ['济南能华机电系留无人机电源']}])]


# ---------------- 平台 drivers ----------------
def pub_telegraph_proto(name, reg, state, title, desc, u):
    api = reg['api']
    tok = state['tokens'].get(name)
    if not tok:
        try:
            r = S.post(api + '/createAccount', data={'short_name': 'nenghua-xiliu', 'author_name': AUTHOR, 'author_url': BASE + '/'}, timeout=30)
            d = r.json()
        except Exception as e:
            return None, 'createAccount %s' % str(e)[:60], 120
        if not d.get('ok'):
            return None, 'createAccount %s' % str(d)[:80], 600
        tok = d['result']['access_token']
        state['tokens'][name] = tok
    try:
        r = S.post(api + '/createPage', data={'access_token': tok, 'title': title[:200], 'author_name': AUTHOR, 'author_url': BASE + '/',
                                              'content': json.dumps(build_blocks(u, title, desc), ensure_ascii=False)}, timeout=30)
        d = r.json()
    except Exception as e:
        return None, 'createPage %s' % str(e)[:60], 60
    if not d.get('ok'):
        err = str(d.get('error'))
        m = re.search(r'FLOOD_WAIT_(\d+)', err)
        return None, err[:80], (int(m.group(1)) + 30) if m else 60
    return d['result']['url'], None, 0


def pub_glanote_json(name, reg, state, title, desc, u):
    try:
        r = S.post(reg['api'], json={'title': title[:120], 'content': build_md(u, title, desc)}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    if r.status_code in (200, 201):
        url = (r.json() or {}).get('url', '')
        if url.startswith('http'):
            return url, None, 0
    wait = 600
    if r.status_code == 429:
        try:
            wait = int(r.json().get('retry_after', 600)) + 10
        except Exception:
            pass
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), wait


def pub_form_dpaste(name, reg, state, title, desc, u):
    try:
        r = S.post(reg['api'], data={'content': build_text(u, title, desc), 'expiry_days': 365, 'title': title[:100]}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url if url.endswith('.txt') else url + '.txt', None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_multipart_file(name, reg, state, title, desc, u):
    try:
        body = build_text(u, title, desc).encode('utf-8')
        r = S.post(reg['api'], files={'file': ('xiliu-%s-%s.txt' % (time.strftime('%m%d%H%M%S'), random.randint(100, 999)), body, 'text/plain')}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code == 200 and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_text_post(name, reg, state, title, desc, u):
    try:
        r = S.post(reg['api'], data=build_text(u, title, desc).encode('utf-8'), headers={'Content-Type': 'text/plain; charset=utf-8'}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_sharenotes_json(name, reg, state, title, desc, u):
    try:
        r = S.post(reg['api'], json={'content': build_text(u, title, desc)}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


DRIVERS = {
    'telegraph_proto': pub_telegraph_proto,
    'glanote_json': pub_glanote_json,
    'form_dpaste': pub_form_dpaste,
    'multipart_file': pub_multipart_file,
    'text_post': pub_text_post,
    'sharenotes_json': pub_sharenotes_json,
}


def check_page(url):
    """返回 (status_ok, has_domain, noindex)"""
    try:
        g = S.get(url, timeout=30)
    except Exception:
        return False, False, False
    t = g.text or ''
    noindex = bool(re.search(r'<meta[^>]+name=["\']?robots["\']?[^>]+noindex', t, re.I)) or ('noindex' in (g.headers.get('x-robots-tag') or '').lower())
    return g.status_code == 200, ('xiliu.nhpwr.com' in t), noindex


def autoverify(name, reg, state, pool):
    fn = DRIVERS.get(reg.get('driver'))
    if not fn:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'no driver'
        return
    u = pool[random.randrange(len(pool))]
    title, desc = meta(u)
    url, err, wait = fn(name, reg, state, title, desc, u)
    if not url:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'test publish failed: %s' % (err or '')
        print('[verify] %s -> DISABLED (%s)' % (name, (err or '')[:60]), flush=True)
        return
    ok, has, noindex = check_page(url)
    if not ok or not has:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'test page unusable %s' % url
        print('[verify] %s -> DISABLED (page check %s %s)' % (name, ok, has), flush=True)
        return
    if noindex:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'page meta robots noindex'
        print('[verify] %s -> DISABLED (noindex) %s' % (name, url), flush=True)
        return
    reg['verified'] = True
    reg['enabled'] = True
    print('[verify] %s -> ENABLED %s' % (name, url), flush=True)


def git_sync(total):
    """长跑检查点：把台账/状态/注册表提交并推回 main（失败不影响发布）。"""
    try:
        subprocess.run(['git', 'config', 'user.name', 'nh-bot'], cwd=ROOT, timeout=20)
        subprocess.run(['git', 'config', 'user.email', 'bot@nhpwr.com'], cwd=ROOT, timeout=20)
        files = ['tools/backlinks_extra.json', 'tools/backlinks_bulk_state.json', 'tools/api_platforms.json']
        subprocess.run(['git', 'add'] + files, cwd=ROOT, timeout=60)
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0:
            return
        subprocess.run(['git', 'commit', '-q', '-m', 'api backlinks bulk %s total=%d' % (time.strftime('%FT%TZ', time.gmtime()), total)], cwd=ROOT, timeout=60)
        for _ in range(3):
            subprocess.run(['git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'main'], cwd=ROOT, timeout=90)
            p = subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main'], cwd=ROOT, timeout=90)
            if p.returncode == 0:
                print('[git] checkpoint pushed total=%d' % total, flush=True)
                return
            time.sleep(5)
        print('[git] push failed total=%d' % total, flush=True)
    except Exception as e:
        print('[git] sync err %s' % str(e)[:80], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seconds', type=int, default=540)
    ap.add_argument('--max-pages', type=int, default=800)
    ap.add_argument('--target', type=int, default=10000)
    a = ap.parse_args()

    ledger = load_json(LEDGER, [])
    state = load_json(STATE_F, {})
    state.setdefault('tokens', {})
    state.setdefault('cooldown', {})
    state.setdefault('counts', {})
    state.setdefault('rr', 0)
    state.setdefault('ptr', {})
    reg = load_json(REG_F, {})

    pool = load_news()
    if not pool:
        print('no articles'); sys.exit(0)
    random.Random(int(time.time()) // 300).shuffle(pool)
    used = {(x.get('platform'), x.get('note')) for x in ledger}
    used_by_plat = {}
    for p, n in used:
        used_by_plat.setdefault(p, set()).add(n)

    def next_article(pname):
        usedp = used_by_plat.setdefault(pname, set())
        i = state['ptr'].get(pname, 0)
        while i < len(pool):
            u = pool[i]
            i += 1
            if u not in usedp:
                state['ptr'][pname] = i
                return u
        return None

    # 自动验证未验证的平台候选
    changed_reg = False
    for name, r in reg.items():
        if name.startswith('_') or not isinstance(r, dict):
            continue
        if r.get('verified') is None:
            autoverify(name, r, state, pool)
            changed_reg = True
            if r.get('enabled'):
                state['cooldown'].setdefault(name, 0)
    if changed_reg:
        save_json(REG_F, reg)

    plats = [k for k, v in reg.items() if isinstance(v, dict) and not k.startswith('_') and v.get('enabled') and DRIVERS.get(v.get('driver'))]
    print('enabled platforms:', plats, 'ledger:', len(ledger), 'target:', a.target, flush=True)
    if len(ledger) >= a.target:
        print('target already reached', flush=True)
        return

    start = time.time()
    end = start + a.seconds
    made = 0
    dirty = 0
    fails = 0
    while time.time() < end and len(ledger) < a.target and made < a.max_pages:
        now = time.time()
        order = plats[state['rr'] % len(plats):] + plats[:state['rr'] % len(plats)]
        pick = None
        for p in order:
            if state['cooldown'].get(p, 0) <= now:
                pick = p
                break
        if pick is None:
            waits = [state['cooldown'].get(p, 0) - now for p in plats if state['cooldown'].get(p, 0) > now]
            sl = min(45, max(2, min(waits) if waits else 10))
            time.sleep(sl)
            continue
        state['rr'] = (plats.index(pick) + 1) % len(plats)
        r = reg[pick]
        u = next_article(pick)
        if not u:
            state['cooldown'][pick] = time.time() + 86400
            print('exhausted pool for', pick, flush=True)
            continue
        title, desc = meta(u)
        url, err, wait = DRIVERS[r['driver']](pick, r, state, title, desc, u)
        if not url:
            fails += 1
            state['cooldown'][pick] = time.time() + max(30, wait or 60)
            print('FAIL %s: %s (cooldown %ss)' % (pick, (err or '')[:90], max(30, wait or 60)), flush=True)
            save_json(STATE_F, state)
            continue
        fails = 0
        ok, has, noindex = check_page(url)
        ledger.append({'platform': pick, 'url': url, 'title': title, 'link_ok': bool(ok and has), 'note': u, 'date': time.strftime('%Y-%m-%d')})
        used_by_plat.setdefault(pick, set()).add(u)
        state['counts'][pick] = state['counts'].get(pick, 0) + 1
        made += 1
        dirty += 1
        print('OK[%d/%d] %s %s' % (len(ledger), a.target, pick, url), flush=True)
        if dirty >= 5:
            save_json(LEDGER, ledger)
            save_json(STATE_F, state)
            dirty = 0
        if made % 150 == 0:
            save_json(LEDGER, ledger)
            save_json(STATE_F, state)
            git_sync(len(ledger))
        time.sleep(float(r.get('interval', 2.0)))
    save_json(LEDGER, ledger)
    save_json(STATE_F, state)
    print('DONE made=%d ledger=%d elapsed=%ds' % (made, len(ledger), int(time.time() - start)), flush=True)


if __name__ == '__main__':
    main()
