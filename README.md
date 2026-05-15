# boss-zhipin

BOSS直聘职位抓取与分析 Claude Code 插件。

使用 [CloakBrowser](https://github.com/CloakHQ/CloakBrowser) 反检测浏览器绕过 BOSS直聘的反爬机制，采集真实职位数据（含薪资），并自动生成岗位需求分析报告。

## Skills

| Skill | 触发词 | 功能 |
|-------|--------|------|
| `boss-setup` | "配置boss抓取"、"安装cloakbrowser" | 一键配置 Python 环境 + CloakBrowser |
| `boss-scrape` | "抓取boss"、"抓取岗位"、"boss直聘" | 按关键词/城市抓取职位列表和详情 |
| `boss-analyze` | "分析岗位"、"岗位分析" | 分析薪资/技能/经验/学历分布，生成报告 |

## 典型用法

```
> 帮我抓取BOSS直聘上深圳、广州的AI Agent岗位
> 分析一下抓取到的岗位数据
```

## 前置要求

- Python >= 3.9
- Node.js >= 18（Playwright 依赖）
- macOS / Linux / Windows

## 工作原理

1. CloakBrowser 从 C++ 源码层面修改 Chromium，消除自动化痕迹（`navigator.webdriver=false`、Canvas/WebGL指纹伪装等）
2. 通过 Playwright API 控制浏览器，模拟人类行为访问 BOSS直聘
3. 需要用户手动登录（薪资数据需登录可见），脚本自动检测登录状态
4. 逐页采集职位列表，逐个点击详情页提取薪资、公司信息、职位描述
5. 数据保存为 CSV（Excel 可打开）和 JSON 格式

## 注意事项

- BOSS直聘薪资以 SVG 图形渲染防爬，需通过详情页文本提取真实薪资
- 大量连续请求会触发限流（`ERR_INTERNET_DISCONNECTED`），脚本内置随机延迟和限流恢复机制
- 仅供个人求职研究使用，请遵守相关法律法规和平台服务条款

## License

MIT
