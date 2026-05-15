# boss-zhipin

BOSS直聘职位抓取与分析 Claude Code 插件。

使用 [CloakBrowser](https://github.com/CloakHQ/CloakBrowser) 反检测浏览器绕过 BOSS直聘的反爬机制，采集真实职位数据（含薪资），并生成带可视化图表的 HTML 分析报告。

## 功能概览

| Skill | 触发词 | 做什么 |
|-------|--------|--------|
| **boss-setup** | 配置boss抓取、安装cloakbrowser | 创建虚拟环境，安装 CloakBrowser + Playwright，验证反检测 |
| **boss-scrape** | 抓取boss、抓取岗位、boss直聘 | 按关键词/城市抓取职位列表 + 逐个详情页获取薪资和描述 |
| **boss-analyze** | 分析岗位、岗位分析 | 多维度分析数据，输出 HTML 可视化报告 |

## 前置要求

- [Claude Code](https://claude.ai/claude-code) CLI 已安装
- Python >= 3.9
- Node.js >= 18
- macOS / Linux / Windows（需有图形界面，抓取时会弹出浏览器窗口）

## 安装

### 方式一：从 GitHub 安装（推荐）

```bash
# 添加 marketplace
claude plugin marketplace add https://github.com/<your-username>/boss-zhipin

# 安装插件
claude plugin install boss-zhipin
```

### 方式二：本地目录安装

```bash
git clone https://github.com/<your-username>/boss-zhipin.git
claude --plugin-dir ./boss-zhipin
```

### 方式三：单次会话加载

```bash
# 从本地目录
claude --plugin-dir /path/to/boss-zhipin

# 从 URL
claude --plugin-url https://github.com/<your-username>/boss-zhipin/archive/refs/heads/main.zip
```

安装后可验证：

```bash
claude plugin list
# 应看到 boss-zhipin
```

## 使用指南

整个流程分三步：**配置 → 抓取 → 分析**。首次使用需要三步都走，后续只需重复抓取和分析。

### 第一步：配置环境（仅首次）

在 Claude Code 对话中输入：

```
配置boss抓取
```

Claude 会自动执行：
1. 在当前目录创建 `.venv` Python 虚拟环境
2. 安装 `cloakbrowser` 和 `playwright`
3. 下载定制 Chromium 浏览器（约 200MB，仅首次）
4. 验证 `navigator.webdriver = false`（反检测生效）

完成后会看到类似输出：

```
webdriver: False
userAgent: Mozilla/5.0 ... Chrome/145.0.0.0 Safari/537.36
验证通过!
```

### 第二步：抓取职位

告诉 Claude 你要搜什么：

```
帮我抓取BOSS直聘上深圳、广州的AI Agent岗位
```

**流程：**

1. Claude 生成抓取脚本并运行
2. **浏览器弹出 BOSS直聘登录页** → 你需要手动扫码或手机号登录
3. 脚本自动检测登录（每 5 秒检查一次，最多等 3 分钟）
4. 登录后自动开始抓取：列表页（每城市最多 3 页）→ 逐个详情页
5. 数据保存到 `output/` 目录

**输出文件：**

```
output/
├── ai_agent_jobs.json    # 完整 JSON 数据
└── ai_agent_jobs.csv     # CSV 格式（Excel 可直接打开）
```

**参数说明：**

- 关键词可以是任意搜索词：`AI Agent`、`Java开发`、`前端工程师`、`产品经理` 等
- 支持多个关键词同时抓取
- 支持城市：北京、上海、广州、深圳、东莞、杭州、成都、南京、武汉 等 20 个城市

**耗时参考：**

| 规模 | 预计时间 | 说明 |
|------|---------|------|
| 1 关键词 × 1 城市 | 5-8 分钟 | 列表 + 详情页 |
| 1 关键词 × 3 城市 | 15-25 分钟 | 含页间随机延迟 |
| 2 关键词 × 3 城市 | 30-45 分钟 | 建议分批跑 |

### 第三步：分析数据

抓取完成后：

```
分析一下抓取到的岗位数据
```

Claude 会生成分析脚本并输出 HTML 报告，包含：

- 薪资分布柱状图 + 各城市薪资对比表
- 城市分布环形图
- 经验 / 学历要求分布
- 技能需求 TOP 横向柱状图（从职位描述中提取 30+ 关键词）
- 高薪（30K+）vs 入门（<15K）技能差异对比
- 招聘企业排名
- 岗位明细表（按薪资排序）

报告自动在浏览器中打开，同时保存为 HTML 文件。

## 使用示例

```
# 场景一：求职者调研目标城市的岗位市场
> 抓取深圳、广州、东莞的AI Agent岗位，然后分析一下

# 场景二：对比不同方向的市场行情
> 帮我分别抓取深圳的 "AI Agent" 和 "Java开发" 岗位
> 对比分析这两类岗位的薪资和技能要求差异

# 场景三：只分析已有数据（不重新抓取）
> 分析 output/ai_agent_jobs.json 这份数据

# 场景四：针对特定城市
> 只抓取杭州的大模型相关岗位
```

## 工作原理

```
┌─────────────────────────────────────────────────────────┐
│  CloakBrowser（C++ 源码级修改的 Chromium）               │
│  ├── navigator.webdriver = false                        │
│  ├── Canvas / WebGL / Audio 指纹伪装                     │
│  ├── CDP 痕迹清除                                       │
│  └── 人类行为模拟（贝塞尔曲线鼠标轨迹、打字延迟）          │
├─────────────────────────────────────────────────────────┤
│  Playwright API 控制层                                   │
│  ├── 页面导航 + 元素等待                                  │
│  ├── 列表页 JS 执行提取（li.job-card-box）                │
│  └── 详情页薪资提取（绕过 SVG 加密）                       │
├─────────────────────────────────────────────────────────┤
│  数据层                                                  │
│  ├── JSON / CSV 持久化                                   │
│  └── Python 分析 + Chart.js HTML 报告                    │
└─────────────────────────────────────────────────────────┘
```

**关于薪资 SVG 加密**：BOSS直聘在列表页将薪资数字渲染为 SVG 图形（而非文本），阻止直接提取。本工具通过逐个访问职位详情页，从详情页的文本渲染中获取真实薪资数据。

## 常见问题

### 环境配置

**Q：安装 CloakBrowser 时报错 `--break-system-packages`**

使用虚拟环境安装，不要直接 `pip install`：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install "cloakbrowser[geoip]"
```

**Q：首次运行很慢**

首次运行会下载约 200MB 的定制 Chromium 二进制，缓存在 `~/.cloakbrowser/`，后续不会重复下载。

**Q：macOS 上提示"无法验证开发者"**

CloakBrowser 会自动处理 macOS 隔离属性，如果仍然报错：

```bash
xattr -cr ~/.cloakbrowser/
```

### 抓取过程

**Q：浏览器弹出后页面空白**

BOSS直聘是 SPA 应用，页面需要 10-15 秒才能完全渲染。脚本内置了等待逻辑，如果超过 25 秒仍无内容，会自动跳过并截图保存到 `output/`。

**Q：抓取到一半报 `ERR_INTERNET_DISCONNECTED`**

这是 BOSS直聘的限流机制。脚本会自动等待 60 秒后恢复。如果频繁触发：
- 增大请求间隔（修改脚本中的 `delay()` 参数）
- 分批抓取（一次不超过 3 个搜索组合）
- 换个时间段再跑（避开工作日高峰期）

**Q：薪资列显示为空或 `-K`**

这是因为该职位的详情页未能成功获取（可能被限流）。可以稍后再单独跑一次详情采集来补全。

**Q：需要登录吗？**

是的。BOSS直聘对未登录用户隐藏薪资（显示为 `**`）。脚本启动后会打开登录页，你手动扫码或手机号登录后脚本自动继续。登录态在同一次运行中保持有效。

### 分析报告

**Q：报告打开是乱码**

确保使用现代浏览器（Chrome / Safari / Firefox）打开 HTML 文件。文件编码为 UTF-8。

**Q：图表不显示**

报告使用 CDN 加载的 Chart.js，需要网络连接。离线环境下图表会不显示，但表格数据仍可正常查看。

**Q：想自定义分析维度**

直接告诉 Claude，例如：
```
只分析深圳的岗位，重点看薪资和技能要求
```

## 项目结构

```
boss-zhipin/
├── .claude-plugin/
│   └── plugin.json          # 插件清单
├── skills/
│   ├── boss-setup/
│   │   └── skill.md         # 环境配置 skill
│   ├── boss-scrape/
│   │   └── skill.md         # 职位抓取 skill
│   └── boss-analyze/
│       └── skill.md         # 数据分析 skill
├── scripts/
│   └── scraper.py           # 参考脚本模板
└── README.md                # 本文档
```

## 注意事项

- 本工具仅供个人求职研究使用，请遵守 BOSS直聘服务条款和相关法律法规
- CloakBrowser 的 Chromium 二进制为闭源分发，包装层代码 MIT 开源
- 大规模抓取可能导致账号被限制，建议控制频率和数量
- macOS 平台的反检测补丁（26个）少于 Linux/Windows（57个），效果可能略有差异

## License

MIT
