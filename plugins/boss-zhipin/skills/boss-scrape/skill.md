---
name: boss-scrape
description: 使用CloakBrowser抓取BOSS直聘职位数据。支持自定义关键词和城市，自动处理登录、翻页、详情页采集、限流恢复。触发词：抓取boss、抓取岗位、boss直聘抓取、爬取boss。
---

# BOSS直聘职位抓取

使用 CloakBrowser 反检测浏览器抓取 BOSS直聘的职位数据，包括薪资、经验要求、学历、公司信息和职位描述。

## 前置条件检测（每次必先执行）

在做任何事之前，运行以下命令检查环境：

```bash
source .venv/bin/activate 2>/dev/null && python -c "from cloakbrowser import launch; print('ENV:OK')" 2>&1
```

- 输出包含 `ENV:OK` → 环境就绪，继续后续步骤
- 任何报错 → 告诉用户：「抓取环境未配置，请先说"配置boss抓取"来初始化环境。」**不要继续执行**

## 参数获取

从用户消息中提取以下参数，缺失的参数要主动询问：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| **关键词** | 搜索关键词，如 "AI Agent"、"Java开发"、"前端" | 必填，无默认值 |
| **城市** | 目标城市列表 | 必填，无默认值 |

### 城市编码映射

```python
CITY_CODES = {
    "北京": 101010100, "上海": 101020100, "广州": 101280100,
    "深圳": 101280600, "东莞": 101281600, "杭州": 101210100,
    "成都": 101270100, "南京": 101190100, "武汉": 101200100,
    "西安": 101110100, "苏州": 101190400, "长沙": 101250100,
    "重庆": 101040100, "佛山": 101280800, "珠海": 101280700,
    "厦门": 101230200, "天津": 101030100, "郑州": 101180100,
    "合肥": 101220100, "青岛": 101120200,
}
```

用户说的城市不在列表中时，提示支持的城市或让用户提供城市编码。

## 执行流程

### Step 1: 生成抓取脚本

根据用户的关键词和城市参数，生成 `scraper.py` 脚本。脚本模板如下：

```python
"""BOSS直聘职位抓取 (CloakBrowser)"""

import json, csv, time, random, re
from pathlib import Path
from cloakbrowser import launch

# ===== 用户参数 =====
KEYWORDS = {{KEYWORDS_LIST}}  # 如 ["AI Agent"]
CITIES = {{CITIES_DICT}}      # 如 {"深圳": 101280600, "广州": 101280100}
PAGES_PER_SEARCH = 3          # 每个搜索组合抓取页数
# ====================

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

JS_LIST = """
() => {
    const cards = document.querySelectorAll('li.job-card-box');
    return Array.from(cards).map(card => {
        const name = card.querySelector('.job-name');
        const tags = card.querySelectorAll('.tag-list li');
        const company = card.querySelector('.boss-name');
        const location = card.querySelector('.company-location');
        const tagTexts = Array.from(tags).map(t => t.textContent.trim());
        let experience = '', education = '';
        for (const t of tagTexts) {
            if (t.includes('年') || t === '应届生' || t === '在校生' || t.includes('经验'))
                experience = t;
            else if (['本科','硕士','博士','大专','学历不限','中专/中技','高中'].some(k => t.includes(k)))
                education = t;
        }
        return {
            name: name ? name.textContent.trim() : '',
            link: name ? name.getAttribute('href') : '',
            experience, education,
            company: company ? company.textContent.trim() : '',
            location: location ? location.textContent.trim() : '',
        };
    }).filter(j => j.name);
}
"""

JS_DETAIL = """
() => {
    const r = {};
    const sal = document.querySelector('.salary, .info-primary .salary');
    r.salary = sal ? sal.textContent.trim() : '';
    const desc = document.querySelector('.job-sec-text, .job-detail-section .text, .text.fold-text');
    r.description = desc ? desc.textContent.trim() : '';
    const ct = Array.from(document.querySelectorAll('.sider-company-info li, .company-info li'))
        .map(t => t.textContent.trim()).filter(Boolean);
    r.industry = ''; r.scale = ''; r.financing = '';
    for (const t of ct) {
        if (t.match(/\\d+.*人/) || t.includes('以上') || t.includes('少于')) r.scale = t;
        else if (t.includes('融资') || t.includes('上市') || t.includes('不需要融资')) r.financing = t;
        else if (t.length > 1 && t.length < 20) r.industry = r.industry || t;
    }
    return r;
}
"""

def delay(a=3, b=7):
    time.sleep(random.uniform(a, b))

def wait_jobs(page, sec=25):
    for _ in range(sec):
        time.sleep(1)
        try:
            if page.evaluate("document.querySelectorAll('li.job-card-box').length") > 0:
                return True
        except: pass
    return False

def login_wait(page):
    page.goto("https://www.zhipin.com/web/user/?ka=header-login",
              wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)
    print("[等待登录] 请在浏览器中登录BOSS直聘...")
    for i in range(36):
        time.sleep(5)
        try:
            cookies = page.context.cookies()
            has_token = any(c["name"] in ("token","wt2","bst") for c in cookies)
            url = page.url
            if has_token or ("user" not in url and "login" not in url):
                print(f"[登录成功]")
                return True
            print(f"  [{i+1}/36] 等待中...", end="\r")
        except: pass
    print("[超时] 未检测到登录")
    return False

def collect_list(page, keyword, city_name, city_code):
    jobs = []
    for pg in range(1, PAGES_PER_SEARCH + 1):
        url = f"https://www.zhipin.com/web/geek/job?query={keyword}&city={city_code}&page={pg}"
        print(f"  [第{pg}页] 加载中...")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  [导航错误] {e}")
            break
        if not wait_jobs(page):
            print(f"  [无结果]")
            break
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)
        batch = page.evaluate(JS_LIST)
        existing = {j["link"] for j in jobs}
        new = [j for j in batch if j["link"] not in existing]
        for j in new:
            j["keyword"] = keyword
            j["city"] = city_name
        jobs.extend(new)
        print(f"  [第{pg}页] +{len(new)} 条 (累计 {len(jobs)})")
        delay(6, 12)
    return jobs

def collect_details(page, jobs):
    total = len(jobs)
    for i, job in enumerate(jobs, 1):
        link = job.get("link", "")
        if not link: continue
        print(f"  [{i}/{total}] {job['name'][:25]}...", end=" ", flush=True)
        url = f"https://www.zhipin.com{link}" if link.startswith("/") else link
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            time.sleep(random.uniform(3, 6))
            d = page.evaluate(JS_DETAIL)
            job["salary"] = d.get("salary", "")
            job["description"] = d.get("description", "")[:500]
            job["industry"] = d.get("industry", "")
            job["scale"] = d.get("scale", "")
            job["financing"] = d.get("financing", "")
            print(f"{job['salary']}")
        except Exception as e:
            err = str(e)[:60]
            print(f"错误: {err}")
            if "DISCONNECTED" in err.upper():
                print("  [限流] 等待60秒...")
                time.sleep(60)
                try:
                    page.goto("https://www.zhipin.com/", wait_until="domcontentloaded", timeout=20000)
                    time.sleep(5)
                except: pass
        delay(3, 6)

def save(jobs, prefix):
    with open(OUTPUT_DIR / f"{prefix}_jobs.json", "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)
    fields = ["keyword","city","name","salary","experience","education",
              "company","location","industry","scale","financing","description","link"]
    with open(OUTPUT_DIR / f"{prefix}_jobs.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(jobs)

def main():
    print("=" * 50)
    print("  BOSS直聘职位抓取")
    print(f"  关键词: {KEYWORDS}")
    print(f"  城市: {list(CITIES.keys())}")
    print("=" * 50)
    browser = launch(headless=False, humanize=True)
    page = browser.new_page()
    login_wait(page)
    page.goto("https://www.zhipin.com/", wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)
    all_jobs = []
    for kw in KEYWORDS:
        for city, code in CITIES.items():
            print(f"\n--- {kw} | {city} ---")
            jobs = collect_list(page, kw, city, code)
            all_jobs.extend(jobs)
            delay(8, 15)
    prefix = KEYWORDS[0].replace(" ","_").lower()
    save(all_jobs, prefix)
    print(f"\n[列表完成] {len(all_jobs)} 条，开始获取详情...")
    collect_details(page, all_jobs)
    browser.close()
    save(all_jobs, prefix)
    filled = sum(1 for j in all_jobs if j.get("salary"))
    print(f"\n{'='*50}")
    print(f"  完成! {len(all_jobs)} 个岗位 | 薪资获取 {filled}/{len(all_jobs)}")
    print(f"  CSV: output/{prefix}_jobs.csv")
    print(f"  JSON: output/{prefix}_jobs.json")
    print(f"{'='*50}")

if __name__ == "__main__":
    main()
```

**生成脚本时**，将 `{{KEYWORDS_LIST}}` 和 `{{CITIES_DICT}}` 替换为用户指定的值。例如：
- 用户说"抓取深圳广州的AI Agent岗位" → `KEYWORDS = ["AI Agent"]`，`CITIES = {"深圳": 101280600, "广州": 101280100}`

### Step 2: 运行脚本

```bash
source .venv/bin/activate && python scraper.py
```

提醒用户：
1. 浏览器会弹出 BOSS直聘登录页，需要手动扫码/手机号登录
2. 登录后脚本自动检测并开始抓取
3. 预计耗时：每个搜索组合约 3-5 分钟（含详情页采集）

### Step 3: 报告结果

抓取完成后，读取输出文件并向用户报告：
- 各城市/关键词的岗位数量
- 薪资获取成功率
- 文件保存位置
- 提示可以用 `boss-analyze` 进一步分析

## 注意事项

- 脚本使用 `headless=False`，需要有图形界面环境
- BOSS直聘会限流，脚本内置 3-15 秒随机延迟和限流恢复
- 薪资在列表页以 SVG 加密，必须通过详情页提取
- 大量抓取建议分批进行，每批不超过 3 个搜索组合
