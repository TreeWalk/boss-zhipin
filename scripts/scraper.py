"""
BOSS直聘 AI Agent 岗位抓取
城市: 深圳、广州、东莞
流程: 列表页采集 → 逐个详情页获取薪资/描述
"""

import json
import csv
import time
import random
from pathlib import Path
from cloakbrowser import launch

CITIES = {
    "深圳": 101280600,
    "广州": 101280100,
    "东莞": 101281600,
}

KEYWORD = "AI Agent"
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
SALARY_DIR = OUTPUT_DIR / "salary_screenshots"
SALARY_DIR.mkdir(exist_ok=True)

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
    const sal = document.querySelector('.salary, .job-banner .salary, .info-primary .salary');
    r.salary = sal ? sal.textContent.trim() : '';

    const desc = document.querySelector('.job-sec-text, .job-detail-section .text, .text.fold-text');
    r.description = desc ? desc.textContent.trim() : '';

    const tags = document.querySelectorAll('.job-primary-tag-list li, .job-detail-tag span, .info-primary p .tag-item');
    r.detailTags = Array.from(tags).map(t => t.textContent.trim());

    const companyTags = document.querySelectorAll('.sider-company-info li, .company-info-tag, .company-info li');
    const ct = Array.from(companyTags).map(t => t.textContent.trim()).filter(Boolean);
    r.industry = '';
    r.scale = '';
    r.financing = '';
    for (const t of ct) {
        if (t.match(/\\d+.*人/) || t.includes('以上') || t.includes('少于'))
            r.scale = t;
        else if (t.includes('融资') || t.includes('上市') || t.includes('不需要融资'))
            r.financing = t;
        else if (t.length > 1 && t.length < 20)
            r.industry = r.industry || t;
    }
    r.companyTagsRaw = ct;
    return r;
}
"""


def delay(a=3, b=7):
    time.sleep(random.uniform(a, b))


def wait_jobs(page, sec=25):
    for _ in range(sec):
        time.sleep(1)
        try:
            n = page.evaluate("document.querySelectorAll('li.job-card-box').length")
            if n > 0:
                return n
        except Exception:
            pass
    return 0


def login_and_wait(page):
    page.goto("https://www.zhipin.com/web/user/?ka=header-login",
              wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)
    print("[等待登录] 请在浏览器中登录，自动检测中...")
    for i in range(36):
        time.sleep(5)
        try:
            cookies = page.context.cookies()
            has_token = any(c["name"] in ("token", "wt2", "bst") for c in cookies)
            url = page.url
            if has_token or ("user" not in url and "login" not in url):
                print(f"[登录成功] 第{i+1}次检测通过")
                return True
            print(f"  [{i+1}/36] 等待中...", end="\r")
        except Exception:
            pass
    print("\n[超时] 未检测到登录")
    return False


def collect_list(page, city_name, city_code):
    """采集列表页，返回基础职位列表"""
    jobs = []
    for pg in (1, 2, 3):
        url = (f"https://www.zhipin.com/web/geek/job"
               f"?query={KEYWORD}&city={city_code}&page={pg}")
        print(f"  [第{pg}页] {url}")
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  [导航错误] {e}")
            break

        n = wait_jobs(page, sec=20)
        if n == 0:
            print(f"  [无结果] 跳过后续页")
            break

        page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
        time.sleep(1.5)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)

        batch = page.evaluate(JS_LIST)
        # 去重
        existing_links = {j["link"] for j in jobs}
        new = [j for j in batch if j["link"] not in existing_links]
        for j in new:
            j["keyword"] = KEYWORD
            j["city"] = city_name
        jobs.extend(new)
        print(f"  [第{pg}页] 新增 {len(new)} 条 (累计 {len(jobs)})")

        delay(6, 12)

    return jobs


def collect_details(page, jobs):
    """逐个访问详情页获取薪资/描述/公司信息"""
    total = len(jobs)
    for i, job in enumerate(jobs, 1):
        link = job.get("link", "")
        if not link:
            continue

        name_short = job["name"][:25]
        print(f"  [{i}/{total}] {name_short}...", end=" ", flush=True)

        full_url = f"https://www.zhipin.com{link}" if link.startswith("/") else link
        try:
            page.goto(full_url, wait_until="domcontentloaded", timeout=20000)
            time.sleep(random.uniform(3, 6))

            # 截图薪资
            sal_el = page.query_selector(".salary, .info-primary .salary")
            if sal_el and sal_el.is_visible():
                sal_el.screenshot(path=str(SALARY_DIR / f"ai_{i:03d}.png"))

            detail = page.evaluate(JS_DETAIL)
            job["salary"] = detail.get("salary", "")
            job["description"] = detail.get("description", "")[:500]
            job["industry"] = detail.get("industry", "")
            job["scale"] = detail.get("scale", "")
            job["financing"] = detail.get("financing", "")
            job["companyTagsRaw"] = detail.get("companyTagsRaw", [])

            print(f"{job['salary']} | {job['industry']} | {job['scale']}")

        except Exception as e:
            err = str(e)[:60]
            print(f"错误: {err}")
            if "DISCONNECTED" in err.upper() or "ABORTED" in err.upper():
                print("  [限流] 等待60秒后继续...")
                time.sleep(60)
                try:
                    page.goto("https://www.zhipin.com/", wait_until="domcontentloaded", timeout=20000)
                    time.sleep(5)
                except Exception:
                    pass

        delay(3, 6)


def save(jobs):
    with open(OUTPUT_DIR / "ai_agent_jobs.json", "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)

    fieldnames = [
        "keyword", "city", "name", "salary",
        "experience", "education", "company", "location",
        "industry", "scale", "financing", "description", "link",
    ]
    with open(OUTPUT_DIR / "ai_agent_jobs.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(jobs)


def main():
    print("=" * 60)
    print("  BOSS直聘 AI Agent 岗位采集")
    print(f"  城市: {', '.join(CITIES.keys())}")
    print("=" * 60)

    browser = launch(headless=False, humanize=True)
    page = browser.new_page()

    login_and_wait(page)
    page.goto("https://www.zhipin.com/", wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)

    # 阶段1: 列表采集
    all_jobs = []
    for city_name, city_code in CITIES.items():
        print(f"\n{'='*50}")
        print(f"  列表采集: AI Agent | {city_name}")
        print(f"{'='*50}")
        jobs = collect_list(page, city_name, city_code)
        all_jobs.extend(jobs)
        delay(8, 15)

    save(all_jobs)
    print(f"\n[列表采集完成] 共 {len(all_jobs)} 条")

    # 阶段2: 详情采集
    print(f"\n{'='*50}")
    print(f"  详情采集: 逐个获取薪资/描述/公司信息")
    print(f"{'='*50}")
    collect_details(page, all_jobs)

    browser.close()
    save(all_jobs)

    filled = sum(1 for j in all_jobs if j.get("salary"))
    print(f"\n{'='*60}")
    print(f"  完成！")
    print(f"  总计: {len(all_jobs)} 个 AI Agent 岗位")
    for city in CITIES:
        n = sum(1 for j in all_jobs if j["city"] == city)
        print(f"    {city}: {n} 个")
    print(f"  薪资获取: {filled}/{len(all_jobs)}")
    print(f"  JSON: output/ai_agent_jobs.json")
    print(f"  CSV:  output/ai_agent_jobs.csv")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
