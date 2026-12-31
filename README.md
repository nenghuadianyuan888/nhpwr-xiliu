# 无人机地面系留电源官网（xiliu.nhpwr.com）

济南能华机电设备有限公司 —— 无人机地面系留电源官网（中英双语静态站）。

- 站点定位：地面系留电源 DC 0–2000V（800V/1000V/1500V/2000V 四档，5–60kW）、机载系留电源适配 DC 200–2000V 输入、输出 DC 0–1000V（48V–1000V 八档，3–40kW）；应急照明、通信中继、消防救援、安防值守、电力巡检、石化管道、广电直播、森林防火等解决方案。
- 静态站生成器：`gen.py`（`build.py` 调 `content.py`，输出到 `docs/`，GitHub Pages 发布目录）
- 内容包：`content.py`（6 条产品线、20 款型号、8 个解决方案、6 个行业、6 个典型配置、8 篇技术文章、12 篇初始新闻、FAQ、英文站）
- 配图：`src_img/products/p2..p26.png`（透明底产品图，机柜已带「济南能华机电」丝印）、`qr-wechat.jpg`、`logo.svg`、`favicon.svg`、`og.jpg`
- 每日自动发文：`tools/daily_publish.py`（GitHub Actions 每天 00:20 生成 10 篇并重建、提交、IndexNow 推送；题库按产品×场景×角度自动扩展）
- 每日自动外链：`tools/daily_backlink.py`（每天 09:50 向免登录目录站提交，带冷却期与 IndexNow 每日推送）
- SEO/GEO/AI 自检：`tools/seo_audit.py`（`.github/workflows/seo-audit.yml`，push 与每周一自动运行）
- HTTPS 巡检：`.github/workflows/https-check.yml`（每周校验证书剩余有效期与站点 200；证书由 GitHub Pages 自动签发续期）
- 部署：GitHub Pages（main 分支 `/docs` 目录），`docs/CNAME` = xiliu.nhpwr.com
- 索引文件：`sitemap.xml` / `robots.txt` / `llms.txt` / `llms-full.txt` / `ai-index.json` / `rss.xml`
- 询盘：`contact.html` 表单经 Web3Forms 发送至 18766446695@163.com（access_key 在 `gen.py` 的 `build_contact` 中）
- 域名：西部数码 DNS 添加 `xiliu` CNAME → `nenghuadianyuan888.github.io`
- 本地构建：`python3 build.py`（输出 `docs/`）；`python3 tools/seo_audit.py` 自检
