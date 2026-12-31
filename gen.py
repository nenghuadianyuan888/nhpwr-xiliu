# -*- coding: utf-8 -*-
"""无人机地面系留电源官网静态站生成器（中文站 + /en，GitHub Pages 零后端）"""
import os, json, html, shutil

E = html.escape
BASE = os.path.dirname(os.path.abspath(__file__))


def rel(d):
    return "../" * d


# 资讯分类（key 用于 /news/cat/{key}.html 聚合页，value 为文章 cat 字段）
CATS = [("buy", "采购与报价"), ("select", "选型指南"), ("tech", "技术文章"), ("fault", "维护与故障"), ("industry", "行业应用")]
CAT_KEY = {v: k for k, v in CATS}

# 方案 / 行业页「延伸阅读」匹配词（按标题命中）
REL_TERMS = {
    "emergency-lighting": ["应急照明", "应急"], "communication-relay": ["通信中继"], "firefighting": ["消防救援", "高层灭火"],
    "security": ["安防", "大型活动"], "power-inspection": ["电力巡检", "巡检"], "petrochemical": ["石油化工", "管道"],
    "broadcast": ["广电", "影视", "直播"], "forest-fire": ["森林防火", "边防", "海防"],
    "emergency-management": ["应急管理", "应急"], "fire-rescue": ["消防救援", "消防"],
    "public-security": ["公安", "安防"], "power-energy": ["电力", "新能源", "光伏", "风电"],
    "petro-chem": ["石油化工", "石化", "管道"], "media-broadcast": ["广电", "影视", "直播"],
}


class Site:
    def __init__(self, pack):
        self.p = pack
        self.dir = os.path.join(BASE, "docs")
        self.D = pack["domain"].rstrip("/")

    def w(self, path, content):
        p = os.path.join(self.dir, path.lstrip("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)

    # ---------- 公共组件 ----------
    def topbar(self, d=0):
        p = self.p
        return f'''<div class="topbar"><div class="wrap">
  <div class="tb-l"><span><i class="dot"></i>{p["tb_left"]}</span><span>{p["tb_left2"]}</span></div>
  <div class="tb-r"><a href="tel:{p["tel"]}">{p["tel"]}</a><a href="mailto:{p["email"]}">{p["email"]}</a><a class="lang" href="{rel(d)}en/index.html">EN</a></div>
</div></div>'''

    def logo(self, d=0, light=False):
        return f'''<a class="logo" href="{rel(d)}index.html" aria-label="{self.p["name"]} 首页">
  <svg class="logo-mark" viewBox="0 0 48 48" aria-hidden="true"><rect x="1" y="1" width="46" height="46" rx="6" fill="{'#2E74D8' if light else '#1657B8'}"/>
  <path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg>
  <span class="logo-txt"><strong>{self.p["brand"]}</strong><span>{self.p["brand_en"]}</span></span></a>'''

    def header(self, active="", d=0):
        items = ""
        for href, label in self.p["nav"]:
            cls = ' class="on"' if href.replace(".html", "") == active else ""
            items += f'<a href="{rel(d)}{href}"{cls}>{label}</a>'
        return f'''<header class="header"><div class="wrap">{self.logo(d)}
  <nav class="nav" id="nav">{items}</nav>
  <div class="hd-cta"><div class="hd-tel">{self.p["tel"]}<small>工作日 8:30–17:30</small></div>
  <a class="btn" href="{rel(d)}contact.html">{self.p["header_cta"]}</a>
  <button class="burger" id="burger" aria-label="打开菜单"><i></i><i></i><i></i></button></div>
</div></header>'''

    def service(self, d=0):
        p = self.p
        return f'''<div class="service" id="service">
  <a class="sbtn acc" href="{rel(d)}contact.html"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>询价</a>
  <a class="sbtn" href="tel:{p["tel"]}"><svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c0 1-1 2-2 2C10 21 3 14 3 6c0-1 1-2 2-2z"/></svg>电话</a>
  <button class="sbtn" id="wxbtn"><svg viewBox="0 0 24 24"><path d="M9 4C5 4 2 6.7 2 10c0 2 1.2 3.7 3 4.8L4.5 17 7 15.6c.6.2 1.3.3 2 .3 3.9 0 7-2.6 7-5.9S12.9 4 9 4z"/></svg>微信</button>
  <a class="sbtn" href="https://wa.me/8618766446695" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/></svg>WA</a>
  <div class="pop" id="wxpop"><b>微信 · {p["mobile"]}</b><img src="{rel(d)}assets/img/qr-wechat.jpg" alt="客服微信二维码"><p>扫码添加，发送功率与工况即可获取选型建议</p></div>
</div><button class="to-top" id="totop" aria-label="回到顶部">↑</button>'''

    def footer(self, d=0):
        p = self.p
        prod = "".join(f'<li><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></li>' for x in p["products"][:6])
        return f'''<footer class="footer"><div class="wrap"><div class="ft-top">
  <div class="ft-brand">{self.logo(d, light=True)}<p>{p["footer_desc"]}</p><p>地址：{p["addr"]}</p></div>
  <div><h4>产品中心</h4><ul>{prod}</ul></div>
  <div><h4>快速导航</h4><ul>
    <li><a href="{rel(d)}solution.html">解决方案</a></li><li><a href="{rel(d)}industry.html">应用行业</a></li>
    <li><a href="{rel(d)}tech.html">技术文章</a></li><li><a href="{rel(d)}download.html">资料下载</a></li>
    <li><a href="{rel(d)}faq.html">常见问题</a></li><li><a href="{rel(d)}news.html">新闻资讯</a></li>
    <li><a href="{rel(d)}about.html">关于我们</a></li><li><a href="{rel(d)}sitemap.html">网站地图</a></li></ul>
    <h4 style="margin-top:22px">资讯分类</h4><ul>{"".join(f'<li><a href="{rel(d)}news/cat/{k}.html">{v}</a></li>' for k, v in CATS)}</ul>
    <h4 style="margin-top:22px">联系方式</h4><ul><li>电话：{p["tel"]}</li><li>手机/微信：{p["mobile"]}</li></ul></div>
  <div><h4>微信咨询</h4><div class="ft-qr"><div><img src="{rel(d)}assets/img/qr-wechat.jpg" alt="客服微信二维码"><small>微信 / WhatsApp<br>{p["whatsapp"]}</small></div></div>
  <div class="idx-links"><a href="{rel(d)}sitemap.xml">sitemap</a><a href="{rel(d)}robots.txt">robots</a><a href="{rel(d)}llms.txt">llms.txt</a><a href="{rel(d)}llms-full.txt">llms-full</a><a href="{rel(d)}ai-index.json">AI 索引</a><a href="{rel(d)}rss.xml">RSS</a></div></div>
</div><div class="wrap"><div class="ft-bot"><span>© {p["year"]} {p["name"]}　保留所有权利</span><span>{p["addr"]}　<a href="{rel(d)}contact.html">联系我们</a></span></div></div></div></footer>'''

    def head(self, title, desc, path, d=0, extra="", og="/assets/img/og.jpg"):
        p = self.p
        return f'''<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="keywords" content="{p["keywords"]}">
<link rel="canonical" href="{self.D}{path}">
<link rel="alternate" hreflang="zh-CN" href="{self.D}{path}">
<link rel="alternate" hreflang="x-default" href="{self.D}{path}">
<link rel="alternate" type="application/rss+xml" title="{E(p["name"])} · 新闻与技术资讯" href="{self.D}/rss.xml">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">
<meta property="og:type" content="website"><meta property="og:locale" content="zh_CN"><meta property="og:site_name" content="{p["name"]}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{self.D}{path}"><meta property="og:image" content="{self.D}{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{rel(d)}assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel(d)}assets/css/site.css">
<link rel="stylesheet" href="{rel(d)}assets/css/theme.css">
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Sans+SC:wght@400;500;700;800&display=swap">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Organization","name":p["name"],"url":self.D,"logo":self.D+"/assets/img/logo.svg","telephone":"+86-531-68684888","email":p["email"],"address":{"@type":"PostalAddress","streetAddress":"高新区联合财富广场 1 号楼 1506","addressLocality":"济南市","addressRegion":"山东省","addressCountry":"CN"},"description":p["footer_desc"]},ensure_ascii=False)}</script>
{extra}
</head>'''

    def crumbs(self, crumb, d=0):
        c = ""
        for n, h in crumb:
            c += f'<a href="{rel(d)}{h}">{n}</a><span>/</span>' if h else f'<em style="font-style:normal;color:#fff">{n}</em>'
        return c

    def crumb_ld(self, crumb, path):
        items = [{"@type": "ListItem", "position": i + 1, "name": n,
                  "item": (self.D + "/" + h if h else self.D + path)} for i, (n, h) in enumerate(crumb)]
        return json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False)

    def page(self, title, desc, path, body, d=0, extra="", active="", og="/assets/img/og.jpg"):
        while len(desc) < 70:
            desc = desc.rstrip("。") + "。济南能华机电专注系留电源研发制造，提供选型建议与报价。"
        if len(title) < 18 and any("\u4e00" <= c <= "\u9fff" for c in title):
            title = title + "｜系留电源厂家"
        if len(title) > 70 and all(ord(c) < 128 for c in title):
            title = title[:70].rsplit(" ", 1)[0] if " " in title[:70] else title[:70]
        doc = self.head(title, desc, path, d, extra, og) + f'''
<body>
{self.topbar(d)}
{self.header(active, d)}
<main class="main">
{body}
</main>
{self.footer(d)}
{self.service(d)}
<script>(function(){{var b=document.getElementById('burger'),n=document.getElementById('nav');if(b)b.addEventListener('click',function(){{n.classList.toggle('open')}});var w=document.getElementById('wxbtn'),p=document.getElementById('wxpop');if(w)w.addEventListener('click',function(e){{e.preventDefault();p.classList.toggle('show')}});document.addEventListener('click',function(e){{if(p&&p.classList.contains('show')&&!p.contains(e.target)&&!w.contains(e.target))p.classList.remove('show')}});var t=document.getElementById('totop');if(t)t.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}})}});}})();</script>
</body></html>'''
        self.w(path, doc)

    # ---------- 通用块 ----------
    def page_hero(self, title, desc, img, crumb, chips=None, d=0):
        chips_html = '<div class="chips">' + "".join(f"<span>{E(x)}</span>" for x in chips) + "</div>" if chips else ""
        return f'''<section class="page-hero"><div class="wrap">
  <div><div class="crumb">{self.crumbs(crumb, d)}</div><h1>{E(title)}</h1><p>{E(desc)}</p>{chips_html}</div>
  <div class="ph-img"><img src="{rel(d)}assets/img/products/{img}" alt="{E(title)}"></div></div></section>'''

    def sec_head(self, eyebrow, title, sub="", more="", more_href="", d=0):
        m = f'<a class="more" href="{rel(d)}{more_href}">{more}</a>' if (more and more_href) else ""
        s = f'<p class="sub">{sub}</p>' if sub else ""
        return f'<div class="sec-head"><div><div class="eyebrow">{eyebrow}</div><h2>{title}</h2>{s}</div>{m}</div>'

    def cta(self, d=0):
        p = self.p
        return f'''<section class="cta"><div class="wrap">
  <div><h2>{p["cta_h"]}</h2><p>{p["cta_p"]}</p></div>
  <div style="display:flex;gap:12px;flex-wrap:wrap">
    <a class="btn" href="{rel(d)}contact.html">提交需求询价</a>
    <a class="btn ghost" href="tel:{p["tel"]}">直接致电 {p["tel"]}</a></div></div></section>'''

    def aside(self, d=0, related=None, techs=None, rel_news=""):
        p = self.p
        rel_html = ""
        if related:
            rel_html = '<div class="box"><h4>相关产品</h4><ul>' + "".join(
                f'<li><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></li>' for x in related) + "</ul></div>"
        tech_html = '<div class="box"><h4>技术资料</h4><ul>' + "".join(
            f'<li><a href="{rel(d)}tech/{t["slug"]}.html">{t["title"]}</a></li>' for t in (techs or p["tech"][:6])) + "</ul></div>"
        return f'''<aside class="aside">
  <div class="box contact-box"><h4>选型与报价</h4><p>告诉我们功率、电压等级与现场条件，工程师直接对接。</p>
  <div class="tel">{p["tel"]}</div><p style="margin-top:6px">手机/微信 {p["mobile"]}</p>
  <a class="btn" href="{rel(d)}contact.html">提交需求</a></div>
  {rel_html}{rel_news}{tech_html}</aside>'''

    def faq(self, faq):
        q = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in faq)
        return f'<div class="faq">{q}</div>'

    def faq_schema(self, faq):
        return json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]}, ensure_ascii=False)

    def product_cards(self, items, d=0):
        out = ""
        for x in items:
            out += f'''<article class="p-card"><div class="fig"><img src="{rel(d)}assets/img/products/{x["img"]}" alt="{E(x["name"])}" loading="lazy"></div>
  <div class="bd"><h3><a href="{rel(d)}product/{x["slug"]}.html">{x["name"]}</a></h3><div class="spec">{x["spec"]}</div>
  <p class="desc">{E(x["brief"])}</p><span class="go">查看参数与选型 →</span></div></article>'''
        return out

    # ================= 页面 =================
    def build_index(self):
        p = self.p
        cards = self.product_cards(p["featured"])
        sols = "".join(f'''<a class="i-card" href="solution/{s["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{s["img"]}" alt="{E(s["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{s["name"]}</h3><p>{E(s["brief"])}</p></div></a>''' for n, s in enumerate(p["solutions"][:6]))
        news = "".join(f'''<article class="n-item"><a href="news/{n["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{n["img"]}" alt="{E(n["title"])}" loading="lazy"></div>
  <div class="bd"><time>{n["date"]}</time><h3>{E(n["title"])}</h3><p>{E(n["desc"][:78])}…</p></div></a></article>''' for n in p["news"][:3])
        stats = "".join(f'<div><b>{s[0]}<span>{s[2]}</span></b><small>{s[1]}</small></div>' if len(s) > 2 else f'<div><b>{s[0]}</b><small>{s[1]}</small></div>' for s in p["hero_stats"])
        tags = "".join(f'<span>{t}</span>' for t in p["about_tags"])
        kpi = "".join(f'<div><b>{k[0]}</b><small>{k[1]}</small></div>' for k in p["kpis"])
        lines = "".join(f'''<a class="p-card" href="product/{l["slug"]}.html" style="text-decoration:none"><div class="fig"><img src="assets/img/products/{l["img"]}" alt="{E(l["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{l["name"]}</h3><div class="spec">{l["spec"]}</div><p class="desc">{E(l["brief"])}</p><span class="go">{l["go"]} →</span></div></a>''' for l in p["lines"])
        body = f'''<section class="hero"><div class="wrap">
  <div><div class="hero-eyebrow">{p["hero_eyebrow"]}</div>
    <h1>{p["hero_h1"]}<br><em>{p["hero_em"]}</em></h1>
    <p class="lead">{p["hero_lead"]}</p>
    <div class="hero-btns"><a class="btn" href="contact.html">获取选型方案</a>
    <a class="btn ghost" href="product.html">查看产品系列 →</a></div>
    <div class="hero-points">{stats}</div></div>
  <div class="hero-visual"><div class="halo"></div>
    <img src="assets/img/products/{p["hero_img"]}" alt="{E(p["hero_alt"])}" width="632" height="853">
    <div class="hero-badge"><b>{p["hero_badge"]}</b>{p["hero_badge2"]}</div></div>
</div></section>

<section class="sec"><div class="wrap">
  {self.sec_head(p["prod_eyebrow"], p["prod_title"], p["prod_sub"], "全部产品", "product.html")}
  <div class="p-grid">{lines}</div>
  <div style="margin-top:26px" class="p-grid">{cards}</div>
</div></section>

<section class="sec alt"><div class="wrap"><div class="about-grid">
  <div><div class="eyebrow" style="font-size:12px;letter-spacing:3.4px;color:var(--accent);font-weight:700;margin-bottom:8px">WHY TETHERED POWER</div>
    <h2>{p["about_h"]}</h2><p>{p["about_p1"]}</p><p>{p["about_p2"]}</p>
    <div class="about-tags">{tags}</div><a class="btn line" href="solution.html">查看解决方案</a></div>
  <div class="about-visual"><span class="tag">{p["about_tag"]}</span>
    <img src="assets/img/products/{p["about_img"]}" alt="{E(p["about_h"])}" loading="lazy"></div>
</div></div></section>

<section class="sec dark"><div class="wrap">
  {self.sec_head(p["ind_eyebrow"], p["ind_title"], p["ind_sub"], "全部方案", "solution.html")}
  <div class="i-grid">{sols}</div><div class="kpi">{kpi}</div>
</div></section>

<section class="sec alt"><div class="wrap">
  {self.sec_head("NEWS", "新闻与技术资讯", p["news_sub"], "全部资讯", "news.html")}
  <div class="n-list">{news}</div>
</div></section>
{self.cta()}'''
        ws = {"@context":"https://schema.org","@type":"WebSite","name":p["name"],"alternateName":p["brand"]+" · 无人机系留电源","url":self.D+"/","inLanguage":["zh-CN","en"],
              "publisher":{"@type":"Organization","name":p["name"],"logo":{"@type":"ImageObject","url":self.D+"/assets/img/logo.svg"}}}
        self.page(p["title"], p["desc"], "/index.html", body, 0, active="index",
                  extra=f'<script type="application/ld+json">{json.dumps(ws,ensure_ascii=False)}</script>')

    # ---------- 产品 ----------
    def build_products(self):
        p = self.p
        lines = "".join(f'''<div class="box" style="padding:26px;border:1px solid var(--line);background:#fff">
  <h3 style="font-size:20px;color:var(--navy);margin-bottom:8px"><a href="product/{l["slug"]}.html">{l["name"]}</a></h3>
  <div class="spec" style="color:var(--blue);font-size:13px;font-weight:600">{l["spec"]}</div>
  <p style="color:var(--gray);font-size:13.5px;margin:10px 0 14px">{E(l["brief"])}</p>
  <a class="btn line" href="product/{l["slug"]}.html">查看{l["name"]} →</a></div>''' for l in p["lines"])
        cards = self.product_cards(p["products"])
        body = self.page_hero(p["prod_page_h"], p["prod_page_p"], p["hero_img"], [("首页", "index.html"), ("产品中心", None)], ["地面 DC 0–2000V", "机载 DC 0–1000V", "3–60kW", "并机扩容", "非标定制"]) + f'''
<section class="sec"><div class="wrap"><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:20px">{lines}</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "全系列产品", "按产品线归类，点击进入详情页查看参数、配置清单与选型建议。")}
  <div class="p-grid">{cards}</div></div></section>{self.cta()}'''
        self.page(p["prod_page_h"] + "_能华机电", p["prod_page_p"], "/product.html", body, 0, active="product")

    def build_line(self, l):
        p = self.p
        items = [x for x in p["products"] if x["line"] == l["key"]]
        cards = self.product_cards(items, 1)
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in l["table"])
        faqs = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in l["faq"])
        body = self.page_hero(l["name"], l["brief"], l["img"], [("首页", "index.html"), ("产品中心", "product.html"), (l["short"], None)], [l["spec"], p["brand"]], 1) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">产品线概述</h2>{"".join(f"<p>{E(t)}</p>" for t in l["intro"])}
    <h2>{l["short"]}怎么选</h2><table class="tb">{rows}</table>
    <div class="note">表中为常用配置区间，最终以项目技术协议与实测数据为准。</div>
    <h2>典型配置组合</h2><ul>{"".join(f"<li>{E(t)}</li>" for t in l["configs"])}</ul>
    <h2>常见问题</h2><div class="faq">{faqs}</div>
  </div>
  {self.aside(1, items[:4])}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", l["name"] + "系列产品", "", "全部产品", "product.html", 1)}
  <div class="p-grid">{cards}</div></div></section>{self.cta(1)}'''
        lp = "/product/" + l["slug"] + ".html"
        self.page(l["name"] + "_" + l["spec"].replace(" ", ""), l["brief"], lp, body, 1, active="product",
                  extra=f'<script type="application/ld+json">{self.faq_schema(l["faq"])}</script>'
                        f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("产品中心", "product.html"), (l["name"], None)], lp)}</script>')

    def build_product_detail(self, x):
        p = self.p
        d = 1
        feats = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(x["features"]))
        params = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in x["params"])
        apps = "".join(f"<span>{E(a)}</span>" for a in x["apps"])
        select = "".join(f"<li>{E(a)}</li>" for a in x["select"])
        partners = []
        for k, v in x["params"]:
            if k in ("配套机载电源", "配套地面电源"):
                partners = [t.strip().lower() for t in v.split("、")]
        related = [y for y in p["products"] if y["slug"] in partners][:4]
        for y in p["products"]:
            if len(related) >= 4:
                break
            if y["slug"] != x["slug"] and y not in related and y["line"] == x["line"]:
                related.append(y)
        for y in p["products"]:
            if len(related) >= 4:
                break
            if y["slug"] != x["slug"] and y not in related:
                related.append(y)
        body = self.page_hero(x["name"], x["brief"], x["img"],
                              [("首页", "index.html"), ("产品中心", "product.html"), (x["line_name"], f'product/{x["line"]}.html'), (x["name"], None)],
                              [x["spec"], x["topo"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">产品概述</h2>{"".join(f"<p>{E(t)}</p>" for t in x["intro"])}
    <h2>主要特点</h2><div class="f-grid" style="grid-template-columns:repeat(2,1fr)">{feats}</div>
    <h2>技术参数</h2><table class="tb">{params}</table>
    <p style="color:#8A99AD;font-size:13px">注：以上为常用规格区间，具体参数按项目技术协议与实测数据确定。</p>
    <h2>典型应用</h2><div class="chips" style="margin-top:6px">{apps}</div>
    <h2>选型建议</h2><ul>{select}</ul>
    <h2>常见问题</h2>{self.faq(x["faq"])}
  </div>
  {self.aside(d, related)}
</div></div></section>{self.cta(d)}'''
        ppath = "/product/" + x["slug"] + ".html"
        prod_ld = {"@context":"https://schema.org","@type":"Product","name":x["name"],"description":x["brief"],"image":self.D+"/assets/img/products/"+x["img"],
                   "url":self.D+ppath,"category":x["line_name"],"brand":{"@type":"Brand","name":p["brand"]},
                   "manufacturer":{"@type":"Organization","name":p["name"],"url":self.D+"/"},"additionalProperty":[{"@type":"PropertyValue","name":a,"value":b} for a,b in x["params"][:8]]}
        self.page(x["name"] + "_" + x["line_name"] + "_能华机电", x["brief"], ppath, body, d, active="product",
                  extra=f'<script type="application/ld+json">{self.faq_schema(x["faq"])}</script>'
                        f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("产品中心", "product.html"), (x["name"], None)], ppath)}</script>'
                        f'<script type="application/ld+json">{json.dumps(prod_ld,ensure_ascii=False)}</script>')

    # ---------- 解决方案 ----------
    def build_solution_list(self):
        p = self.p
        cards = "".join(f'''<a class="i-card" href="solution/{s["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{s["img"]}" alt="{E(s["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{s["name"]}</h3><p>{E(s["brief"])}</p></div></a>''' for n, s in enumerate(p["solutions"]))
        body = self.page_hero("解决方案", p["sol_page_p"], "p19.webp", [("首页", "index.html"), ("解决方案", None)], ["应急照明", "通信中继", "消防救援", "安防值守", "电力巡检"]) + f'''
<section class="sec dark"><div class="wrap"><div class="i-grid">{cards}</div></div></section>
<section class="sec"><div class="wrap">{self.sec_head("COMPARE", "四档地面电压怎么比", "同样功率下，电压越高电流越小、线缆越轻，但绝缘与连接器要求也越高。")}
<table class="tb" style="background:#fff"><tr><th>对比项</th><th>800V 档</th><th>1000V 档</th><th>1500V 档</th><th>2000V 档</th></tr>
<tr><th>额定功率</th><td>5 / 10 / 15kW</td><td>10 / 20 / 30kW</td><td>20 / 30 / 40kW</td><td>30 / 40 / 60kW</td></tr>
<tr><th>20kW 时线缆电流</th><td>约 25A</td><td>约 20A</td><td>约 13.3A</td><td>约 10A</td></tr>
<tr><th>适用线缆长度</th><td>100m 以内</td><td>100–200m</td><td>150–300m</td><td>200m 以上</td></tr>
<tr><th>配套机载电源</th><td>NH-TA48-3K / TA60-10K</td><td>NH-TA60-10K / TA72-15K / TA96-20K</td><td>NH-TA72/TA96/TA300/TA400</td><td>NH-TA800-30K / TA1000-40K</td></tr>
<tr><th>典型场景</th><td>小型系留、单兵照明</td><td>应急照明、通信中继、安防</td><td>通信中继、消防、长线缆巡检</td><td>大载重、高压电推进</td></tr></table>
<div class="note" style="margin-top:14px">表中电流按 20kW 负载估算；功率、线缆长度与效率为规划目标值，选型时以实测与项目配置为准。</div>
</div></section>{self.cta()}'''
        self.page("系留无人机供电解决方案_应急照明_通信中继_消防救援_能华机电", p["sol_page_p"], "/solution.html", body, 0, active="solution")

    def build_solution_detail(self, s):
        p = self.p
        d = 1
        pains = "".join(f"<li>{E(x)}</li>" for x in s["pains"])
        steps = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(s["steps"]))
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in s["table"])
        by = {x["slug"]: x for x in p["products"]}
        rel = [by[k] for k in s["products"] if k in by]
        pcards = self.product_cards(rel, d)
        body = self.page_hero(s["name"], s["brief"], s["img"],
                              [("首页", "index.html"), ("解决方案", "solution.html"), (s["name"], None)],
                              [s["tag"], p["brand"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">场景与痛点</h2>{"".join(f"<p>{E(t)}</p>" for t in s["intro"])}
    <ul>{pains}</ul>
    <h2>方案架构</h2><p>{E(s["arch"])}</p>
    <table class="tb">{rows}</table>
    <h2>推荐产品组合</h2><ul>{"".join(f"<li>{E(t)}</li>" for t in s["combo"])}</ul>
    <h2>实施步骤</h2><div class="f-grid" style="grid-template-columns:repeat(2,1fr)">{steps}</div>
    <h2>价值测算</h2><p>{E(s["value"])}</p>
    <div class="note">测算为示例口径，实际节电量与投资回收期需按当地电价、负载率与运行时长核算。</div>
    <h2>常见问题</h2>{self.faq(s["faq"])}
    {self.rel_articles_html(s["slug"], d)}
  </div>
  {self.aside(d, rel[:4])}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "该方案用到的产品", "", "全部产品", "product.html", d)}
  <div class="p-grid">{pcards}</div></div></section>{self.cta(d)}'''
        sp = "/solution/" + s["slug"] + ".html"
        self.page(s["name"] + "_" + s["tag"] + "_能华机电", s["brief"], sp, body, d, active="solution",
                  extra=f'<script type="application/ld+json">{self.faq_schema(s["faq"])}</script>'
                        f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("解决方案", "solution.html"), (s["name"], None)], sp)}</script>')

    # ---------- 应用行业 ----------
    def build_industry_list(self):
        p = self.p
        cards = "".join(f'''<a class="i-card" href="industry/{i["slug"]}.html"><span class="no">0{n+1}</span>
  <div class="fig"><img src="assets/img/products/{i["img"]}" alt="{E(i["name"])}" loading="lazy"></div>
  <div class="bd"><h3>{i["name"]}</h3><p>{E(i["brief"])}</p></div></a>''' for n, i in enumerate(p["industries"]))
        body = self.page_hero("应用行业", p["ind_page_p"], "p26.webp", [("首页", "index.html"), ("应用行业", None)]) + f'''
<section class="sec dark"><div class="wrap"><div class="i-grid">{cards}</div></div></section>{self.cta()}'''
        self.page("应用行业_" + p["brand_kw"] + "_能华机电", p["ind_page_p"], "/industry.html", body, 0, active="industry")

    def build_industry_detail(self, ind):
        p = self.p
        d = 1
        by = {x["slug"]: x for x in p["products"]}
        rel = [by[s] for s in ind["products"] if s in by]
        pains = "".join(f"<li>{E(x)}</li>" for x in ind["pains"])
        sols = "".join(f"<li>{E(x)}</li>" for x in ind["solutions"])
        table = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in ind["table"])
        pcards = self.product_cards(rel, d)
        body = self.page_hero(ind["name"] + "供电方案", ind["brief"], ind["img"],
                              [("首页", "index.html"), ("应用行业", "industry.html"), (ind["name"], None)],
                              [ind["tag"], p["brand_kw"]], d) + f'''
<section class="sec"><div class="wrap"><div class="article-grid">
  <div class="prose">
    <h2 style="margin-top:0">{ind["name"]}的供电特点</h2>
    {"".join(f"<p>{E(t)}</p>" for t in ind.get("intro", []))}
    <ul>{pains}</ul>
    <h2>对应做法</h2><ul>{sols}</ul>
    <h2>典型配置区间</h2><table class="tb">{table}</table>
    {self.rel_articles_html(ind["slug"], d)}
  </div>
  {self.aside(d, rel)}
</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("PRODUCTS", "该行业常用产品", "", "全部产品", "product.html", d)}
  <div class="p-grid">{pcards}</div></div></section>{self.cta(d)}'''
        ipath = "/industry/" + ind["slug"] + ".html"
        self.page(ind["name"] + "供电方案_能华机电", ind["brief"], ipath, body, d, active="industry",
                  extra=f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("应用行业", "industry.html"), (ind["name"], None)], ipath)}</script>')

    # ---------- 技术方案 ----------
    def build_tech_list(self):
        p = self.p
        items = "".join(f'''<article class="n-item"><a href="tech/{t["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{t["img"]}" alt="{E(t["title"])}" loading="lazy"></div>
  <div class="bd"><time>{t.get("date","")}</time><h3>{E(t["title"])}</h3><p>{E(t["desc"][:80])}…</p></div></a></article>''' for t in p["tech"])
        body = self.page_hero("技术文章", p["tech_page_p"], "p4.webp", [("首页", "index.html"), ("技术文章", None)]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{items}</div>
<div class="box" style="margin-top:30px;padding:24px;border:1px solid var(--line);background:#fff">
  <h3 style="color:var(--navy);font-size:18px;margin-bottom:8px">资料下载</h3>
  <p style="color:var(--gray);font-size:13.5px">选型手册、改造白皮书、参数速查表与系统架构图可在 <a href="download.html" style="color:var(--blue)">资料下载页</a> 获取。</p>
</div></div></section>{self.cta()}'''
        self.page("技术方案_" + p["brand_kw"] + "_能华机电", p["tech_page_p"], "/tech.html", body, 0, active="tech")

    def build_tech_detail(self, t):
        p = self.p
        d = 1
        html_body = ""
        for h, paras in t["body"]:
            html_body += f"<h2>{E(h)}</h2>"
            if paras:
                html_body += "".join(f"<p>{E(x)}</p>" for x in paras)
        body = self.page_hero(t["title"], t["desc"], t["img"],
                              [("首页", "index.html"), ("技术文章", "tech.html"), ("文章", None)], None, d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{html_body}
    <div class="note">本文为技术说明，参数以项目技术协议与现场实测为准。</div></div>
  {self.aside(d)}
</div></div></section>{self.cta(d)}'''
        tp = "/tech/" + t["slug"] + ".html"
        tld = {"@context":"https://schema.org","@type":"TechArticle","headline":t["title"],"description":t["desc"],
               "mainEntityOfPage":{"@type":"WebPage","@id":self.D+tp},"datePublished":t.get("date",""),"dateModified":t.get("date",""),
               "image":[self.D+"/assets/img/products/"+t["img"]],"inLanguage":"zh-CN","isAccessibleForFree":True,
               "author":{"@type":"Organization","name":p["name"],"url":self.D+"/"},"publisher":{"@type":"Organization","name":p["name"],"logo":{"@type":"ImageObject","url":self.D+"/assets/img/logo.svg"}}}
        self.page(t["title"] + "_能华机电", t["desc"], tp, body, d, active="tech",
                  extra=f'<script type="application/ld+json">{json.dumps(tld,ensure_ascii=False)}</script>'
                        f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("技术文章", "tech.html"), (t["title"], None)], tp)}</script>')

    # ---------- 资料下载 ----------
    def build_download(self):
        p = self.p
        cards = "".join(f'''<div class="n-item" style="padding:22px"><time>{d["tag"]}</time><h3 style="margin:6px 0">{E(d["title"])}</h3>
<p style="color:var(--gray);font-size:13.5px">{E(d["desc"])}</p>
<p style="margin-top:10px;font-size:13px"><a style="color:var(--blue)" href="{d["href"]}">{d["action"]} →</a></p></div>''' for d in p["downloads"])
        body = self.page_hero("资料下载", p["dl_page_p"], "p22.webp", [("首页", "index.html"), ("资料下载", None)], ["选型指南", "参数速查", "计算方法"]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{cards}</div>
<div class="note" style="margin-top:26px">资料为在线页面；需要完整版选型手册或参数表请在<a href="contact.html" style="color:var(--blue)">联系我们</a>留言，注明项目功率与电压等级，工程师发送对应版本。</div></div></section>{self.cta()}'''
        self.page("系留电源资料下载_选型指南与参数速查_能华机电", p["dl_page_p"], "/download.html", body, 0, active="tech")

    # ---------- 常见问题 ----------
    def build_faq(self):
        p = self.p
        groups = ""
        for g in p["faq_groups"]:
            items = "".join(f'<details><summary>{E(a)}</summary><div class="a">{E(b)}</div></details>' for a, b in g["items"])
            groups += f'<h2>{g["group"]}</h2><div class="faq">{items}</div>'
        all_faq = [x for g in p["faq_groups"] for x in g["items"]]
        body = self.page_hero("常见问题", "系留电源功率、电压、机载配对、线缆压降与安全保护的常见问题解答。", "p19.webp", [("首页", "index.html"), ("常见问题", None)], ["30+ 问答"]) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{groups}</div>
  {self.aside(0)}
</div></div></section>{self.cta()}'''
        self.page("系留电源常见问题_选型与配对_能华机电", "整理系留无人机电源功率选型、800V/1000V/1500V/2000V电压档、机载电源配对与线缆压降的常见问题解答。", "/faq.html", body, 0, active="",
                  extra=f'<script type="application/ld+json">{self.faq_schema(all_faq)}</script>')

    # ---------- 案例/典型配置 ----------
    def build_case_list(self):
        p = self.p
        items = "".join(f'''<article class="n-item"><a href="case/{c["slug"]}.html">
  <div class="thumb"><img src="assets/img/products/{c["img"]}" alt="{E(c["title"])}" loading="lazy"></div>
  <div class="bd"><time>{c["tag"]}</time><h3>{E(c["title"])}</h3><p>{E(c["brief"][:80])}…</p></div></a></article>''' for c in p["cases"])
        body = self.page_hero("典型配置", p["case_page_p"], "p4.webp", [("首页", "index.html"), ("典型配置", None)]) + f'''
<section class="sec"><div class="wrap"><div class="n-list">{items}</div>
  <div class="note" style="margin-top:26px">以上为典型配置参考，不代表具体项目业绩；容量、分组与接口按项目技术协议确定。</div></div></section>{self.cta()}'''
        self.page("典型配置_" + p["brand_kw"] + "_能华机电", p["case_page_p"], "/case.html", body, 0, active="case")

    def build_case_detail(self, c):
        p = self.p
        d = 1
        body_txt = "".join(f"<h2>{E(a)}</h2><p>{E(b)}</p>" for a, b in c["body"])
        rows = "".join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in c["table"])
        body = self.page_hero(c["title"], c["brief"], c["img"],
                              [("首页", "index.html"), ("典型配置", "case.html"), (c["tag"], None)], [c["tag"], c["cap"]], d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{body_txt}<h2>配置清单</h2><table class="tb">{rows}</table>
    <div class="note">本页为典型配置参考，不代表具体项目业绩；实际参数按项目工况确定。</div></div>
  {self.aside(d)}
</div></div></section>{self.cta(d)}'''
        self.page(c["title"] + "_能华机电", c["brief"], f'/case/{c["slug"]}.html', body, d, active="case")

    # ---------- 新闻 ----------
    def news_pages(self):
        ps = 48
        n = len(self.p["news"])
        return max(1, (n + ps - 1) // ps), ps

    def articles_for(self, terms, k=12):
        """从全量文章中按标题关键词均匀抽取 k 篇（结果缓存，供方案/行业页延伸阅读使用）。"""
        cache = getattr(self, "_artcache", None)
        if cache is None:
            cache = self._artcache = {}
        key = (tuple(terms), k)
        if key in cache:
            return cache[key]
        hits = [x for x in reversed(self.p["news"]) if any(t in x["title"] for t in terms)]
        if len(hits) > k:
            step = len(hits) / k
            hits = [hits[int(i * step)] for i in range(k)]
        cache[key] = hits[:k]
        return cache[key]

    def rel_articles_html(self, slug, d):
        terms = REL_TERMS.get(slug)
        if not terms:
            return ""
        arts = self.articles_for(terms)
        if not arts:
            return ""
        up = rel(d)
        lis = "".join(f'<li><a href="{up}news/{a["slug"]}.html">{E(a["title"])}</a></li>' for a in arts)
        return (f'<h2>延伸阅读</h2><ul>{lis}</ul>'
                f'<p class="note">更多相关文章见<a href="{up}news.html" style="color:var(--blue)">新闻资讯</a>与'
                f'<a href="{up}news/cat/industry.html" style="color:var(--blue)">行业应用</a>栏目。</p>')

    def _rel_for(self, n, k=6):
        """相关阅读：同类别相邻 k 篇（O(1) 索引，环形取相邻，避免 O(N^2) 过滤）。"""
        if getattr(self, "_relcache", None) is None:
            news = self.p["news"]
            bycat = {}
            for i, x in enumerate(news):
                bycat.setdefault(x.get("cat", ""), []).append(i)
            relmap = {}
            for cat, idxs in bycat.items():
                m = len(idxs)
                if m <= 1:
                    continue
                step = min(k, m - 1)
                for j, idx in enumerate(idxs):
                    relmap[idx] = [idxs[(j + d) % m] for d in range(1, step + 1)]
            slug2idx = {x["slug"]: i for i, x in enumerate(news)}
            self._relcache = (relmap, slug2idx)
        relmap, slug2idx = self._relcache
        i = slug2idx.get(n["slug"])
        picks = relmap.get(i, []) if i is not None else []
        return [self.p["news"][j] for j in picks[:k]]

    # ---------- 资讯分类聚合页 ----------
    CAT_INTRO = {
        "buy": ("系留电源采购与报价", "汇总系留无人机地面电源的采购流程、报价影响因素、配置清单核对、交货周期、验收标准与合同技术条款等文章，帮助采购与项目人员把功率、电压档、线缆长度与机载电源配对一次说清，减少反复询价与配置返工。"),
        "select": ("系留电源选型指南", "按电压档（800V/1000V/1500V/2000V）、功率等级（3–60kW）、机载电源配对、线缆截面与压降、单相三相输入等维度整理选型文章，给出不同载荷、悬停高度与续航目标下的配置思路与常见误区。"),
        "tech": ("系留电源技术文章", "覆盖高压直流变换、PFC 与 LLC 拓扑、绝缘与安规、线缆压降与热管理、并机均流、EMC 与保护逻辑等方向的技术说明，讲清原理、参数口径与工程落地要点。"),
        "fault": ("系留电源维护与故障", "整理地面电源与机载电源的日常巡检、散热清洁、连接器与线缆检查、过压过流告警、输入缺相、均流异常等故障的排查步骤与维护周期建议，降低现场停机时间。"),
        "industry": ("系留电源行业应用", "面向应急照明、通信中继、消防救援、公安安防、电力巡检、石油化工、广电影视、森林防火与边海防等场景，说明系留供电的配置差异、作业流程与典型案例思路。"),
    }

    def build_cat_hubs(self):
        p = self.p
        news = p["news"]
        bycat = {}
        for x in news:
            bycat.setdefault(x.get("cat", ""), []).append(x)
        for idx, (k, v) in enumerate(CATS):
            arr = list(reversed(bycat.get(v, [])))
            total = len(arr)
            show = arr[:200]
            d = 2
            up = rel(d)
            title_kw, intro = self.CAT_INTRO[k]
            others = "".join(f'<a href="{k2}.html" style="display:inline-block;margin:0 10px 8px 0;padding:5px 12px;border:1px solid #d9dee8;border-radius:16px;font-size:13.5px">{v2}（{len(bycat.get(v2, []))}）</a>'
                             for k2, v2 in CATS if k2 != k)
            items = "".join(f'''<li><a href="{up}news/{n["slug"]}.html"><time>{n["date"]}</time>
  <div><h3>{E(n["title"])}</h3><p>{E(n["desc"])}</p></div><span class="arw">→</span></a></li>''' for n in show)
            body = self.page_hero(title_kw + "大全", f"系留无人机{title_kw}栏目，收录 {total} 篇相关文章，按发布时间倒序排列，先读最新 200 篇。", "p4.webp",
                                  [("首页", "index.html"), ("新闻资讯", "news.html"), (v, None)], [f"共 {total} 篇", title_kw], d) + f'''
<section class="sec"><div class="wrap"><div class="prose" style="max-width:100%"><p>{E(intro)}</p>
<p>本栏目共 <strong>{total}</strong> 篇，下方列出最新 {len(show)} 篇；更早文章可在<a href="{up}news.html" style="color:var(--blue)">新闻资讯</a>按页翻阅，或前往<a href="{up}sitemap.html" style="color:var(--blue)">网站地图</a>查看全站栏目。</p></div>
<div style="margin:18px 0 6px;font-size:14px"><strong style="color:var(--navy)">其他分类：</strong>{others}</div>
<div class="news-list" style="margin-top:14px"><ul>{items}</ul></div>
<div class="pager" style="text-align:center;margin-top:26px"><a class="btn line" href="{up}news.html">查看全部 {len(news)} 篇资讯 →</a></div>
</div></section>{self.cta(d)}'''
            path = f"/news/cat/{k}.html"
            self.page(f"{title_kw}大全_{title_kw}_能华机电",
                      f"系留无人机{title_kw}大全，共 {total} 篇：{intro}",
                      path, body, d, active="news",
                      extra=f'<script type="application/ld+json">{self.crumb_ld([("首页", "index.html"), ("新闻资讯", "news.html"), (v, None)], path)}</script>'
                            f'<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"CollectionPage","name":title_kw,"url":self.D+path,"isPartOf":{"@type":"WebSite","name":p["name"],"url":self.D+"/"}},ensure_ascii=False)}</script>')

    # ---------- HTML 网站地图 ----------
    def build_sitemap_page(self):
        p = self.p
        news = list(reversed(p["news"]))[:120]
        def block(title, links):
            return f'<div class="box" style="padding:22px"><h2 style="font-size:19px;margin:0 0 10px">{title}</h2><ul style="line-height:1.9">' + "".join(
                f'<li><a href="{h}">{E(t)}</a></li>' for t, h in links) + "</ul></div>"
        core = [("首页", "index.html"), ("产品中心", "product.html"), ("解决方案", "solution.html"), ("应用行业", "industry.html"),
                ("技术文章", "tech.html"), ("典型配置", "case.html"), ("新闻资讯", "news.html"), ("资料下载", "download.html"),
                ("常见问题", "faq.html"), ("关于我们", "about.html"), ("联系我们", "contact.html"), ("English", "en/index.html")]
        cols = [
            block("核心页面", core),
            block("产品线", [(l["name"], f'product/{l["slug"]}.html') for l in p["lines"]] + [("全部产品", "product.html")]),
            block("解决方案", [(s["name"], f'solution/{s["slug"]}.html') for s in p["solutions"]]),
            block("应用行业", [(i["name"], f'industry/{i["slug"]}.html') for i in p["industries"]]),
            block("产品型号", [(x["name"], f'product/{x["slug"]}.html') for x in p["products"]]),
            block("技术文章", [(t["title"], f'tech/{t["slug"]}.html') for t in p["tech"]]),
            block("典型配置", [(c["title"], f'case/{c["slug"]}.html') for c in p["cases"]]),
            block("资讯分类", [(v, f'news/cat/{k}.html') for k, v in CATS]),
            block("最新资讯", [(n["title"], f'news/{n["slug"]}.html') for n in news]),
        ]
        body = self.page_hero("网站地图", "济南能华机电系留电源全站导航：产品线、型号、解决方案、应用行业、技术文章、资讯分类与最新文章直达。", "p8.webp",
                              [("首页", "index.html"), ("网站地图", None)]) + f'''
<section class="sec"><div class="wrap"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px">{"".join(cols)}</div>
<p class="note" style="margin-top:22px">以上为栏目与最新内容入口；全站 {len(p["news"])} 篇文章的完整清单见 <a href="sitemap.xml" style="color:var(--blue)">sitemap.xml</a>，最新 120 篇另见 <a href="rss.xml" style="color:var(--blue)">RSS</a> 与 <a href="ai-index.json" style="color:var(--blue)">AI 索引</a>。</p>
</div></section>{self.cta()}'''
        self.page("网站地图_系留电源网站全站导航_能华机电", "济南能华机电系留电源官方网站地图：集中列出产品线、产品型号、解决方案、应用行业、技术文章、资讯分类与最新文章入口，便于快速定位所需页面。",
                  "/sitemap.html", body, 0, active="")

    def build_news_list(self):
        p = self.p
        news = p["news"]
        npages, ps = self.news_pages()
        total = len(news)
        for page in range(1, npages + 1):
            chunk = news[(page - 1) * ps: page * ps]
            pre = "news/" if page == 1 else "../"
            d = 0 if page == 1 else 2
            items = "".join(f'''<li><a href="{pre}{n["slug"]}.html"><time>{n["date"]}</time>
  <div><h3>{E(n["title"])}</h3><p>{E(n["desc"])}</p></div><span class="arw">→</span></a></li>''' for n in chunk)
            pager = ""
            if npages > 1:
                def phref(pg):
                    if page == 1:
                        return "news.html" if pg == 1 else f"news/page/{pg}.html"
                    return "../../news.html" if pg == 1 else f"{pg}.html"

                def plink(pg, label, cur=False):
                    if cur:
                        return f'<b style="padding:6px 12px;border-radius:6px;background:var(--brand);color:#fff">{label}</b>'
                    return f'<a style="padding:6px 12px;border:1px solid #d9dee8;border-radius:6px" href="{phref(pg)}">{label}</a>'

                bits = []
                if page > 1:
                    bits.append(plink(page - 1, "上一页"))
                nums = sorted(set([1, npages] + list(range(max(1, page - 2), min(npages, page + 2) + 1))))
                prev = 0
                for k in nums:
                    if k - prev > 1:
                        bits.append('<span style="padding:6px 4px">…</span>')
                    bits.append(plink(k, str(k), k == page))
                    prev = k
                if page < npages:
                    bits.append(plink(page + 1, "下一页"))
                pager = '<div class="pager" style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:26px;align-items:center">' + "".join(bits) + "</div>"
            h1 = "新闻资讯" if page == 1 else f"新闻资讯（第 {page} 页）"
            crumb = [("首页", "index.html"), ("新闻资讯", None)] if page == 1 else [("首页", "index.html"), ("新闻资讯", "news.html"), (f"第 {page} 页", None)]
            hero_desc = p["news_page_p"] if page == 1 else f"第 {page} 页，共 {total} 篇系留电源技术、选型与采购文章。"
            pre_cat = "news/cat/" if page == 1 else "../cat/"
            hubs = "".join(f'<a href="{pre_cat}{k}.html" style="display:inline-block;margin:0 10px 8px 0;padding:5px 12px;border:1px solid #d9dee8;border-radius:16px;font-size:13.5px">{v}</a>' for k, v in CATS)
            body = self.page_hero(h1, hero_desc, "p2.webp", crumb, d=d) + f'''
<section class="sec"><div class="wrap"><div style="margin-bottom:16px;font-size:14px"><strong style="color:var(--navy)">分类直达：</strong>{hubs}</div>
<p class="note" style="margin-bottom:14px">共 {total} 篇文章 · 第 {page} / {npages} 页</p><div class="news-list"><ul>
<!-- NEWS_ITEMS_START -->{items}<!-- NEWS_ITEMS_END -->
</ul></div>{pager}</div></section>{self.cta(d)}'''
            if page == 1:
                self.page("新闻资讯_" + p["brand_kw"] + "_能华机电", p["news_page_p"], "/news.html", body, 0, active="news")
            else:
                title = f"新闻资讯第{page}页_{p['brand_kw']}_能华机电"
                desc = f"系留无人机电源新闻资讯第 {page} 页（共 {total} 篇）：{p['news_page_p']}"
                self.page(title, desc, f"/news/page/{page}.html", body, 2, active="news")

    def build_news_detail(self, n):
        p = self.p
        d = 1
        txt = ""
        for a, b in n["body"]:
            txt += f"<h2>{E(a)}</h2>" + "".join(f"<p>{E(x)}</p>" for x in ([b] if isinstance(b, str) else b))
        rels = self._rel_for(n)
        rel_news = ""
        if rels:
            rel_news = '<div class="box"><h4>相关阅读</h4><ul>' + "".join(
                f'<li><a href="{x["slug"]}.html">{E(x["title"])}</a></li>' for x in rels) + "</ul></div>"
        cat = n.get("cat", "技术文章")
        ckey = CAT_KEY.get(cat, "tech")
        crumb = [("首页", "index.html"), ("新闻资讯", "news.html"), (cat, f"news/cat/{ckey}.html"), (n["title"], None)]
        body = self.page_hero(n["title"], n["desc"], n["img"],
                              [("首页", "index.html"), ("新闻资讯", "news.html"), (cat, f"news/cat/{ckey}.html")],
                              [n["date"], cat], d) + f'''
<section class="article"><div class="wrap"><div class="article-grid">
  <div class="prose">{txt}<div class="note">本文为技术说明，参数以项目技术协议与现场实测为准。</div></div>
  {self.aside(d, rel_news=rel_news)}
</div></div></section>{self.cta(d)}'''
        npath = f'/news/{n["slug"]}.html'
        nld = {"@context":"https://schema.org","@type":"NewsArticle","headline":n["title"],"description":n["desc"],
               "datePublished":n["date"],"dateModified":n["date"],"articleSection":cat,
               "mainEntityOfPage":{"@type":"WebPage","@id":self.D+npath},"inLanguage":"zh-CN","isAccessibleForFree":True,
               "image":[self.D+"/assets/img/products/"+n["img"]],
               "author":{"@type":"Organization","name":p["name"],"url":self.D+"/"},
               "publisher":{"@type":"Organization","name":p["name"],"logo":{"@type":"ImageObject","url":self.D+"/assets/img/logo.svg"}}}
        if rels:
            nld["relatedLink"] = [self.D+"/news/"+x["slug"]+".html" for x in rels[:4]]
        self.page(n["title"] + "_能华机电", n["desc"], npath, body, d, active="news",
                  extra=f'<script type="application/ld+json">{json.dumps(nld,ensure_ascii=False)}</script>'
                        f'<script type="application/ld+json">{self.crumb_ld(crumb, npath)}</script>')

    # ---------- 关于/联系/404 ----------
    def build_about(self):
        p = self.p
        std = "".join(f"<li>{E(x)}</li>" for x in p["standards"])
        kpi = "".join(f'<div style="background:#F5F7FA"><b style="color:var(--navy)">{k[0]}</b><small style="color:var(--gray)">{k[1]}</small></div>' for k in p["kpis"])
        caps = "".join(f'<div class="f-item"><span class="num">0{n+1}</span><h3>{E(a)}</h3><p>{E(b)}</p></div>' for n, (a, b) in enumerate(p["capabilities"]))
        body = self.page_hero(p["about_page_h"], p["about_page_p"], "p8.webp", [("首页", "index.html"), ("关于我们", None)], ["济南", p["brand_kw"], "源头厂家"]) + f'''
<section class="sec"><div class="wrap"><div class="about-grid">
  <div><h2 style="margin-top:0">{p["about_page_h2"]}</h2>
    {"".join(f"<p>{E(x)}</p>" for x in p["about_paras"])}
    <h2 style="margin-top:34px">我们遵循的标准</h2><ul class="prose" style="margin-top:10px">{std}</ul></div>
  <div class="about-visual"><span class="tag">{p["about_tag"]}</span>
    <img src="assets/img/products/{p["about_img"]}" alt="地面系留电源柜" loading="lazy"></div>
</div><div class="kpi" style="margin-top:48px;background:#E3E8EF">{kpi}</div></div></section>
<section class="sec alt"><div class="wrap">{self.sec_head("CAPABILITY", "制造与服务能力", p["cap_sub"])}
  <div class="f-grid">{caps}</div></div></section>{self.cta()}'''
        self.page("关于我们_系留电源厂家能华机电", p["about_page_p"], "/about.html", body, 0, active="about")

    def build_contact(self):
        p = self.p
        body = self.page_hero("联系我们", "电话、微信、邮箱任选；提交功率、电压等级与现场条件，24 小时内给出选型建议。", "p13.webp",
                              [("首页", "index.html"), ("联系我们", None)], ["24h 响应"]) + f'''
<section class="sec"><div class="wrap"><div class="two-col">
  <div class="prose"><h2 style="margin-top:0">在线询盘</h2>
    <form id="inq" class="box" style="padding:22px;border:1px solid var(--line);background:#fff">
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
        <label>姓名<input name="name" required style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>公司<input name="company" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>手机 / 微信<input name="phone" required style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
        <label>邮箱<input name="email" type="email" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px"></label>
      </div>
      <label style="display:block;margin-top:12px">需求产品
        <select name="product" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px">
          <option>地面系留电源（800V/1000V/1500V/2000V）</option><option>机载系留电源（低压48–96V）</option><option>机载系留电源（中高压300–1000V）</option>
          <option>系留线缆 / 收放线装置</option><option>选型方案与定制</option><option>其他</option></select></label>
      <label style="display:block;margin-top:12px">功率 / 电压 / 现场条件
        <textarea name="message" rows="4" style="width:100%;padding:9px;border:1px solid var(--line);margin-top:4px" placeholder="例：起飞重量 15kg，作业高度 120m，照明载荷 4kW，电池 14S，求地面+机载配对方案"></textarea></label>
      <button class="btn" type="submit" style="margin-top:14px;border:0;cursor:pointer">提交询盘</button>
      <p id="inqmsg" style="font-size:13px;margin-top:10px;color:var(--gray)">提交后将发送到 18766446695@163.com，24 小时内回复；也可直接致电 {p["tel"]}。</p>
    </form>
    <script>
    (function(){{var f=document.getElementById('inq');if(!f)return;f.addEventListener('submit',function(e){{
      e.preventDefault();var b=f.querySelector('button'),m=document.getElementById('inqmsg');
      var d={{access_key:'dfc20db7-5da1-45a6-b925-7d88fa3fe0f0',subject:'【官网询盘】无人机系留电源官网 - xiliu.nhpwr.com — '+f.name.value+' / '+(f.company.value||'个人'),name:f.name.value,company:f.company.value,phone:f.phone.value,email:f.email.value,product:f.product.value,message:f.message.value,page:location.href}};
      b.disabled=true;b.textContent='提交中…';
      fetch('https://api.web3forms.com/submit',{{method:'POST',headers:{{'Content-Type':'application/json','Accept':'application/json'}},body:JSON.stringify(d)}})
      .then(function(r){{return r.json()}}).then(function(j){{if(!j||!j.success)throw new Error('fail');m.textContent='已收到，工程师会在 24 小时内联系您。';m.style.color='#1657B8';b.textContent='已提交';}})
      .catch(function(){{m.textContent='网络异常，请直接致电 {p["tel"]} 或微信 {p["mobile"]}。';b.disabled=false;b.textContent='重新提交';}});
    }});}})();
    </script>
    <h2>公司信息</h2>
    <table class="tb"><tr><th>公司名称</th><td>{p["name"]}</td></tr>
      <tr><th>地址</th><td>{p["addr"]}</td></tr>
      <tr><th>电话</th><td>{p["tel"]}</td></tr>
      <tr><th>手机 / 微信</th><td>{p["mobile"]}</td></tr>
      <tr><th>WhatsApp</th><td>{p["whatsapp"]}</td></tr>
      <tr><th>邮箱</th><td>{p["email"]}</td></tr></table>
    <h2>询价请提供</h2><ul><li>系统容量（kW/MW）与直流母线电压（240V / 336V / 800V）</li>
      <li>负载类型：服务器 / 通信设备 / 空调与监控等 AC 负载</li>
      <li>电池配置与备电时长要求</li><li>项目地点、交期与是否需要现场调试</li></ul>
    <div class="note">本站为产品展示与技术说明站点，不提供在线支付；报价与合同走线下流程。</div></div>
  <div class="aside" style="margin:0">
    <div class="box contact-box"><h4>扫码加微信</h4><p>发送功率与工况即可获取选型建议。</p>
      <img src="assets/img/qr-wechat.jpg" alt="客服微信二维码" style="width:190px;margin:8px auto 0;border-radius:4px">
      <div class="tel" style="margin-top:12px">{p["tel"]}</div>
      <p style="margin-top:6px">手机/微信 {p["mobile"]}</p></div>
    <div class="box"><h4>工作时间</h4><ul><li>周一至周六 8:30–17:30</li><li>节假日留言，次日回复</li></ul></div>
  </div>
</div></div></section>'''
        self.page("联系我们_系留电源选型与报价_能华机电", "电话 0531-68684888，手机/微信 18766446695，邮箱 18766446695@163.com。", "/contact.html", body, 0, active="contact")

    def build_404(self):
        body = '''<section class="sec" style="padding:120px 0;text-align:center"><div class="wrap">
  <div class="eyebrow">404</div><h1 style="font-size:42px;margin:10px 0">页面不存在</h1>
  <p style="color:#5B6C85">链接可能已调整，可返回首页或从产品中心重新查找。</p>
  <div style="margin-top:22px"><a class="btn" href="/index.html">返回首页</a></div></div></section>'''
        self.page("页面不存在_能华机电", "页面不存在。", "/404.html", body, 0)

    # ---------- 英文站 ----------
    def build_en(self):
        p = self.p
        def en_page(path, title, desc, body, active=""):
            ON = ' class="on"'
            nav = "".join(f'<a href="{h}"{ON if k==active else ""}>{t}</a>' for h, t, k in p["en_nav"])
            en_ld = json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": self.p["name_en"], "alternateName": self.p["name"], "url": self.D + "/en/index.html", "logo": self.D + "/assets/img/logo.svg", "telephone": "+86-531-68684888", "email": self.p["email"], "address": {"@type": "PostalAddress", "streetAddress": "Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone", "addressLocality": "Jinan", "addressRegion": "Shandong", "addressCountry": "CN"}}, ensure_ascii=False)
            en_wp = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": self.D + path, "inLanguage": "en", "isPartOf": {"@type": "WebSite", "name": self.p["brand_en"], "url": self.D + "/en/index.html"}}, ensure_ascii=False)
            doc = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<meta name="keywords" content="tethered drone power supply, ground tethered power supply, airborne power module, 800V tethered power, 1000V tethered power, 1500V tethered power, 2000V tethered power, UAV DC-DC converter">
<link rel="canonical" href="{self.D}{path}">
<link rel="alternate" hreflang="zh-CN" href="{self.D}/index.html">
<link rel="alternate" hreflang="en" href="{self.D}{path}">
<link rel="alternate" hreflang="x-default" href="{self.D}/index.html">
<meta property="og:type" content="website"><meta property="og:site_name" content="{E(self.p["name_en"])}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{self.D}{path}">
<meta property="og:image" content="{self.D}/assets/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{self.D}/assets/img/og.jpg">
<link rel="icon" href="../assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../assets/css/site.css"><link rel="stylesheet" href="../assets/css/theme.css">
<script type="application/ld+json">{en_ld}</script>
<script type="application/ld+json">{en_wp}</script>
</head><body>
<div class="topbar"><div class="wrap"><div class="tb-l"><span><i class="dot"></i>Tethered UAV Power · Ground DC 0-2000V · Airborne DC 0-1000V</span></div>
<div class="tb-r"><a href="tel:{p["tel"]}">{p["tel"]}</a><a href="mailto:{p["email"]}">{p["email"]}</a><a class="lang" href="../index.html">中文</a></div></div></div>
<header class="header"><div class="wrap"><a class="logo" href="index.html"><svg class="logo-mark" viewBox="0 0 48 48"><rect x="1" y="1" width="46" height="46" rx="6" fill="#1657B8"/><path d="M12 34V14h5.6l8.4 12.6V14H32v20h-5.6L18 21.4V34z" fill="#fff"/><rect x="12" y="37" width="24" height="2.6" fill="#E8752A"/></svg><span class="logo-txt"><strong>NENGHUA POWER</strong><span>TETHERED UAV POWER</span></span></a>
<nav class="nav">{nav}</nav></div></header>
<main class="main">{body}</main>
<footer class="footer"><div class="wrap"><div class="ft-top" style="display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:24px">
<div><h4>NENGHUA POWER · Jinan Nenghua Electromechanical Equipment Co., Ltd.</h4><p>Ground tethered power supplies (DC 0-2000V, 800/1000/1500/2000V, 5-60kW) and airborne DC-DC modules (DC 0-1000V, 3-40kW) for tethered UAVs. Factory in Jinan, Shandong, China.</p><p>Tel: +86 531 6868 4888 · Mobile/WeChat/WhatsApp: +86 187 6644 6695 · {p["email"]}</p></div>
<div><h4>Index</h4><ul><li><a href="../sitemap.xml">sitemap.xml</a></li><li><a href="../robots.txt">robots.txt</a></li><li><a href="../llms.txt">llms.txt</a></li><li><a href="../llms-full.txt">llms-full.txt</a></li><li><a href="../ai-index.json">AI index</a></li><li><a href="../rss.xml">RSS</a></li></ul></div>
<div><h4>WeChat</h4><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code" style="width:120px;border-radius:4px"><p style="font-size:13px;margin-top:6px">WeChat / WhatsApp +86 187 6644 6695</p></div></div>
<div class="ft-bot"><span>© {p["year"]} {p["name_en"]}</span><span>Tel +86 531 6868 4888 · Mobile/WeChat/WhatsApp +86 187 6644 6695 · {p["email"]} · <a href="../index.html">中文站</a></span></div></div></footer>
<div class="service" id="service">
  <a class="sbtn acc" href="contact.html"><svg viewBox="0 0 24 24"><path d="M4 5h16v11H9l-5 4z"/></svg>Quote</a>
  <a class="sbtn" href="tel:{p["tel"]}"><svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-3 2c1 3 3 5 6 6l2-3 5 2v4c0 1-1 2-2 2C10 21 3 14 3 6c0-1 1-2 2-2z"/></svg>Tel</a>
  <button class="sbtn" id="wxbtn"><svg viewBox="0 0 24 24"><path d="M9 4C5 4 2 6.7 2 10c0 2 1.2 3.7 3 4.8L4.5 17 7 15.6c.6.2 1.3.3 2 .3 3.9 0 7-2.6 7-5.9S12.9 4 9 4z"/></svg>WeChat</button>
  <a class="sbtn" href="https://wa.me/8618766446695" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 0 0-7.7 13.6L3 21l4.6-1.2A9 9 0 1 0 12 3z"/></svg>WA</a>
  <div class="pop" id="wxpop"><b>WeChat · +86 187 6644 6695</b><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code"><p>Scan to add us. Send take-off weight, operating height and payload power for a selection proposal.</p></div>
</div><button class="to-top" id="totop" aria-label="Back to top">↑</button>
<script>(function(){{var w=document.getElementById('wxbtn'),p=document.getElementById('wxpop');if(w)w.addEventListener('click',function(e){{e.preventDefault();p.classList.toggle('show')}});document.addEventListener('click',function(e){{if(p&&p.classList.contains('show')&&!p.contains(e.target)&&!w.contains(e.target))p.classList.remove('show')}});var t=document.getElementById('totop');if(t)t.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}})}});}})();</script>
</body></html>'''
            self.w(path, doc)

        def card(x):
            return f'''<article class="p-card"><div class="fig"><img src="../assets/img/products/{x["img"]}" alt="{E(x["en"])}" loading="lazy"></div>
  <div class="bd"><h3>{E(x["en"])}</h3><div class="spec">{x["en_spec"]}</div><p class="desc">{E(x["en_brief"])}</p></div></article>'''
        en_cards = "".join(card(x) for x in p["products"] if x["line"] in ("tg1000", "ta-lv"))
        en_line_cards = []
        for l in p["lines"]:
            its = [x for x in p["products"] if x["line"] == l["key"]]
            en_line_cards.append(f'''<div class="box" style="padding:22px;border:1px solid var(--line);background:#fff"><h3 style="font-size:19px;color:var(--navy);margin-bottom:6px"><a href="{l["key"]}.html">{E(l["en_name"])}</a></h3>
<div class="spec" style="color:var(--blue);font-size:13px;font-weight:600">{E(l["en_brief"])}</div>
<p style="color:var(--gray);font-size:13px;margin:8px 0 10px">{len(its)} models: {", ".join(x["m"] if "m" in x else x["name"].split()[0] for x in its)}</p>
<a class="btn line" href="{l["key"]}.html">View line →</a></div>''')
        body = f'''<section class="hero"><div class="wrap"><div>
  <div class="hero-eyebrow" style="letter-spacing:2px">TETHERED UAV POWER · GROUND DC 0-2000V · AIRBORNE DC 0-1000V</div>
  <h1>Tethered Drone Power<br><em style="color:#FFB27A">Ground DC 0-2000V</em></h1>
  <p class="lead">Ground tethered power supplies with DC 0-2000V continuous adjustable output (800/1000/1500/2000V, 5-60kW) and airborne DC-DC modules accepting 200-2000VDC and outputting DC 0-1000V (48-1000V, 3-40kW). One pairing table for voltage, power and mission.</p>
  <div class="hero-btns"><a class="btn" href="contact.html">Get a Quote</a><a class="btn ghost" href="products.html">Explore Products →</a></div>
  <div class="hero-points"><div><b>0-2000<span>V</span></b><small>Ground output</small></div><div><b>0-1000<span>V</span></b><small>Airborne output</small></div><div><b>3-60<span>kW</span></b><small>Power range</small></div></div></div>
  <div class="hero-visual"><div class="halo"></div><img src="../assets/img/products/{p["hero_img"]}" alt="1000V ground tethered power supply"></div></div></section>
<section class="sec"><div class="wrap"><h2>Six product lines</h2><p class="sub" style="color:var(--gray)">Ground power in four voltage tiers (800/1000/1500/2000V) and airborne modules in low voltage (48-96V) and medium/high voltage (300-1000V).</p>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:24px">{"".join(en_line_cards)}</div></div></section>
<section class="sec alt"><div class="wrap"><h2>Featured products</h2>
  <div class="p-grid" style="margin-top:22px">{en_cards}</div></div></section>
<section class="sec"><div class="wrap"><h2>Why tethered power</h2>
  <p style="color:var(--gray);max-width:820px">A tethered UAV replaces the battery with a cable: the ground supply converts AC mains or generator power into high-voltage DC (up to 2000V), the tether carries it to the airborne module, which steps it down to the battery bus or platform bus. Higher voltage means lower current, lighter cable and longer tether. With ground power available, flight time is no longer limited by battery capacity.</p>
  <div class="kpi" style="background:#E3E8EF"><div style="background:#F5F7FA"><b style="color:var(--navy)">96-97%</b><small style="color:var(--gray)">Design efficiency</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">4 tiers</b><small style="color:var(--gray)">800/1000/1500/2000V</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">8 outputs</b><small style="color:var(--gray)">48-1000V airborne</small></div><div style="background:#F5F7FA"><b style="color:var(--navy)">24h</b><small style="color:var(--gray)">Continuous flight</small></div></div>
</div></section>
<section class="sec alt"><div class="wrap"><h2>Contact</h2><p>Email: <a href="mailto:{p["email"]}" style="color:var(--blue)">{p["email"]}</a> · Tel: {p["tel"]} · Mobile/WeChat/WhatsApp: +86 187 6644 6695</p>
<p>{p["name_en"]}, Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China</p>
<p style="margin-top:12px"><a class="btn" href="contact.html">Send an inquiry →</a></p></div></section>'''
        en_page("/en/index.html", p["en_title"], p["en_desc"], body, "index")

        body = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><em style="color:#fff">Products</em></div><h1>Products</h1><p>Ground tethered power supplies (DC 0-2000V) and airborne DC-DC modules (DC 0-1000V) for tethered UAVs.</p></div><div class="ph-img"><img src="../assets/img/products/p19.webp" alt="Ground tethered power supply"></div></div></section>
<section class="sec"><div class="wrap"><div class="p-grid">{"".join(card(x) for x in p["products"])}</div></div></section>'''
        en_page("/en/products.html", "Tethered UAV Power Products | Ground 0-2000V · Airborne 0-1000V — Nenghua", "Ground tethered power supplies 800/1000/1500/2000V and airborne DC-DC modules 48-1000V for tethered UAVs. Factory direct, OEM/ODM.", body, "products")

        for l in p["lines"]:
            items = [x for x in p["products"] if x["line"] == l["key"]]
            cards = "".join(card(x) for x in items)
            en_body = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><a href="products.html">Products</a><span>/</span><em style="color:#fff">{E(l["en_name"])}</em></div><h1>{E(l["en_name"])}</h1><p>{E(l["en_brief"])}</p></div><div class="ph-img"><img src="../assets/img/products/{l["img"]}" alt="{E(l["en_name"])}"></div></div></section>
<section class="sec"><div class="wrap"><div class="p-grid">{cards}</div>
<p style="margin-top:24px;color:var(--gray)">{E(l["en_summary"])}</p>
<p style="margin-top:18px"><a class="btn" href="contact.html">Request a quote →</a></p></div></section>'''
            en_page(f"/en/{l['key']}.html", l["en_name"] + " Manufacturer | Nenghua", l["en_brief"], en_body, l["key"])

        cbody = f'''<section class="page-hero"><div class="wrap"><div><div class="crumb"><a href="index.html">Home</a><span>/</span><em style="color:#fff">Contact</em></div><h1>Contact us</h1><p>Send take-off weight, operating height, payload power and battery series — we reply within 24 hours.</p></div><div class="ph-img"><img src="../assets/img/products/p13.webp" alt="Ground tethered power supply"></div></div></section>
<section class="sec"><div class="wrap"><div class="two-col"><div class="prose">
<h2 style="margin-top:0">Company</h2><table class="tb"><tr><th>Company</th><td>{p["name_en"]}</td></tr><tr><th>Address</th><td>Rm 1506, Building 1, Lianhe Caifu Plaza, High-tech Zone, Jinan, Shandong, China</td></tr>
<tr><th>Tel</th><td>+86 531 6868 4888</td></tr><tr><th>Mobile / WeChat / WhatsApp</th><td>+86 187 6644 6695</td></tr><tr><th>Email</th><td><a href="mailto:{p["email"]}" style="color:var(--blue)">{p["email"]}</a></td></tr></table>
<h2>What to send</h2><ul><li>Take-off weight and hover power of the UAV</li><li>Operating height and tether cable length</li><li>Payload power and battery series (14S-24S) or platform bus voltage</li></ul></div>
<div class="aside" style="margin:0"><div class="box contact-box"><h4>WeChat / WhatsApp</h4><img src="../assets/img/qr-wechat.jpg" alt="WeChat QR code" style="width:190px;margin:8px auto 0;border-radius:4px"><div class="tel" style="margin-top:12px">+86 187 6644 6695</div></div></div></div></div></section>'''
        en_page("/en/contact.html", "Contact — Tethered UAV Power Supply Manufacturer | Nenghua", "Contact Jinan Nenghua for ground tethered power supplies DC 0-2000V and airborne modules DC 0-1000V. Tel +86 531 6868 4888.", cbody, "contact")

    # ---------- 资源与索引 ----------
    def assets(self):
        src = os.path.join(BASE, "src_img", "products")
        dst = os.path.join(self.dir, "assets", "img")
        os.makedirs(dst, exist_ok=True)
        os.makedirs(os.path.join(self.dir, "assets", "css"), exist_ok=True)
        shutil.copy(os.path.join(BASE, "site.css"), os.path.join(self.dir, "assets", "css", "site.css"))
        open(os.path.join(self.dir, "assets", "css", "theme.css"), "w", encoding="utf-8").write(
            "/* 无人机系留电源站主题 */\n:root{--brand:#0A2B5C;--brand-2:#1657B8;--accent:#E8752A;}\n")
        os.makedirs(os.path.join(dst, "products"), exist_ok=True)
        for f in os.listdir(src):
            if f.endswith(".webp"):
                shutil.copy(os.path.join(src, f), os.path.join(dst, "products", f))
        # 清理历史遗留 PNG（已统一转 WebP，避免默认旧图与新引用并存）
        for f in os.listdir(os.path.join(dst, "products")):
            if f.endswith(".png"):
                os.remove(os.path.join(dst, "products", f))
        for f in ("qr-wechat.jpg", "favicon.svg", "logo.svg", "og.jpg"):
            s = os.path.join(BASE, "src_img", f) if os.path.exists(os.path.join(BASE, "src_img", f)) else os.path.join(BASE, "assets", f)
            if os.path.exists(s):
                shutil.copy(s, os.path.join(dst, f))
        open(os.path.join(self.dir, ".nojekyll"), "w").write("")
        open(os.path.join(self.dir, "CNAME"), "w").write("xiliu.nhpwr.com\n")
        keyf = os.path.join(BASE, "tools", "indexnow.json")
        if os.path.exists(keyf):
            k = json.load(open(keyf, encoding="utf-8"))["key"]
            open(os.path.join(self.dir, k + ".txt"), "w").write(k)

    def sitemap_files(self):
        p = self.p
        paths = [("/index.html", "1.0"), ("/product.html", "0.9"), ("/solution.html", "0.9"), ("/industry.html", "0.8"),
                 ("/tech.html", "0.7"), ("/case.html", "0.7"), ("/news.html", "0.7"), ("/download.html", "0.6"),
                 ("/faq.html", "0.7"), ("/about.html", "0.5"), ("/contact.html", "0.7")]
        paths += [(f'/product/{l["slug"]}.html', "0.9") for l in p["lines"]]
        paths += [(f'/product/{x["slug"]}.html', "0.9") for x in p["products"]]
        paths += [(f'/solution/{s["slug"]}.html', "0.8") for s in p["solutions"]]
        paths += [(f'/industry/{i["slug"]}.html', "0.8") for i in p["industries"]]
        paths += [(f'/tech/{t["slug"]}.html', "0.6") for t in p["tech"]]
        paths += [(f'/case/{c["slug"]}.html', "0.6") for c in p["cases"]]
        paths += [("/en/index.html", "0.7"), ("/en/products.html", "0.6")]
        paths += [(f'/en/{l["key"]}.html', "0.6") for l in p["lines"]]
        paths += [("/en/contact.html", "0.6")]
        paths += [(f'/news/cat/{k}.html', "0.6") for k, _ in CATS]
        paths += [("/sitemap.html", "0.3")]
        npages, _ = self.news_pages()
        paths += [(f'/news/page/{k}.html', "0.3") for k in range(2, npages + 1)]
        paths += [(f'/news/{n["slug"]}.html', "0.6") for n in p["news"]]
        bd = p["build_date"]
        urls = [f'  <url><loc>{self.D}{u}</loc><lastmod>{bd}</lastmod><changefreq>weekly</changefreq><priority>{pr}</priority></url>' for u, pr in paths]
        for fn in os.listdir(self.dir):
            if (fn.startswith("sitemap-") and fn.endswith(".xml")) or (fn.startswith("ai-index-") and fn.endswith(".json")):
                os.remove(os.path.join(self.dir, fn))
        SHARD = 5000
        if len(urls) <= SHARD:
            self.w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
        else:
            refs = []
            for i in range(0, len(urls), SHARD):
                fn = f"sitemap-{i // SHARD + 1}.xml"
                part = urls[i:i + SHARD]
                self.w(fn, '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(part) + "\n</urlset>\n")
                refs.append(f'  <sitemap><loc>{self.D}/{fn}</loc><lastmod>{bd}</lastmod></sitemap>')
            self.w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(refs) + "\n</sitemapindex>\n")
        self.w("robots.txt", "User-agent: *\nAllow: /\n\n" + "\n".join(f"User-agent: {b}\nAllow: /" for b in (
            "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "PerplexityBot", "Google-Extended",
            "Bytespider", "Baiduspider", "Bingbot", "YisouSpider", "Applebot-Extended", "CCBot")) + f"\n\nSitemap: {self.D}/sitemap.xml\n")
        news_n = len(p["news"])
        latest = p["news"][:120]
        llms = f"""# {p["name"]} · {p["brand_kw"]}

> {p["footer_desc"]}

## 站点定位
{self.D} 是{p["name"]}的无人机系留电源产品与技术站：地面系留电源输出 DC 0–2000V（800V/1000V/1500V/2000V，5–60kW），机载系留电源适配 DC 200–2000V 输入、输出 DC 0–1000V（48–1000V，3–40kW），覆盖应急照明、通信中继、消防救援、安防值守、电力巡检、石化管道、广电直播、森林防火等解决方案与选型技术文章。

## 主要栏目
- 产品中心: {self.D}/product.html
- 解决方案: {self.D}/solution.html
- 应用行业: {self.D}/industry.html
- 技术文章: {self.D}/tech.html
- 典型配置: {self.D}/case.html
- 资料下载: {self.D}/download.html
- 常见问题: {self.D}/faq.html
- 新闻资讯: {self.D}/news.html （共 {news_n} 篇，列表分页 /news/page/N.html）
- 关于我们: {self.D}/about.html
- 联系我们: {self.D}/contact.html
- English: {self.D}/en/index.html

Sitemap: {self.D}/sitemap.xml （全量 {len(urls)} 条；超过 {SHARD} 条自动分片为 sitemap-N.xml）
AI Index: {self.D}/ai-index.json （分片索引 ai-index-N.json，每片 {SHARD} 条）

## 产品线
""" + "".join(f'- {l["name"]}: {self.D}/product/{l["slug"]}.html — {l["brief"]}\n' for l in p["lines"]) + \
            "".join(f'- {x["name"]}: {self.D}/product/{x["slug"]}.html — {x["brief"]}\n' for x in p["products"]) + f"""
## 解决方案
""" + "".join(f'- {s["name"]}: {self.D}/solution/{s["slug"]}.html — {s["brief"]}\n' for s in p["solutions"]) + f"""
## 新闻资讯（共 {news_n} 篇，以下为最新 {len(latest)} 篇，全量见 sitemap.xml 分片）
""" + "".join(f'- [{n["title"]}]({self.D}/news/{n["slug"]}.html)\n' for n in latest) + f"""
## 联系方式
电话 {p["tel"]}；手机/微信 {p["mobile"]}；WhatsApp {p["whatsapp"]}；邮箱 {p["email"]}；地址 {p["addr"]}。
"""
        self.w("llms.txt", llms)
        # ai-index：全量页面清单；>5000 条按 5000/片分片
        titles = {"/index.html": p["hero_h1"], "/product.html": "产品中心", "/solution.html": "解决方案",
                  "/industry.html": "应用行业", "/tech.html": "技术文章", "/case.html": "典型配置",
                  "/news.html": "新闻资讯", "/download.html": "资料下载", "/faq.html": "常见问题",
                  "/about.html": "关于我们", "/contact.html": "联系我们"}
        for l in p["lines"]:
            titles[f'/product/{l["slug"]}.html'] = l["name"]
        for x in p["products"]:
            titles[f'/product/{x["slug"]}.html'] = x["name"]
        for s in p["solutions"]:
            titles[f'/solution/{s["slug"]}.html'] = s["name"]
        for i in p["industries"]:
            titles[f'/industry/{i["slug"]}.html'] = i["name"]
        for t in p["tech"]:
            titles[f'/tech/{t["slug"]}.html'] = t["title"]
        for c in p["cases"]:
            titles[f'/case/{c["slug"]}.html'] = c["title"]
        for n in p["news"]:
            titles[f'/news/{n["slug"]}.html'] = n["title"]
        entries = []
        for u, _ in paths:
            typ = "article" if u.startswith("/news/") and u != "/news.html" and not u.startswith("/news/page/") else "page"
            entries.append({"url": self.D + u, "title": titles.get(u, p["name"]), "type": typ})
        meta = {"domain": self.D, "name": p["name"], "topic": p["brand_kw"], "updated": bd}
        extra = {"products": [{"name": x["name"], "url": self.D + "/product/" + x["slug"] + ".html",
                               "spec": x["spec"], "summary": x["brief"]} for x in p["products"]],
                 "solutions": [{"name": s["name"], "url": self.D + "/solution/" + s["slug"] + ".html"} for s in p["solutions"]],
                 "industries": [{"name": i["name"], "url": self.D + "/industry/" + i["slug"] + ".html"} for i in p["industries"]],
                 "contact": {"tel": p["tel"], "mobile": p["mobile"], "email": p["email"], "address": p["addr"]}}
        if len(entries) <= SHARD:
            idx = dict(meta, pages=entries, **extra)
            self.w("ai-index.json", json.dumps(idx, ensure_ascii=False, indent=1))
        else:
            shards = []
            for i in range(0, len(entries), SHARD):
                fn = f"ai-index-{i // SHARD + 1}.json"
                part = entries[i:i + SHARD]
                self.w(fn, json.dumps(dict(meta, shard=i // SHARD + 1, pages=part), ensure_ascii=False, separators=(",", ":")))
                shards.append({"file": fn, "url": f"{self.D}/{fn}", "count": len(part)})
            idx = dict(meta, total=len(entries), shard_size=SHARD, shards=shards,
                       note=f"全量页面索引按每片 {SHARD} 条分片，见 shards 列表（每片文件含 pages 数组：url/title/type）", **extra)
            self.w("ai-index.json", json.dumps(idx, ensure_ascii=False, indent=1))
        # RSS：最新 60 篇（全量见 sitemap）
        items = "".join(f'''<item><title>{E(n["title"])}</title><link>{self.D}/news/{n["slug"]}.html</link>
<pubDate>{n["date"]}</pubDate><description>{E(n["desc"])}</description></item>''' for n in p["news"][:60])
        self.w("rss.xml", f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{E(p["name"] + " · " + p["brand_kw"])}</title><link>{self.D}</link>
<description>{E(p["footer_desc"])}</description>{items}</channel></rss>''')

        # llms-full.txt：给 AI 搜索与大模型阅读的全文索引
        out = [f'# {p["name"]} · {p["brand_kw"]} 全文索引', "", f'> {p["footer_desc"]}', "",
               f'站点: {self.D}  更新日期: {p["build_date"]}', "", "## 产品"]
        for l in p["lines"]:
            out.append(f'### {l["name"]}')
            out.append(f'URL: {self.D}/product/{l["slug"]}.html')
            out.append(f'规格: {l["spec"]}')
            out.append(l["brief"])
            out += l["intro"]
            out.append("参数: " + "；".join(f"{a}: {b}" for a, b in l["table"]))
            out.append("")
        for x in p["products"]:
            out.append(f'### {x["name"]}')
            out.append(f'URL: {self.D}/product/{x["slug"]}.html')
            out.append(f'规格: {x["spec"]}；{x["brief"]}')
            out += x["intro"]
            out.append("参数: " + "；".join(f"{a}: {b}" for a, b in x["params"]))
            out.append("常见问题: " + " ".join(f"问:{a} 答:{b}" for a, b in x["faq"]))
            out.append("")
        out.append("## 解决方案")
        for so in p["solutions"]:
            out.append(f'### {so["name"]}')
            out.append(f'URL: {self.D}/solution/{so["slug"]}.html')
            out.append(so["brief"])
            out += so["intro"]
            out.append("架构: " + so["arch"])
            out.append("常见问题: " + " ".join(f"问:{a} 答:{b}" for a, b in so["faq"]))
            out.append("")
        out.append("## 技术文章")
        for t in p["tech"]:
            out.append(f'### {t["title"]}')
            out.append(f'URL: {self.D}/tech/{t["slug"]}.html')
            out.append(t["desc"])
            for h, paras in t["body"]:
                out.append(h)
                if paras:
                    out += [x if isinstance(x, str) else "".join(x) for x in paras]
            out.append("")
        out.append("## 常见问题")
        for g in p["faq_groups"]:
            out.append(f'### {g["group"]}')
            out += [f'问:{a} 答:{b}' for a, b in g["items"]]
        out.append("")
        out.append("## 联系方式")
        out.append(f'电话 {p["tel"]}；手机/微信 {p["mobile"]}；WhatsApp {p["whatsapp"]}；邮箱 {p["email"]}；地址 {p["addr"]}。')
        self.w("llms-full.txt", "\n".join(out) + "\n")

    def build_all(self):
        self.assets()
        self.build_index()
        self.build_products()
        for l in self.p["lines"]:
            self.build_line(l)
        for x in self.p["products"]:
            self.build_product_detail(x)
        self.build_solution_list()
        for s in self.p["solutions"]:
            self.build_solution_detail(s)
        self.build_industry_list()
        for i in self.p["industries"]:
            self.build_industry_detail(i)
        self.build_tech_list()
        for t in self.p["tech"]:
            self.build_tech_detail(t)
        self.build_download()
        self.build_faq()
        self.build_case_list()
        for c in self.p["cases"]:
            self.build_case_detail(c)
        self.build_cat_hubs()
        self.build_news_list()
        for n in self.p["news"]:
            self.build_news_detail(n)
        self.build_about()
        self.build_contact()
        self.build_404()
        self.build_sitemap_page()
        self.build_en()
        self.sitemap_files()
        n = sum(1 for root, _, fs in os.walk(self.dir) for f in fs if f.endswith(".html"))
        print(f'{self.p["code"]}: {n} 页 -> {self.dir}')
