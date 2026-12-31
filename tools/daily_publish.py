# -*- coding: utf-8 -*-
"""每日自动发文（GitHub Actions 调用）
用法: python3 tools/daily_publish.py [--count 10] [--date 2026-12-31] [--dry-run]
流程: 取题(队列优先，不足时按产品线×角度合成) → 写入 tools/extra_news.json → 全站重建(build.py)
      → 提交并推送 → IndexNow/Bing 推送新 URL
"""
import os, sys, json, hashlib, datetime, urllib.request, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
DOMAIN = "https://xiliu.nhpwr.com"

def load(name, default=None):
    p = os.path.join(TOOLS, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

def save(name, obj):
    json.dump(obj, open(os.path.join(TOOLS, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

IMGS = ["p19.webp", "p2.webp", "p3.webp", "p4.webp", "p7.webp", "p8.webp", "p13.webp", "p14.webp", "p17.webp", "p18.webp",
        "p10.webp", "p22.webp", "p23.webp", "p24.webp", "p25.webp", "p26.webp", "p5.webp", "p6.webp", "p20.webp", "p12.webp"]

SUBJECTS = [
    ("系留无人机电源", "地面 DC 0–2000V / 机载 DC 0–1000V", "地面+机载成套配置", "3–60kW"),
    ("地面系留电源", "DC 0–2000V 连续可调", "5–60kW 地面电源", "≥96%~97%"),
    ("800V系留电源", "DC 0–800V 可调", "NH-TG800-5K/10K/15K", "≥96%"),
    ("1000V系留电源", "DC 0–1000V 可调", "NH-TG1000-10K/20K/30K", "≥96%"),
    ("1500V系留电源", "DC 0–1500V 可调", "NH-TG1500-20K/30K/40K", "≥96.5%"),
    ("2000V系留电源", "DC 0–2000V 可调", "NH-TG2000-30K/40K/60K", "≥97%"),
    ("机载系留电源", "输入 DC 200–2000V / 输出 DC 0–1000V", "3–40kW 机载电源", "≥95%~97%"),
    ("机载低压系留电源", "输出 48V/60V/72V/96V", "NH-TA48-3K/TA60-10K/TA72-15K/TA96-20K", "≥95%~96%"),
    ("机载中高压系留电源", "输出 300V/400V/800V/1000V", "NH-TA300-20K/TA400-30K/TA800-30K/TA1000-40K", "≥97%"),
    ("系留无人机供电系统", "地面电源 + 系留线缆 + 机载电源", "成对配套", "系统效率约 90%~93%"),
    ("系留线缆压降", "DC 800–2000V 高压直流", "55–300m 系留线缆", "压降 ≤3%"),
    ("系留电源并机冗余", "2×30kW 并机 / 双机热备", "NH-TG2000-60K 并机柜", "≥97%"),
    ("系留电源保护与安全", "过压/过流/短路/防反灌/断缆保护", "地面电源 + 机载电源保护", "急停 + 绝缘监测"),
]

# 用 content.py 里的产品自动扩充题库（新产品上线后题库随站点扩大）
try:
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import content as _content
    _P = _content.pack()
    for _x in _P["products"]:
        _nm = _x["name"]
        if _nm not in [s[0] for s in SUBJECTS]:
            SUBJECTS.append((_nm, _x["spec"].replace("｜", " / "),
                             (_x.get("topo", "") or "按型号") + "·" + _x.get("line_name", ""), "按型号"))
except Exception as _e:
    print("content subjects skipped:", _e)

ANGLES = [
    ("选型指南", "怎么选型：按起飞重量、线缆长度与电池串数三步确定",
     ["第一步算功率：起飞重量乘以单位悬停功率，加上任务载荷功率，再留 20% 余量，常见多旋翼悬停功率约 0.8–1.2kW/kg。",
      "第二步定电压：线缆 100m 以内选 800V 或 1000V，100–200m 选 1000V 或 1500V，200m 以上选 1500V 或 2000V。",
      "第三步配机载：按电池串数选 48V/60V/72V/96V，平台母线为 300V/400V/800V/1000V 时选中高压机载电源，输入范围必须覆盖地面输出电压。"]),
    ("安装调试", "安装与调试要点：从开箱到带载的检查清单",
     ["到货后核对型号、额定功率、输入制式与随机资料，检查机柜外观、接线端子与散热风道。",
      "接线前确认交流进线相序与直流输出极性，机载电源先确认输入范围再与地面电源连接。",
      "空载上电核对输出电压设定，再按 25%、50%、75%、100% 分级带载并记录压降、温升与保护动作。"]),
    ("运维巡检", "日常运维与巡检：每次巡检该看的 6 项数据",
     ["地面电源运行状态、进出风口温度与风扇转速，必要时清理滤网。",
      "输出电压、电流与限流设定值，核对与机载电源输入范围是否匹配。",
      "系留线缆外观、收放线与连接器有无磨损或松动；机载电源温度与告警记录。"]),
    ("故障处理", "常见故障与排查思路：从告警到定位",
     ["输出电压跌落或欠压：先查线缆长度与线径是否超过该电压档的压降范围，再查输入是否缺相。",
      "机载电源不启动：确认输入电压在输入范围内，检查输入欠压保护是否锁存，排除后手动复位。",
      "过温降额或过流保护：检查风道与进风口温度，核对负载是否超过额定功率或峰值持续超时。"]),
    ("对比分析", "与电池供电及不同电压档对比：效率、线缆与续航差异",
     ["与电池供电相比：电池方案一般 20–40 分钟，系留供电由地面持续供电，可 24 小时连续悬停。",
      "800V 与 1000V 相比：20kW 时电流从 25A 降到 20A，线缆与损耗下降约 20%。",
      "1500V 与 2000V 相比：20kW 时电流约 13.3A 与 10A，线缆更轻，但绝缘与连接器要求更高。"]),
    ("节能测算", "效率与线损测算：一年能省多少、损耗在哪里",
     ["测算方法：线损 P_loss = I²×R，R = ρ×L/S，铜的 ρ≈0.0175Ω·mm²/m。",
      "以 20kW、1000V、150m、6mm² 铜缆为例：电流 20A，电阻约 0.44Ω，线损约 176W，占比不到 1%。",
      "系统总效率 = 地面电源效率 × 线缆效率 × 机载电源效率，一般 90%–93%，提高电压档位是降低线损最直接的手段。"]),
    ("改造升级", "从电池供电升级到系留供电：需要改什么",
     ["先核算：确认平台起飞重量、悬停功率与载荷功率，判断地面电源功率是否够用。",
      "再加装：地面电源接市电或发电机，系留线缆配自动收放线装置，机载电源并接到电池总线并确认 BMS 允许恒压并网。",
      "后联调：地面电源与机载电源配对测试，验证断电时电池接续与保护动作。"]),
    ("标准与验收", "验收与安全规范：采购时要核对什么",
     ["核对铭牌参数、出厂检验报告与随机资料，确认效率、保护与通信接口与合同一致。",
      "核对线缆绝缘耐压是否不低于 3000VDC、连接器额定电压是否高于最高输出电压。",
      "现场核对输入制式、接地、急停与绝缘监测，确认作业区域高压警示齐全。"]),
    ("成本预算", "价格构成与预算编制：钱花在哪",
     ["电源成本主要由功率器件、磁性元件、结构件与控制板构成，功率越大、电压越高，单位成本越高。",
      "预算除地面电源与机载电源外，还要计入系留线缆、收放线装置、发电机与安装调试。",
      "说明：价格随配置差异较大，需提供起飞重量、作业高度与载荷功率后由工程师给出配置与报价。"]),
    ("验收测试", "出厂与到货验收：测试项目清单",
     ["出厂验收：核对型号、参数设定、保护动作、绝缘耐压与老化记录。",
      "到货验收：检查外观、铭牌、随机资料与附件，核对机载电源输入范围与地面电源输出范围。",
      "现场验收：空载、带载、压降、温升与断电电池接续逐项测试并留存记录。"]),
    ("维护保养", "维护保养周期与备件清单",
     ["每周巡检运行状态与告警；每季度清理地面电源滤网与风扇积灰。",
      "每半年检查线缆绝缘与连接器、核对输出电压与限流设定。",
      "常备备件：风扇、控制板、保险丝与连接器；关键任务建议备一台机载电源。"]),
    ("应用场景", "典型应用与配置思路",
     ["应急照明与通信中继：100–150m 线缆，20–30kW 地面电源，60V/72V/96V 机载电源。",
      "消防救援与森林防火：40–60kW 地面电源，400V 机载电源，200–300m 线缆。",
      "安防值守与广电直播：15–30kW 地面电源，连续悬停数小时以上。"]),
    ("采购避坑", "常见误区与核验方法",
     ["只看地面电源功率不看机载电源输入范围：两者必须成对匹配。",
      "忽略机载电源重量：重量计入起飞重量后，悬停功率需重新核算。",
      "要求厂家提供参数表、出厂检验报告与配对建议清单，并先打样验证。"]),
    ("技术原理", "工作原理与关键器件",
     ["主回路：市电/发电机 AC 输入 → 整流升压 → 隔离输出 DC 0–2000V → 系留线缆 → 机载 DC-DC 降压 → 电池总线或平台母线。",
      "关键器件：功率器件、高频变压器、输出整流滤波与数字控制。",
      "高压机型输出浮地并配绝缘监测，机载电源宽压输入，断电时电池接续供电。"]),
]

# 场景池：按产品类别匹配场景，避免选题与场景错配
SC_LIGHT = [
    ("应急照明现场", "夜间救援与突发事件现场常无市电，地面电源接发电机即可整夜连续照明。"),
    ("通信中继保障", "山区与汛期道路中断，中继设备挂在高空持续供电，可连续值守 24 小时以上。"),
    ("安防值守点位", "大型活动安保与卡口监控不允许断电，系留供电可实现 7×24 连续监控。"),
    ("电力巡检夜巡", "输电线路夜巡需要长时间悬停与照明，宽温工作与线缆绝缘是关键。"),
    ("广电直播现场", "直播要求画面连续，系留供电不受电池限制，可连续悬停数小时。"),
    ("应急演练保障", "演练与处置现场快速展开，整套设备 5–10 分钟完成部署。"),
]
SC_HEAVY = [
    ("高层消防现场", "大载重平台悬停功率高，需要 1500V/2000V 地面电源与 400V 机载电源。"),
    ("森林草原防火", "林区无市电、低温高海拔，地面电源接发电机并配合储能切换。"),
    ("石油化工管道", "管线长、站点分散，200–300m 线缆需要高压档降低电流与压降。"),
    ("大载重物流试点", "40kg 级以上平台需要 40–60kW 地面电源与液冷机载电源。"),
    ("高压电推进测试", "平台母线为 800V/1000V，需要 2000V 档地面电源与高压机载电源配对。"),
    ("边海防长时值守", "无人区长期值守依靠发电机供电，地面电源连续运行能力是关键。"),
]
SC_SMALL = [
    ("单兵照明机动", "3–6kg 级小型平台，地面电源 5–10kW 即可满足，展开快。"),
    ("便携安防监控", "小型系留机挂载监控载荷，1–2 人即可完成布设。"),
    ("小型航拍机位", "低空长时悬停机位，1000V 档 10kW 地面电源配 60V 机载电源。"),
    ("园区巡逻试点", "园区与港口巡逻需要长时间悬停，系留供电让单次任务覆盖整班。"),
    ("户外应急通信", "小型中继设备上塔或升空，地面电源接发电机即可保障数小时。"),
    ("院校与科研测试", "教学与测试平台功率小，可选用 800V/1000V 档 5–15kW 电源。"),
]

def scenes_for(name):
    if any(k in name for k in ("800V", "机载低压", "TA48", "TA60", "TA72", "TG800")):
        return SC_SMALL
    if any(k in name for k in ("1500V", "2000V", "中高压", "并机", "TA300", "TA400", "TA800", "TA1000", "TG1500", "TG2000")):
        return SC_HEAVY
    return SC_LIGHT

def synth(used):
    out = []
    for s_name, s_bus, s_mod, s_eff in SUBJECTS:
        for sc_name, sc_txt in scenes_for(s_name):
            for a_name, a_topic, a_paras in ANGLES:
                key = f"{s_name}|{sc_name}|{a_name}"
                slug = "auto-" + hashlib.md5(key.encode()).hexdigest()[:10]
                if slug in used:
                    continue
                h = int(hashlib.md5(slug.encode()).hexdigest(), 16) % 900 + 100
                _short_topic = a_topic.split("：")[-1]
                title = f"{sc_name}｜{s_name}{a_name}：{_short_topic}"
                desc = (f"结合{sc_name}场景，围绕{s_name}（{s_bus}）说明{a_topic}，"
                        f"给出{s_mod}的典型配置与可执行建议，供{sc_name}项目选型参考。")
                body = [["场景说明", f"{sc_txt}本文围绕{s_name}在{sc_name}中的应用展开。"]]
                for i, p in enumerate(a_paras):
                    body.append([f"{a_name}要点{i+1}", p])
                body.append(["配置参考", f"{s_name}常用配置：{s_mod}；关键指标参考 {s_eff}。"
                                         f"具体项目的容量、电压等级与接口要求，请以技术协议与现场实测为准（示例配置号 NH-{h}）。"])
                out.append({"slug": slug, "title": title, "desc": desc, "cat": "技术文章",
                            "img": IMGS[int(hashlib.md5(slug.encode()).hexdigest()[:4], 16) % len(IMGS)],
                            "body": body})
    return out

def main():
    args = sys.argv[1:]
    count = 10
    date = datetime.date.today().strftime("%Y-%m-%d")
    dry = "--dry-run" in args
    for i, a in enumerate(args):
        if a == "--count": count = int(args[i + 1])
        if a == "--date": date = args[i + 1]
    state = load("state.json", {"published": [], "dates": []})
    used = set(state.get("published", []))
    extra = load("extra_news.json", [])
    used |= {e["slug"] for e in extra}
    queue = load("topics.json", [])
    picked = []
    for q in queue:
        if len(picked) >= count: break
        if q["slug"] in used: continue
        picked.append(q)
    if len(picked) < count:
        for s in synth(used | {p["slug"] for p in picked}):
            picked.append(s)
            if len(picked) >= count: break
    if not picked:
        print("no topics"); return
    new_items = []
    for i, q in enumerate(picked):
        item = dict(q)
        item.setdefault("date", date)
        item.setdefault("cat", "技术文章")
        item.setdefault("img", IMGS[i % len(IMGS)])
        new_items.append(item)
    if dry:
        for it in new_items: print(it["date"], it["slug"], it["title"])
        return
    extra.extend(new_items)
    save("extra_news.json", extra)
    state["published"] = sorted(used | {x["slug"] for x in new_items})
    state["dates"] = (state.get("dates", []) + [{"date": date, "count": len(new_items)}])[-120:]
    save("state.json", state)
    subprocess.check_call([sys.executable, os.path.join(ROOT, "build.py")], cwd=ROOT)
    urls = [f"{DOMAIN}/news/{x['slug']}.html" for x in new_items]
    print("published", len(new_items), "news")
    # IndexNow 推送（需要 tools/indexnow.json 且站点根有 key 文件）
    cfg = load("indexnow.json", {})
    key = os.environ.get("INDEXNOW_KEY") or cfg.get("key", "")
    if key:
        try:
            data = json.dumps({"host": "xiliu.nhpwr.com", "key": key, "keyLocation": f"{DOMAIN}/{key}.txt", "urlList": urls + [DOMAIN + "/news.html", DOMAIN + "/sitemap.xml"]}).encode()
            req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data, headers={"Content-Type": "application/json; charset=utf-8"})
            print("indexnow:", urllib.request.urlopen(req, timeout=20).status)
        except Exception as e:
            print("indexnow fail:", e)
    open(os.path.join(TOOLS, "new_urls.txt"), "w").write("\n".join(urls))
    # git 提交并推送
    if os.path.isdir(os.path.join(ROOT, ".git")):
        env = dict(os.environ)
        subprocess.call(["git", "add", "-A"], cwd=ROOT)
        subprocess.call(["git", "-c", "user.name=nh-bot", "-c", "user.email=bot@nhpwr.com", "commit", "-m", f"daily news {date} x{len(new_items)}"], cwd=ROOT)
        subprocess.call(["git", "push"], cwd=ROOT)

if __name__ == "__main__":
    main()
