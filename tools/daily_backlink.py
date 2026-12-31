# -*- coding: utf-8 -*-
"""每日自动外链（GitHub Actions 调用）：向免登录目录站提交站点信息。
支持两种站点：
- simple: 简单表单（GET 取 cookie 后 POST 表单）
- rich  : 同模板富表单（Zearches 等：GET 取 csrf_token + form_started_at，停留≥12s 后 POST，带浏览器化请求头）
每次结果写入 tools/backlinks_state.json（失败的不会中断流程，次日自动重试）。
用法: python3 tools/daily_backlink.py [--dry-run]
"""
import os, sys, re, json, time, datetime, subprocess, urllib.request, urllib.parse, urllib.error, http.cookiejar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

SITE = {
    "url": "https://xiliu.nhpwr.com/",
    "name": "Nenghua Tethered UAV Power",
    "title": "Tethered Drone Power Supply Manufacturer - Ground DC 0-2000V & Airborne DC 0-1000V",
    "desc": "Jinan Nenghua manufactures tethered UAV power systems: ground tethered power supplies DC 0-2000V (800/1000/1500/2000V, 5-60kW) and airborne DC-DC modules DC 0-1000V (3-40kW).",
    "full_description": (
        "Jinan Nenghua Electromechanical Equipment Co., Ltd. is a factory-direct manufacturer of tethered UAV power systems in Jinan, China. "
        "Ground tethered power supplies cover DC 0-2000V adjustable output in four voltage tiers (800V, 1000V, 1500V, 2000V) from 5kW to 60kW, with AC 220V/380V input, constant voltage and current modes, RS485/CAN/Ethernet and parallel cabinets. "
        "Airborne DC-DC modules accept DC 200-2000V input and output DC 0-1000V (48V, 60V, 72V, 96V, 300V, 400V, 800V, 1000V) from 3kW to 40kW, with liquid cooling and IP65 options for 30kW+ models. "
        "Systems are paired for emergency lighting, communication relay, firefighting, security, power line inspection, petrochemical and broadcast missions."),
    "features": "\n".join([
        "Ground tethered power supplies DC 0-2000V, 800/1000/1500/2000V tiers, 5-60kW, 96-97% design efficiency",
        "Airborne DC-DC modules input 200-2000V, output DC 0-1000V from 3kW to 40kW, 48V to 1000V options",
        "Constant voltage and current modes, RS485/CAN/Ethernet monitoring, parallel cabinets for 60kW",
        "Protection: input and output over voltage, over current, short circuit, over temperature and emergency stop",
        "Factory-direct OEM/ODM with selection support and paired ground plus airborne configuration",
    ]),
    "audience": "UAV integrators, emergency response teams, fire departments, security operators, power utilities and industrial inspection teams looking for tethered drone power systems.",
    "use_case": "An emergency lighting drone flies all night on a 1000V 20kW ground supply and a 60V 10kW airborne module; a heavy-lift firefighting platform uses a 2000V 60kW parallel cabinet with a 400V 30kW airborne module over a 220m tether.",
    "differentiator": "Factory-direct manufacturer in Jinan with both ground and airborne units designed to pair, free selection calculation based on take-off weight, tether length and battery series, and 24h response.",
    "email": "18766446695@163.com",
}

def load(n, d=None):
    p = os.path.join(TOOLS, n)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d

def save(n, o):
    json.dump(o, open(os.path.join(TOOLS, n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def val(v):
    if isinstance(v, str) and v.startswith("$"):
        return SITE.get(v[1:], v)
    return v

def submit(t):
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    page = t["page"]
    try:
        html = op.open(urllib.request.Request(page, headers={"User-Agent": UA}), timeout=25).read().decode("utf-8", "ignore")
    except Exception as e:
        return {"ok": False, "error": "GET %s" % str(e)[:120]}
    post = {}
    for k, v in t.get("fields", {}).items():
        post[k] = val(v)
    if t.get("type") in ("rich", "token"):
        for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', html, re.I):
            tag = m.group(0)
            nm = re.search(r'name="([^"]+)"', tag)
            vl = re.search(r'value="([^"]*)"', tag)
            if nm and vl and nm.group(1) not in post:
                post[nm.group(1)] = vl.group(1)
    if t.get("type") == "rich":
        for k in ("full_description", "features", "audience", "use_case", "differentiator"):
            post[k] = SITE[k]
        post["contact_email"] = SITE["email"]
        post["social_links"] = ""
        post["website"] = ""   # honeypot
        time.sleep(13)         # 停留时长门槛，避免 too_fast
    data = urllib.parse.urlencode(post, doseq=True).encode()
    hdr = {"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded",
           "Referer": page, "Origin": re.match(r"https?://[^/]+", t["post"]).group(0),
           "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "Accept-Language": "en-US,en;q=0.9", "Cache-Control": "no-cache"}
    try:
        r = op.open(urllib.request.Request(t["post"], data=data, headers=hdr), timeout=30)
        final = r.geturl(); body = r.read(6000).decode("utf-8", "ignore"); code = r.status
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "HTTP %s %s" % (e.code, e.read(200).decode("utf-8", "ignore"))}
    except Exception as e:
        return {"ok": False, "error": str(e)[:140]}
    m = re.search(r"status=([a-z]+)", final)
    status = m.group(1) if m else ""
    ok = code < 400 and "status=error" not in final
    if t.get("type") == "token":
        low = body.lower()
        ok = (code < 400 and not any(w in low for w in ("error", "payment", "pay now", "captcha"))
              and not any(w in final.lower() for w in ("error", "login", "signin")))
    if t.get("type") == "rich":
        # 成功：跳 ?status=success，或进入 booking.php（已排队，凭邮箱可管理）
        ok = (status == "success" or "booking.php" in final
              or (ok and re.search(r"status=success|thank you|submitted successfully", body, re.I) is not None))
        if "booking.php" in final:
            status = "queued"
    return {"ok": bool(ok), "code": code, "final": final[:160], "status": status or None}

def main():
    dry = "--dry-run" in sys.argv
    targets = load("backlinks.json", [])
    state = load("backlinks_state.json", {})
    today = datetime.date.today().strftime("%Y-%m-%d")
    done = 0
    for t in targets:
        name = t["name"]
        st = state.get(name, {})
        if st.get("fails", 0) >= 3 and not st.get("last_result", {}).get("ok"):
            continue   # 连续失败 3 次：放弃该目标，避免每日空跑
        if st.get("last_result", {}).get("ok") and st.get("last_date"):
            try:
                last = datetime.datetime.strptime(st["last_date"], "%Y-%m-%d").date()
                if (datetime.date.today() - last).days < int(t.get("cooldown_days", 3)):
                    continue
            except Exception:
                pass
        if dry:
            print("dry", name, t["post"]); continue
        res = submit(t)
        st.update({"last_date": today, "last_result": res})
        st["ok_count"] = st.get("ok_count", 0) + (1 if res.get("ok") else 0)
        st["try_count"] = st.get("try_count", 0) + 1
        st["fails"] = 0 if res.get("ok") else st.get("fails", 0) + 1
        state[name] = st
        done += 1
        print(name, res, flush=True)
    save("backlinks_state.json", state)
    # 每天固定推送一次核心 URL（IndexNow 覆盖 Bing/Yandex 等），目录站冷却日也有搜索推送动作
    if not dry:
        key = os.environ.get("INDEXNOW_KEY", "")
        cfgp = os.path.join(TOOLS, "indexnow.json")
        if not key and os.path.exists(cfgp):
            key = json.load(open(cfgp, encoding="utf-8")).get("key", "")
        if key:
            try:
                urls = [SITE["url"], SITE["url"] + "sitemap.xml", SITE["url"] + "product.html",
                        SITE["url"] + "product/tg1000.html", SITE["url"] + "product/ta-lv.html",
                        SITE["url"] + "product/nh-tg1000-20k.html", SITE["url"] + "product/nh-ta60-10k.html"]
                data = json.dumps({"host": "xiliu.nhpwr.com", "key": key, "keyLocation": SITE["url"] + key + ".txt",
                                   "urlList": urls}).encode()
                req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                                             headers={"Content-Type": "application/json; charset=utf-8"})
                print("indexnow daily:", urllib.request.urlopen(req, timeout=20).status, flush=True)
            except Exception as e:
                print("indexnow daily fail:", e, flush=True)
        if done == 0:
            print("no directory due today (cooldown); indexnow push only", flush=True)
    if not dry and done and os.path.isdir(os.path.join(ROOT, ".git")):
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", "backlinks %s" % today], cwd=ROOT)
        subprocess.call(["git", "push", "origin", "HEAD:main"], cwd=ROOT)

if __name__ == "__main__":
    main()
