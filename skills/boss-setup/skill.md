---
name: boss-setup
description: 配置BOSS直聘抓取环境。安装CloakBrowser反检测浏览器、Playwright和Python依赖，验证反检测生效。触发词：配置boss抓取、安装cloakbrowser、boss环境配置。
---

# BOSS直聘抓取环境配置

一键配置 CloakBrowser + Playwright 环境，用于后续抓取 BOSS直聘职位数据。

## 执行步骤

严格按以下顺序执行，每步完成后向用户报告状态。

### Step 1: 检查前置条件

运行以下命令检查 Python 和 Node.js 版本：

```bash
python3 --version && node --version
```

- Python 需要 >= 3.9
- Node.js 需要 >= 18
- 如果不满足，提示用户先安装，不要继续

### Step 2: 创建虚拟环境

在当前工作目录创建 `.venv`：

```bash
python3 -m venv .venv
```

### Step 3: 安装依赖

```bash
source .venv/bin/activate && pip install "cloakbrowser[geoip]"
```

安装完成后验证导入：

```bash
source .venv/bin/activate && python -c "from cloakbrowser import launch; print('CloakBrowser OK')"
```

### Step 4: 安装 Playwright 浏览器

```bash
source .venv/bin/activate && python -m playwright install chromium
```

### Step 5: 验证反检测

运行验证脚本，确认 `navigator.webdriver` 为 `False`：

```bash
source .venv/bin/activate && python -c "
from cloakbrowser import launch
browser = launch(headless=True)
page = browser.new_page()
wd = page.evaluate('navigator.webdriver')
ua = page.evaluate('navigator.userAgent')
print(f'webdriver: {wd}')
print(f'userAgent: {ua}')
browser.close()
print('验证通过!' if not wd else '验证失败: webdriver未被隐藏')
"
```

首次运行会自动下载约 200MB 的 CloakBrowser 定制 Chromium 二进制。

### Step 6: 部署脚本

将插件目录下的 `scripts/scraper.py` 和 `scripts/analyzer.py` 复制到当前工作目录：

```bash
PLUGIN_DIR="$(dirname "$(dirname "$(dirname "$0")")")"
cp "$PLUGIN_DIR/scripts/scraper.py" . 2>/dev/null
cp "$PLUGIN_DIR/scripts/analyzer.py" . 2>/dev/null
```

如果复制失败（路径问题），直接根据 `boss-scrape` 和 `boss-analyze` skill 中的脚本内容生成文件。

### 完成

向用户报告：
- Python 虚拟环境路径
- CloakBrowser 版本
- webdriver 检测结果
- 下一步提示：使用 `boss-scrape` skill 开始抓取
