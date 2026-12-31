#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动探测免登录免费目录站并追加到外链提交队列（tools/backlinks.json）。

流程：
  1) 抓取种子列表页（DirectoryCritic 等免费目录导航站）→ 提取外链域名
  2) 与已入队（backlinks.json）、已探测（backlinks_discovered.json）做域名去重
  3) 逐个探测：打开首页 → 找「提交/添加网址」链接（或猜常见提交路径）→ 解析 <form>
  4) 过滤：只收 POST 表单、需含网址字段、无密码框/无验证码（reCAPTCHA/Turnstile/hCaptcha 直接跳过）
  5) 自动把字段映射为 $url/$title/$name/$desc/$email 等占位值，写入 backlinks.json（auto=true，冷却 7 天）
  6) 探测结果（含被拒原因）落盘 tools/backlinks_discovered.json，后续运行不再重复探测

用法：python3 tools/backlink_discover.py [--limit 10] [--workers 8] [--dry-run] [--seed URL ...] [--no-seeds]
每天由 GitHub Actions（daily-backlink）先探测再提交；新站由 daily_backlink.py 尝试提交，失败达 3 次自动跳过。
"""
import os, re, sys, json, time, datetime, urllib.request, urllib.parse, urllib.error, html as H
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

SEEDS = [
    "https://www.directorycritic.com/free-directory-list.html",
    "https://www.directorycritic.com/free-directory-list.html?sort=points&pg=2",
    "https://www.directorycritic.com/free-directory-list.html?sort=points&pg=3",
    "https://www.directorycritic.com/free-directory-list.html?sort=points&pg=4",
    "https://launchdirectories.com/free-web-directories",
    "https://blog.ekaasha.com/directory-submission-sites/",
    "https://wheretosubmit.org/guides/directory-submission-sites",
    "https://theguidex.com/insights/directory-submission-sites",
    "https://wheretosubmit.org/c/free",
    "https://www.directorycritic.com/business-directory-list.html",
    "https://www.directorycritic.com/shopping-directory-list.html",
    "https://www.directorycritic.com/seo-directory-list.html",
    "https://www.directorycritic.com/deep-links-directory-list.html",
    "https://www.rgbwebtech.com/seo-checklist/tag/list-of-free-directory-submission-sites-for-seo",
    "https://bloghints.com/free-directory-list.php",
    "https://bloghints.com/instant-approval-directory-list.php",
    "https://bloghints.com/article-directory-sites-list.php",
    "https://courseunbox.com/blogs/list-of-free-directory-submission-websites",
    "https://seosandwitch.com/high-domain-authority-directory-submission-sites/",
    "https://www.completeconnection.ca/search-engine-submission-sites-list/",
    "https://backlinkbot.ai/blog/directory-submission-sites",
    "https://submitator.com/blog/directory-submission-sites",
]
BARE_RE = re.compile(
    r"(?<![\w./@-])((?:[a-z0-9][a-z0-9-]{0,40}\.)+(?:com|org|net|info|io|co|de|uk|us|biz|cc|me|it|fr|br|in|nl|pl|ru|jp|cn|eu|ca|se|es|ch|at|dk|no|fi|cz|to|xyz|top|site|online|pro|name|tv))(?=[\s<|,)\"\']|$)",
    re.I)
SEED_LIMIT = 120          # 每个种子页最多取多少外链候选
SKIP_HOST_RE = re.compile(
    r"(google|gstatic|facebook|twitter|x\.com|youtube|linkedin|instagram|yelp|foursquare|wikipedia|bing|"
    r"cloudflare|reddit|pinterest|tiktok|apple|amazon|directorycritic|github|wordpress\.org|godaddy|"
    r"namecheap|hostgator|bluehost|medium\.com|blogspot|doubleclick|sharethis|addthis|paypal|"
    r"gravatar|w3\.org|schema\.org|twitter\.com|fb\.com|bit\.ly|goo\.gl|t\.me|wa\.me|ekaasha|"
    r"wordpress\.com|whatsapp|telegram|linkedin|crunchbase|producthunt|startup|vimeo|tumblr)", re.I)
URL_FIELD_RE = re.compile(r"^(url|website|web|site|site_?url|siteurl|domain|link|link_?url|homepage|web_?url|website_?url|your_?url)$", re.I)
TITLE_FIELD_RE = re.compile(r"(title|headline|subject|listing_?title)$", re.I)
NAME_FIELD_RE = re.compile(r"^(name|business_?name|company|company_?name|site_?name|sitename|your_?name|contact_?name)$", re.I)
DESC_FIELD_RE = re.compile(r"(desc|about|details|summary|comment|message|text|info)", re.I)
EMAIL_FIELD_RE = re.compile(r"e-?mail", re.I)
CAPTCHA_RE = re.compile(r"(g-recaptcha|recaptcha|cf-turnstile|turnstile|hcaptcha|solvemedia|captcha)", re.I)
SUBMIT_HREF_RE = re.compile(r"(submit|add[_\-\s]*(url|site|link|website|listing|web)|addurl|suggest[_\-\s]*(url|site|link)|submit[_\-\s]*(url|site|link|website|link|a[_\-\s]?site))", re.I)
SUBMIT_TEXT_RE = re.compile(r"(submit|add\s+(your\s+)?(url|site|website|link)|add\s+listing|add\s+a\s+site|suggest)", re.I)
COMMON_SUBMIT = ["submit.html", "submit.php", "add.html", "add.php", "add-url.html", "addurl.php",
                 "submit-url.html", "submit_site.php", "add-site.html", "addsite.php", "submit/index.html"]
SELECT_PREF = ["business", "company", "manufacturer", "industrial", "general", "web", "internet", "technology", "computers", "shopping", "services"]
SKIP_INPUT_TYPES = {"password", "file", "image", "submit", "button", "reset", "checkbox", "radio"}


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d")


def load(n, d=None):
    p = os.path.join(TOOLS, n)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return d
    return d


def save(n, o):
    json.dump(o, open(os.path.join(TOOLS, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def fetch(url, timeout=15, limit=400000):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(limit)
        ct = r.headers.get("Content-Type", "")
        if "html" not in ct.lower() and raw[:200].lstrip()[:1] not in (b"<",):
            raise ValueError("not html: " + ct[:40])
        return r.geturl(), raw.decode("utf-8", "ignore")


def host_of(url):
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            a = dict(attrs)
            self._href = a.get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, "".join(self._text).strip()))
            self._href = None


class FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.cur = None
        self.in_select = None
        self.in_option = None
        self.opt_val = None
        self.opt_text = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag == "form":
            self.cur = {"action": a.get("action", ""), "method": (a.get("method") or "get").lower(),
                        "inputs": [], "selects": [], "textareas": [], "hidden": 0}
            self.forms.append(self.cur)
        elif self.cur is not None:
            if tag == "input":
                t = (a.get("type") or "text").lower()
                if t in ("password",):
                    self.cur["inputs"].append({"name": a.get("name", ""), "type": t, "value": a.get("value", ""), "required": "required" in a})
                elif t == "hidden":
                    self.cur["hidden"] += 1
                elif t not in SKIP_INPUT_TYPES:
                    self.cur["inputs"].append({"name": a.get("name", ""), "type": t, "value": a.get("value", ""), "required": "required" in a})
            elif tag == "textarea":
                self.cur["textareas"].append({"name": a.get("name", ""), "required": "required" in a})
            elif tag == "select":
                self.in_select = {"name": a.get("name", ""), "options": [], "required": "required" in a}
                self.cur["selects"].append(self.in_select)
            elif tag == "option" and self.in_select is not None:
                self.in_option = True
                self.opt_val = a.get("value", "")
                self.opt_text = []

    def handle_data(self, data):
        if self.in_option:
            self.opt_text.append(data)

    def handle_endtag(self, tag):
        if tag == "option" and self.in_option:
            txt = "".join(self.opt_text).strip()
            self.in_select["options"].append((self.opt_val, txt))
            self.in_option = False
        elif tag == "select":
            self.in_select = None
        elif tag == "form":
            self.cur = None


def parse_forms(html):
    p = FormParser()
    try:
        p.feed(html)
    except Exception:
        pass
    return p.forms


def pick_select(sel):
    """按关键词优先级挑选一个 option 的 value；没有合适项就取第一个非空选项。"""
    opts = [o for o in sel["options"] if (o[0] or "").strip() or (o[1] or "").strip()]
    if not opts:
        return ""
    nm = sel["name"].lower()
    for kw in SELECT_PREF:
        for v, t in opts:
            if kw in (t or "").lower() or kw in (v or "").lower():
                return (v or t).strip()
    for v, t in opts:
        if (v or "").strip():
            return v
    return opts[0][1].strip()


def build_target(domain, submit_url, form, html):
    """把表单映射成 backlinks.json 的 target；不可自动提交则返回 (None, reason)。"""
    names = [i["name"].lower() for i in form["inputs"] if i["name"]]
    if any(i["type"] == "password" for i in form["inputs"]):
        return None, "password_form"
    if not any(URL_FIELD_RE.match(n) for n in names):
        return None, "no_url_field"
    fields = {}
    for i in form["inputs"]:
        n, orig = i["name"].lower(), i["name"]
        if not orig:
            continue
        if URL_FIELD_RE.match(n):
            fields[orig] = "$url"
        elif EMAIL_FIELD_RE.search(n):
            fields[orig] = "$email"
        elif TITLE_FIELD_RE.search(n):
            fields[orig] = "$title"
        elif NAME_FIELD_RE.match(n) or "business" in n or "company" in n:
            fields[orig] = "$name"
        elif DESC_FIELD_RE.search(n):
            fields[orig] = "$desc"
        elif "keyword" in n or n == "tags":
            fields[orig] = ""
        elif n in ("phone", "tel", "telephone", "phone_number"):
            fields[orig] = "+86-531-68684888"
        elif n in ("zip", "postcode", "postal", "postal_code", "zipcode"):
            fields[orig] = "250101"
        elif n in ("city", "town"):
            fields[orig] = "Jinan"
        elif n in ("state", "province", "region"):
            fields[orig] = "Shandong"
        elif n in ("country", "country_code"):
            fields[orig] = "CN"
        elif n in ("address", "street", "addr"):
            fields[orig] = "Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China"
        elif i["type"] in ("url", "email") or i["required"]:
            # 未知必填项 → 放弃自动配置，交人工
            return None, "unknown_required_field:" + orig[:24]
        else:
            fields[orig] = ""
    for ta in form["textareas"]:
        if not ta["name"]:
            continue
        fields[ta["name"]] = "$desc" if DESC_FIELD_RE.search(ta["name"].lower()) else ""
    for sel in form["selects"]:
        if not sel["name"]:
            continue
        nm = sel["name"].lower()
        if "categ" in nm or "section" in nm:
            v = pick_select(sel)
            if v:
                fields[sel["name"]] = v
        elif nm in ("country", "country_code"):
            opts = {t.lower(): v for v, t in sel["options"] if (v or t)}
            fields[sel["name"]] = opts.get("china", opts.get("cn", "")) or ""
        elif nm in ("state", "province", "region"):
            opts = {t.lower(): v for v, t in sel["options"] if (v or t)}
            fields[sel["name"]] = opts.get("shandong", "")
        elif sel["required"]:
            v = pick_select(sel)
            if v:
                fields[sel["name"]] = v
    if "$url" not in fields.values():
        return None, "url_field_not_mapped"
    if "$title" not in fields.values() and "$name" not in fields.values():
        return None, "no_title_field"
    action = form["action"].strip()
    post = urllib.parse.urljoin(submit_url, action) if action else submit_url
    if not post.startswith("http"):
        return None, "bad_action"
    ttype = "token" if form["hidden"] else "simple"
    cfg = {"name": domain + " (auto)", "type": ttype, "page": submit_url, "post": post,
           "fields": fields, "cooldown_days": 7, "auto": True, "added": now()}
    return cfg, "ok"


def find_submit(domain, home_html):
    """从首页里找提交链接，返回 (submit_url, html) 或 (None, None)。"""
    lp = LinkParser()
    try:
        lp.feed(home_html)
    except Exception:
        pass
    base = "https://" + domain + "/"
    cands = []
    for href, text in lp.links:
        if not href or href.startswith(("javascript:", "mailto:", "#")):
            continue
        u = urllib.parse.urljoin(base, href)
        if host_of(u) not in (domain, "www." + domain):
            continue
        if SUBMIT_HREF_RE.search(u) or SUBMIT_TEXT_RE.search(text or ""):
            cands.append(u)
    seen = set()
    cands = [x for x in cands if not (x in seen or seen.add(x))][:3]
    for u in cands:
        try:
            fin, html = fetch(u, timeout=12)
        except Exception:
            continue
        if parse_forms(html):
            return fin, html
    return (None, None)


def probe(domain):
    """探测单个域名：返回 (config 或 None, reason, extra)。"""
    home_url = None
    home_html = None
    last = "unknown"
    last_reason = None
    for scheme in ("https://", "http://"):
        try:
            home_url, home_html = fetch(scheme + domain + "/", timeout=12)
            break
        except Exception as e:
            last = str(e)[:80]
    if home_html is None:
        return None, "unreachable:" + (last or "?"), {}
    if CAPTCHA_RE.search(home_html[:120000]):
        return None, "captcha_home", {"home": home_url}
    # 尝试从首页找提交页
    home_forms = parse_forms(home_html)
    if home_forms and any(f["method"] == "post" and any(URL_FIELD_RE.match(i["name"].lower()) for i in f["inputs"]) for f in home_forms):
        for f in home_forms:
            if f["method"] == "post" and any(URL_FIELD_RE.match(i["name"].lower()) for i in f["inputs"]):
                cfg, why = build_target(domain, home_url, f, home_html)
                if cfg:
                    return cfg, "ok", {"home": home_url}
                last_reason = why
                break
    sub_url, sub_html = find_submit(domain, home_html)
    if not sub_url:
        for p in COMMON_SUBMIT:
            try:
                fin, html = fetch("https://" + domain + "/" + p, timeout=10)
            except Exception:
                continue
            if parse_forms(html):
                sub_url, sub_html = fin, html
                break
    if not sub_url:
        return None, "no_submit_form", {"home": home_url}
    if CAPTCHA_RE.search(sub_html[:150000]):
        return None, "captcha_submit", {"submit": sub_url}
    for f in parse_forms(sub_html):
        if f["method"] != "post":
            continue
        cfg, why = build_target(domain, sub_url, f, sub_html)
        if cfg:
            return cfg, "ok", {"submit": sub_url, "home": home_url}
        last = why
    return None, (last_reason or "no_post_form"), {"submit": sub_url}


def seed_candidates(seeds):
    out = []
    seen = set()
    for s in seeds:
        try:
            _, html = fetch(s, timeout=20)
        except Exception as e:
            print("seed fail:", s, str(e)[:80])
            continue
        lp = LinkParser()
        try:
            lp.feed(html)
        except Exception:
            pass
        for m in BARE_RE.finditer(html):
            d = m.group(1).lower()
            if d.startswith("www."):
                d = d[4:]
            if "." not in d or SKIP_HOST_RE.search(d) or d in seen:
                continue
            seen.add(d)
            out.append(d)
        n = 0
        for href, _ in lp.links:
            if not href or not href.startswith(("http://", "https://")):
                continue
            d = host_of(href)
            if not d or "." not in d or SKIP_HOST_RE.search(d):
                continue
            if d in seen:
                continue
            seen.add(d)
            out.append(d)
            n += 1
            if n >= SEED_LIMIT:
                break
    return out


def main():
    dry = "--dry-run" in sys.argv
    limit = 10
    workers = 8
    seeds = list(SEEDS)
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    if "--workers" in sys.argv:
        workers = int(sys.argv[sys.argv.index("--workers") + 1])
    if "--no-seeds" in sys.argv:
        seeds = []
    for i, a in enumerate(sys.argv):
        if a == "--seed" and i + 1 < len(sys.argv):
            seeds.append(sys.argv[i + 1])

    queue = load("backlinks.json", [])
    disc = load("backlinks_discovered.json", {"probed": {}})
    probed = disc.setdefault("probed", {})
    queued_domains = set()
    for t in queue:
        queued_domains.add(host_of(t.get("post", "")) or t.get("name", ""))
    cands = seed_candidates(seeds)
    print(f"seed candidates: {len(cands)}")
    todo = [d for d in cands if d not in probed and d not in queued_domains]
    print(f"to probe: {len(todo)} (limit {limit})")

    added = []
    rejected = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(probe, d): d for d in todo[:max(limit * 3, 24)]}
        for fut in as_completed(futs):
            d = futs[fut]
            try:
                cfg, why, extra = fut.result()
            except Exception as e:
                cfg, why, extra = None, "exception:" + str(e)[:60], {}
            entry = {"date": now(), "status": "queued" if cfg else "rejected", "reason": why}
            entry.update(extra)
            probed[d] = entry
            if cfg:
                if len(added) < limit:
                    cfg["name"] = d + " (auto)"
                    added.append(cfg)
                    entry["submit"] = cfg["page"]
                    entry["type"] = cfg["type"]
                else:
                    probed[d]["status"] = "deferred"
            else:
                rejected[why] = rejected.get(why, 0) + 1
    if not dry:
        queue.extend(added)
        save("backlinks.json", queue)
        save("backlinks_discovered.json", disc)
    print("added:", len(added), [c["name"] for c in added])
    print("rejected:", rejected)
    if dry:
        for c in added:
            print(json.dumps(c, ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
