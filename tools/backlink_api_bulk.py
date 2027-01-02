# -*- coding: utf-8 -*-
"""xiliu.nhpwr.com API 外链批量发布 worker（GitHub Actions 运行，断点续跑）。

目标：每个「已启用」平台各发布 target（注册表优先级高于 --per-target，缺省 10000）条带本站回链的页面。
- 平台注册表 tools/api_platforms.json（verified=null 的候选先自动试发 + 索引性检查）
- 台账 tools/backlinks_extra.json（(platform, note) 去重，同一平台不重复同一篇文章）
- 状态 tools/backlinks_bulk_state.json（telegraph 类 token 池 / 冷却 / 计数 / 指针）
- 每个平台一个线程并发跑：telegraph/graph.org 用多账号 token 池轮换避开 FLOOD_WAIT，其余平台各自限速
用法: python3 tools/backlink_api_bulk.py --seconds 19800 --per-target 10000
"""
import argparse, html, json, os, random, re, subprocess, sys, threading, time
from collections import Counter

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
LEDGER = os.path.join(ROOT, 'tools', 'backlinks_extra.json')
STATE_F = os.path.join(ROOT, 'tools', 'backlinks_bulk_state.json')
REG_F = os.path.join(ROOT, 'tools', 'api_platforms.json')
BASE = 'https://xiliu.nhpwr.com'
AUTHOR = 'Jinan Nenghua Electromechanical Equipment Co., Ltd.'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
MAX_TOKENS = 8          # 每个 telegraph 协议平台最多自动开多少个账号 token
LOCK = threading.RLock()


def new_session():
    s = requests.Session()
    s.headers.update({'User-Agent': UA})
    return s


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
    return [u for u in urls if '/news/' in u and u.endswith('.html')]


_meta_cache = {}


def meta(u):
    if u in _meta_cache:
        return _meta_cache[u]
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
    _meta_cache[u] = (title, desc)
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


# ---------------- drivers（非 telegraph 协议） ----------------
def pub_glanote_json(s, reg, title, desc, u):
    try:
        r = s.post(reg['api'], json={'title': title[:120], 'content': build_md(u, title, desc)}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    if r.status_code in (200, 201):
        url = (r.json() or {}).get('url', '')
        if url.startswith('http'):
            return url, None, 0
    wait = 600
    if r.status_code == 429:
        try:
            wait = int(r.json().get('retry_after', 600)) + 15
        except Exception:
            pass
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), wait


def pub_form_dpaste(s, reg, title, desc, u):
    try:
        r = s.post(reg['api'], data={'content': build_text(u, title, desc), 'expiry_days': 365, 'title': title[:100]}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url if url.endswith('.txt') else url + '.txt', None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_multipart_file(s, reg, title, desc, u):
    try:
        body = build_text(u, title, desc).encode('utf-8')
        r = s.post(reg['api'], files={'file': ('xiliu-%s-%s.txt' % (time.strftime('%m%d%H%M%S'), random.randint(100, 999)), body, 'text/plain')}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code == 200 and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_text_post(s, reg, title, desc, u):
    try:
        r = s.post(reg['api'], data=build_text(u, title, desc).encode('utf-8'), headers={'Content-Type': 'text/plain; charset=utf-8'}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


def pub_sharenotes_json(s, reg, title, desc, u):
    try:
        r = s.post(reg['api'], json={'content': build_text(u, title, desc)}, timeout=40)
    except Exception as e:
        return None, str(e)[:60], 60
    url = r.text.strip()
    if r.status_code in (200, 201) and url.startswith('http') and ' ' not in url:
        return url, None, 0
    return None, 'HTTP %s %s' % (r.status_code, r.text[:80]), 300 if r.status_code == 429 else 60


DRIVERS = {
    'glanote_json': pub_glanote_json,
    'form_dpaste': pub_form_dpaste,
    'multipart_file': pub_multipart_file,
    'text_post': pub_text_post,
    'sharenotes_json': pub_sharenotes_json,
}


def tt_create(s, api):
    try:
        r = s.post(api + '/createAccount', data={'short_name': 'nenghua-xiliu', 'author_name': AUTHOR, 'author_url': BASE + '/'}, timeout=30)
        d = r.json()
    except Exception:
        return None
    if d.get('ok'):
        return d['result']['access_token']
    return None


def tt_page(s, api, tok, title, blocks):
    try:
        r = s.post(api + '/createPage', data={'access_token': tok, 'title': title[:200], 'author_name': AUTHOR, 'author_url': BASE + '/',
                                              'content': json.dumps(blocks, ensure_ascii=False)}, timeout=30)
        d = r.json()
    except Exception as e:
        return None, 'exception %s' % str(e)[:50], 30
    if d.get('ok'):
        return d['result']['url'], None, 0
    err = str(d.get('error'))
    m = re.search(r'FLOOD_WAIT_(\d+)', err)
    return None, err[:80], (int(m.group(1)) + 20) if m else 30


def check_page(s, url):
    try:
        g = s.get(url, timeout=30)
    except Exception:
        return False, False, False
    t = g.text or ''
    noindex = bool(re.search(r'<meta[^>]+name=["\']?robots["\']?[^>]+noindex', t, re.I)) or ('noindex' in (g.headers.get('x-robots-tag') or '').lower())
    return g.status_code == 200, ('xiliu.nhpwr.com' in t), noindex


# ---------------- 共享状态 ----------------
class Ctx:
    def __init__(self, per_target, deadline, max_pages):
        self.per_target = per_target
        self.deadline = deadline
        self.max_pages = max_pages
        self.ledger = load_json(LEDGER, [])
        self.state = load_json(STATE_F, {})
        for k, v in (('tokens', {}), ('token_cd', {}), ('cooldown', {}), ('ptr', {})):
            self.state.setdefault(k, v)
        self.reg = load_json(REG_F, {})
        self.pool = load_news()
        random.Random(int(time.time()) // 300).shuffle(self.pool)
        self.counts = Counter(x.get('platform') for x in self.ledger)
        self.used = {}
        for x in self.ledger:
            self.used.setdefault(x.get('platform'), set()).add(x.get('note'))
        self.run_made = 0
        self.dirty = 0
        self.lock = LOCK
        self.plats = [k for k, v in self.reg.items() if isinstance(v, dict) and not k.startswith('_') and v.get('enabled')
                      and (v.get('driver') == 'telegraph_proto' or v.get('driver') in DRIVERS)]

    def target(self, pname):
        return int(self.reg.get(pname, {}).get('target') or self.per_target)

    def next_article(self, pname):
        usedp = self.used.setdefault(pname, set())
        i = self.state['ptr'].get(pname, 0)
        while i < len(self.pool):
            u = self.pool[i]
            i += 1
            if u not in usedp:
                self.state['ptr'][pname] = i
                return u
        self.state['ptr'][pname] = i
        return None

    def flush(self, force=False):
        with self.lock:
            if not force and self.dirty < 8:
                return
            save_json(LEDGER, self.ledger)
            save_json(STATE_F, self.state)
            self.dirty = 0

    def record(self, pname, url, title, u, ok):
        with self.lock:
            self.ledger.append({'platform': pname, 'url': url, 'title': title, 'link_ok': bool(ok), 'note': u, 'date': time.strftime('%Y-%m-%d')})
            self.used.setdefault(pname, set()).add(u)
            self.counts[pname] += 1
            self.run_made += 1
            self.dirty += 1
            n = self.counts[pname]
            tot = len(self.ledger)
        print('OK[%s %d/%d] %s (ledger %d)' % (pname, n, self.target(pname), url, tot), flush=True)
        self.flush()


def autoverify(ctx, name, reg):
    if reg.get('driver') == 'telegraph_proto':
        s = new_session()
        api = reg['api']
        tok = tt_create(s, api)
        if not tok:
            reg['verified'] = True
            reg['enabled'] = False
            reg['reason'] = 'createAccount failed'
            return
        ctx.state['tokens'].setdefault(name, [])
        if isinstance(ctx.state['tokens'][name], str):
            ctx.state['tokens'][name] = [ctx.state['tokens'][name]]
        if tok not in ctx.state['tokens'][name]:
            ctx.state['tokens'][name].append(tok)
        reg['verified'] = True
        reg['enabled'] = True
        return
    fn = DRIVERS.get(reg.get('driver'))
    if not fn:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'no driver'
        return
    s = new_session()
    u = ctx.pool[random.randrange(len(ctx.pool))]
    title, desc = meta(u)
    url, err, wait = fn(s, reg, title, desc, u)
    if not url:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'test publish failed: %s' % (err or '')
        print('[verify] %s -> DISABLED (%s)' % (name, (err or '')[:60]), flush=True)
        return
    ok, has, noindex = check_page(s, url)
    if not ok or not has:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'test page unusable %s' % url
        return
    if noindex:
        reg['verified'] = True
        reg['enabled'] = False
        reg['reason'] = 'page meta robots noindex'
        print('[verify] %s -> DISABLED (noindex)' % name, flush=True)
        return
    reg['verified'] = True
    reg['enabled'] = True
    print('[verify] %s -> ENABLED %s' % (name, url), flush=True)


def pick_token(ctx, name, api, s):
    """返回 (token or None, wait_seconds)"""
    with ctx.lock:
        toks = ctx.state['tokens'].get(name)
        if isinstance(toks, str):
            toks = [toks]
            ctx.state['tokens'][name] = toks
        if toks is None:
            toks = []
            ctx.state['tokens'][name] = toks
        cd = ctx.state['token_cd'].setdefault(name, {})
        now = time.time()
        for t in toks:
            if cd.get(t, 0) <= now:
                return t, 0
        if len(toks) >= MAX_TOKENS:
            t = min(toks, key=lambda x: cd.get(x, 0))
            return None, max(1, min(60, cd.get(t, 0) - now))
    tok = tt_create(s, api)
    if tok:
        with ctx.lock:
            ctx.state['tokens'].setdefault(name, []).append(tok)
        print('[token] %s new account created (total %d)' % (name, len(ctx.state['tokens'][name])), flush=True)
        return tok, 0
    return None, 20


def platform_thread(ctx, name, reg, stats):
    s = new_session()
    is_tt = reg.get('driver') == 'telegraph_proto'
    interval = float(reg.get('interval', 1.5))
    api = reg.get('api')
    consecutive_fail = 0
    while time.time() < ctx.deadline:
        with ctx.lock:
            if ctx.counts[name] >= ctx.target(name):
                print('[done] %s reached %d' % (name, ctx.counts[name]), flush=True)
                return
            if ctx.run_made >= ctx.max_pages:
                return
        now = time.time()
        cd = ctx.state['cooldown'].get(name, 0)
        if cd > now:
            time.sleep(min(30, max(1, cd - now)))
            continue
        with ctx.lock:
            u = ctx.next_article(name)
        if not u:
            print('[exhausted] %s article pool used up' % name, flush=True)
            return
        title, desc = meta(u)
        if is_tt:
            tok, wait = pick_token(ctx, name, api, s)
            if not tok:
                time.sleep(min(wait, 30))
                continue
            blocks = build_blocks(u, title, desc)
            url, err, w = tt_page(s, api, tok, title, blocks)
            if not url:
                if 'FLOOD' in (err or '') or w > 60:
                    with ctx.lock:
                        ctx.state['token_cd'].setdefault(name, {})[tok] = time.time() + w
                    print('[flood] %s token cooled %ss' % (name, w), flush=True)
                else:
                    consecutive_fail += 1
                    time.sleep(min(30, 2 * consecutive_fail))
                continue
        else:
            url, err, w = DRIVERS[reg['driver']](s, reg, title, desc, u)
            if not url:
                consecutive_fail += 1
                with ctx.lock:
                    ctx.state['cooldown'][name] = time.time() + max(30, w or 60)
                print('FAIL %s: %s (cooldown %ss)' % (name, (err or '')[:80], max(30, w or 60)), flush=True)
                continue
        consecutive_fail = 0
        ok, has, noindex = check_page(s, url)
        if noindex:
            with ctx.lock:
                ctx.state['cooldown'][name] = time.time() + 6 * 3600
            print('NOINDEX %s -> cooldown 6h' % name, flush=True)
            continue
        ctx.record(name, url, title, u, ok and has)
        time.sleep(interval)
    stats[name] = 'timeup'


def git_sync(total):
    try:
        subprocess.run(['git', 'config', 'user.name', 'nh-bot'], cwd=ROOT, timeout=20)
        subprocess.run(['git', 'config', 'user.email', 'bot@nhpwr.com'], cwd=ROOT, timeout=20)
        files = ['tools/backlinks_extra.json', 'tools/backlinks_bulk_state.json', 'tools/api_platforms.json']
        subprocess.run(['git', 'add'] + files, cwd=ROOT, timeout=60)
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0:
            return
        subprocess.run(['git', 'commit', '-q', '-m', 'api backlinks bulk %s total=%d' % (time.strftime('%FT%TZ', time.gmtime()), total)], cwd=ROOT, timeout=90)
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
    ap.add_argument('--max-pages', type=int, default=10000000)
    ap.add_argument('--per-target', type=int, default=10000)
    ap.add_argument('--checkpoint', type=int, default=900, help='seconds between git checkpoints')
    a = ap.parse_args()

    ctx = Ctx(a.per_target, time.time() + a.seconds, a.max_pages)

    # 未验证候选自动验证
    changed = False
    for name, r in ctx.reg.items():
        if name.startswith('_') or not isinstance(r, dict):
            continue
        if r.get('verified') is None:
            autoverify(ctx, name, r)
            changed = True
    if changed:
        save_json(REG_F, ctx.reg)
        ctx.plats = [k for k, v in ctx.reg.items() if isinstance(v, dict) and not k.startswith('_') and v.get('enabled')
                     and (v.get('driver') == 'telegraph_proto' or v.get('driver') in DRIVERS)]
    print('enabled:', ctx.plats, flush=True)
    print('counts:', dict(ctx.counts), 'ledger:', len(ctx.ledger), 'per_target:', a.per_target, flush=True)

    pending = [p for p in ctx.plats if ctx.counts[p] < ctx.target(p)]
    if not pending:
        print('all platforms reached target', flush=True)
        return
    print('targets:', {p: ctx.target(p) for p in pending}, flush=True)

    threads, stats = [], {}
    for name in pending:
        t = threading.Thread(target=platform_thread, args=(ctx, name, ctx.reg[name], stats), daemon=True)
        t.start()
        threads.append(t)

    last_cp = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(5)
        with ctx.lock:
            if ctx.run_made >= a.max_pages:
                break
        if time.time() - last_cp >= a.checkpoint:
            last_cp = time.time()
            ctx.flush(force=True)
            git_sync(len(ctx.ledger))
    ctx.flush(force=True)
    git_sync(len(ctx.ledger))
    print('DONE run_made=%d ledger=%d counts=%s' % (ctx.run_made, len(ctx.ledger), dict(ctx.counts)), flush=True)


if __name__ == '__main__':
    main()
