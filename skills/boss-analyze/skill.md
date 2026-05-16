---
name: boss-analyze
description: 分析BOSS直聘抓取的职位数据，生成带可视化图表的HTML分析报告。触发词：分析岗位、岗位分析、boss数据分析、职位分析。
---

# BOSS直聘岗位数据分析

读取 `boss-scrape` 抓取的数据，进行多维度分析并生成带图表的 HTML 报告。

## 前置条件检测（每次必先执行）

检查是否有可分析的数据：

```bash
ls -lt output/*_jobs.json 2>/dev/null | head -5
```

- 找到 JSON 文件 → 继续，默认使用最新的那个
- 无文件或 output 目录不存在 → 告诉用户：「没有找到抓取数据，请先说"抓取boss岗位"来采集数据。」**不要继续执行**

同时检查 Python 环境（分析脚本需要 Python）：

```bash
source .venv/bin/activate 2>/dev/null && python -c "print('ENV:OK')" 2>&1
```

- 报错 → 告诉用户先说"配置boss抓取"初始化环境

## 参数获取

从用户消息中提取分析意图，如果不明确则默认做全维度分析：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| **数据文件** | output/ 下的 JSON 文件 | 自动检测最新的 `*_jobs.json` |
| **分析维度** | 用户关注的维度 | 全部（薪资+技能+经验+学历+公司） |

## 执行流程

### Step 1: 定位数据文件

```bash
ls -lt output/*_jobs.json 2>/dev/null | head -5
```

如果有多个文件，让用户选择或默认使用最新的。

### Step 2: 生成分析脚本

根据数据文件路径生成 `analyzer.py`，输出为 HTML 报告。脚本模板：

```python
"""BOSS直聘岗位数据分析 — 生成HTML可视化报告"""

import json, re, html as html_mod
from collections import Counter
from pathlib import Path
from datetime import datetime

DATA_FILE = "{{DATA_FILE}}"

SKILL_PATTERNS = {
    "Python": r"[Pp]ython",
    "Java": r"\bJava\b",
    "Go": r"\b[Gg]o\b|[Gg]olang",
    "C++": r"C\+\+",
    "TypeScript/JS": r"[Tt]ype[Ss]cript|JavaScript|[Nn]ode",
    "Rust": r"\bRust\b",
    "LangChain": r"[Ll]ang[Cc]hain",
    "LangGraph": r"[Ll]ang[Gg]raph",
    "LlamaIndex": r"[Ll]lama[Ii]ndex",
    "Dify": r"[Dd]ify",
    "Coze": r"[Cc]oze|扣子",
    "RAG": r"\bRAG\b|检索增强",
    "MCP": r"\bMCP\b",
    "Function Call": r"[Ff]unction.?[Cc]all|工具调用|Tool.?[Uu]se",
    "Prompt工程": r"[Pp]rompt|提示词",
    "微调/Fine-tune": r"微调|[Ff]ine.?[Tt]un|SFT|RLHF|LoRA|DPO",
    "PyTorch": r"[Pp]y[Tt]orch",
    "NLP": r"\bNLP\b|自然语言",
    "多模态": r"多模态|[Mm]ulti.?[Mm]odal",
    "向量数据库": r"向量数据库|Milvus|Pinecone|Chroma|Weaviate",
    "Docker/K8s": r"[Dd]ocker|[Kk]ubernetes|K8s",
    "React/Vue": r"[Rr]eact|[Vv]ue",
    "FastAPI/Flask": r"[Ff]ast[Aa][Pp][Ii]|[Ff]lask",
    "数据库": r"MySQL|[Pp]ostgre|Redis|MongoDB|数据库",
    "大模型/LLM": r"大模型|LLM|[Ll]arge.?[Ll]anguage",
    "Multi-Agent": r"[Mm]ulti.?[Aa]gent|多智能体",
    "Spring": r"[Ss]pring",
    "强化学习": r"强化学习|[Rr]einforcement",
}

def load():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def parse_salary(s):
    m = re.match(r"(\d+)-(\d+)K", s or "")
    if m: return int(m.group(1)), int(m.group(2)), "monthly"
    m = re.match(r"(\d+)-(\d+)元/天", s or "")
    if m: return int(m.group(1)), int(m.group(2)), "daily"
    return None, None, None

def esc(s):
    return html_mod.escape(str(s))

def analyze(jobs):
    total = len(jobs)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    city_counter = Counter(j["city"] for j in jobs)
    exp_counter = Counter(j.get("experience","").strip() or "未标注" for j in jobs)
    edu_counter = Counter(j.get("education","").strip() or "未标注" for j in jobs)

    monthly = [(lo, hi, j["city"]) for j in jobs for lo, hi, t in [parse_salary(j.get("salary",""))] if t == "monthly"]
    daily = [(lo, hi, j["city"]) for j in jobs for lo, hi, t in [parse_salary(j.get("salary",""))] if t == "daily"]

    salary_ranges = {"10K以下":0,"10-15K":0,"15-20K":0,"20-30K":0,"30-50K":0,"50K以上":0}
    for lo, hi, _ in monthly:
        avg = (lo+hi)/2
        if avg < 10: salary_ranges["10K以下"] += 1
        elif avg < 15: salary_ranges["10-15K"] += 1
        elif avg < 20: salary_ranges["15-20K"] += 1
        elif avg < 30: salary_ranges["20-30K"] += 1
        elif avg < 50: salary_ranges["30-50K"] += 1
        else: salary_ranges["50K以上"] += 1

    city_salary = {}
    for city in city_counter:
        cs = sorted([(lo+hi)/2 for lo, hi, c in monthly if c == city])
        if cs:
            city_salary[city] = {"median": cs[len(cs)//2], "avg": sum(cs)/len(cs), "min": min(cs), "max": max(cs), "n": len(cs)}

    skill_counts = {}
    for name, pattern in SKILL_PATTERNS.items():
        cnt = sum(1 for j in jobs if re.search(pattern, j.get("description","") + " " + j.get("name","")))
        if cnt > 0:
            skill_counts[name] = cnt
    sorted_skills = sorted(skill_counts.items(), key=lambda x: -x[1])

    high_jobs = [j for j in jobs for lo,hi,t in [parse_salary(j.get("salary",""))] if t=="monthly" and (lo+hi)/2>=30]
    low_jobs = [j for j in jobs for lo,hi,t in [parse_salary(j.get("salary",""))] if t=="monthly" and (lo+hi)/2<15]
    skill_diff = []
    for name, pattern in SKILL_PATTERNS.items():
        hp = (sum(1 for j in high_jobs if re.search(pattern, j.get("description","")+" "+j.get("name","")))*100//len(high_jobs)) if high_jobs else 0
        lp = (sum(1 for j in low_jobs if re.search(pattern, j.get("description","")+" "+j.get("name","")))*100//len(low_jobs)) if low_jobs else 0
        if abs(hp - lp) >= 5:
            skill_diff.append((name, hp, lp, hp - lp))
    skill_diff.sort(key=lambda x: -x[3])

    company_counter = Counter(j.get("company","") for j in jobs if j.get("company"))

    # ===== 构建 HTML =====
    city_labels = json.dumps(list(city_counter.keys()), ensure_ascii=False)
    city_values = json.dumps(list(city_counter.values()))

    salary_labels = json.dumps(list(salary_ranges.keys()), ensure_ascii=False)
    salary_values = json.dumps(list(salary_ranges.values()))

    exp_labels = json.dumps([k for k,_ in exp_counter.most_common()], ensure_ascii=False)
    exp_values = json.dumps([v for _,v in exp_counter.most_common()])

    edu_labels = json.dumps([k for k,_ in edu_counter.most_common()], ensure_ascii=False)
    edu_values = json.dumps([v for _,v in edu_counter.most_common()])

    skill_top15 = sorted_skills[:15]
    skill_labels_js = json.dumps([s[0] for s in skill_top15], ensure_ascii=False)
    skill_values_js = json.dumps([s[1] for s in skill_top15])

    city_salary_rows = ""
    for city, d in city_salary.items():
        city_salary_rows += f'<tr><td>{esc(city)}</td><td><strong>{d["median"]:.0f}K</strong></td><td>{d["avg"]:.1f}K</td><td>{d["min"]:.0f}-{d["max"]:.0f}K</td><td>{d["n"]}</td></tr>\n'

    diff_rows = ""
    for name, hp, lp, diff in skill_diff:
        arrow = "↑" if diff > 0 else "↓"
        color = "#10b981" if diff > 0 else "#ef4444"
        diff_rows += f'<tr><td>{esc(name)}</td><td>{hp}%</td><td>{lp}%</td><td style="color:{color};font-weight:700">{arrow}{abs(diff)}%</td></tr>\n'

    company_rows = ""
    for comp, cnt in company_counter.most_common(15):
        pct = cnt * 100 / total
        company_rows += f'<tr><td>{esc(comp)}</td><td>{cnt}</td><td><div class="bar" style="width:{pct*10:.0f}%"></div></td></tr>\n'

    job_rows = ""
    for j in sorted(jobs, key=lambda x: x.get("salary",""), reverse=True)[:50]:
        job_rows += f'''<tr>
            <td>{esc(j.get("name",""))}</td>
            <td><strong>{esc(j.get("salary",""))}</strong></td>
            <td>{esc(j.get("city",""))}</td>
            <td>{esc(j.get("experience",""))}</td>
            <td>{esc(j.get("education",""))}</td>
            <td>{esc(j.get("company",""))}</td>
        </tr>\n'''

    daily_summary = ""
    if daily:
        avgs = [(lo+hi)/2 for lo,hi,_ in daily]
        daily_summary = f'<p class="stat-note">实习/日薪岗 {len(daily)} 个，日薪 {min(avgs):.0f}-{max(avgs):.0f} 元/天，中位数 {sorted(avgs)[len(avgs)//2]:.0f} 元/天</p>'

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>岗位数据分析报告</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<style>
  :root {{ --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #e2e8f0; --text2: #94a3b8; --accent: #38bdf8; --green: #10b981; --red: #ef4444; --orange: #f59e0b; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, "SF Pro Display", "Helvetica Neue", sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }}
  .container {{ max-width: 1200px; margin: 0 auto; padding: 2rem; }}
  header {{ text-align: center; padding: 3rem 0 2rem; }}
  header h1 {{ font-size: 2.2rem; font-weight: 700; background: linear-gradient(135deg, var(--accent), var(--green)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  header p {{ color: var(--text2); margin-top: .5rem; font-size: .95rem; }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 2rem 0; }}
  .stat-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.5rem; text-align: center; }}
  .stat-card .num {{ font-size: 2rem; font-weight: 700; color: var(--accent); }}
  .stat-card .label {{ font-size: .85rem; color: var(--text2); margin-top: .3rem; }}
  section {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 2rem; margin: 1.5rem 0; }}
  section h2 {{ font-size: 1.3rem; margin-bottom: 1.2rem; display: flex; align-items: center; gap: .5rem; }}
  section h2 .icon {{ font-size: 1.1rem; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; }}
  @media (max-width: 768px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  .chart-box {{ position: relative; height: 300px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: .9rem; }}
  th, td {{ padding: .6rem .8rem; text-align: left; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--text2); font-weight: 600; font-size: .8rem; text-transform: uppercase; letter-spacing: .05em; }}
  tr:hover {{ background: rgba(56,189,248,.05); }}
  .bar {{ height: 8px; background: linear-gradient(90deg, var(--accent), var(--green)); border-radius: 4px; min-width: 4px; }}
  .stat-note {{ color: var(--text2); font-size: .9rem; margin-top: 1rem; padding: .8rem; background: rgba(56,189,248,.08); border-radius: 8px; }}
  .badge {{ display: inline-block; padding: .15rem .6rem; border-radius: 20px; font-size: .75rem; font-weight: 600; }}
  .badge-high {{ background: rgba(16,185,129,.15); color: var(--green); }}
  .badge-low {{ background: rgba(239,68,68,.15); color: var(--red); }}
  footer {{ text-align: center; color: var(--text2); font-size: .8rem; padding: 2rem 0; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>岗位数据分析报告</h1>
    <p>数据来源: BOSS直聘 | 生成时间: {now} | 共 {total} 个岗位</p>
  </header>

  <div class="stats">
    <div class="stat-card"><div class="num">{total}</div><div class="label">总岗位数</div></div>
    <div class="stat-card"><div class="num">{len(monthly)}</div><div class="label">月薪岗位</div></div>
    <div class="stat-card"><div class="num">{len(daily)}</div><div class="label">实习/日薪岗</div></div>
    <div class="stat-card"><div class="num">{len(city_counter)}</div><div class="label">覆盖城市</div></div>
  </div>

  <section>
    <h2><span class="icon">💰</span> 薪资分析</h2>
    <div class="grid-2">
      <div><div class="chart-box"><canvas id="salaryChart"></canvas></div></div>
      <div>
        <h3 style="font-size:1rem;margin-bottom:.8rem;color:var(--text2)">各城市月薪对比</h3>
        <table>
          <tr><th>城市</th><th>中位数</th><th>平均</th><th>范围</th><th>样本</th></tr>
          {city_salary_rows}
        </table>
        {daily_summary}
      </div>
    </div>
  </section>

  <section>
    <h2><span class="icon">📊</span> 城市 & 经验 & 学历</h2>
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:1.5rem">
      <div><div class="chart-box"><canvas id="cityChart"></canvas></div></div>
      <div><div class="chart-box"><canvas id="expChart"></canvas></div></div>
      <div><div class="chart-box"><canvas id="eduChart"></canvas></div></div>
    </div>
  </section>

  <section>
    <h2><span class="icon">🛠</span> 技能需求 TOP15</h2>
    <div class="chart-box" style="height:400px"><canvas id="skillChart"></canvas></div>
  </section>

  <section>
    <h2><span class="icon">⚡</span> 高薪(30K+) vs 入门(&lt;15K) 技能差异</h2>
    <p style="color:var(--text2);margin-bottom:1rem;font-size:.9rem">高薪样本 {len(high_jobs)} 个 | 入门样本 {len(low_jobs)} 个 — 差异 ≥5% 的技能</p>
    <table>
      <tr><th>技能</th><th>高薪(30K+)</th><th>入门(&lt;15K)</th><th>差异</th></tr>
      {diff_rows}
    </table>
  </section>

  <section>
    <h2><span class="icon">🏢</span> 招聘公司 TOP15</h2>
    <table>
      <tr><th>公司</th><th>岗位数</th><th></th></tr>
      {company_rows}
    </table>
  </section>

  <section>
    <h2><span class="icon">📋</span> 岗位明细 (薪资排序 TOP50)</h2>
    <div style="overflow-x:auto">
    <table>
      <tr><th>职位</th><th>薪资</th><th>城市</th><th>经验</th><th>学历</th><th>公司</th></tr>
      {job_rows}
    </table>
    </div>
  </section>

  <footer>boss-zhipin plugin | 数据仅供个人求职研究参考</footer>
</div>

<script>
const dft = {{ responsive: true, maintainAspectRatio: false, plugins: {{ legend: {{ labels: {{ color: '#94a3b8' }} }} }} }};
const colors = ['#38bdf8','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4','#84cc16'];

new Chart(document.getElementById('salaryChart'), {{
  type: 'bar',
  data: {{ labels: {salary_labels}, datasets: [{{ label: '岗位数', data: {salary_values}, backgroundColor: colors.slice(0,6), borderRadius: 6 }}] }},
  options: {{ ...dft, plugins: {{ ...dft.plugins, title: {{ display: true, text: '月薪分布', color: '#e2e8f0' }} }}, scales: {{ x: {{ ticks: {{ color: '#94a3b8' }} }}, y: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: '#334155' }} }} }} }}
}});

new Chart(document.getElementById('cityChart'), {{
  type: 'doughnut',
  data: {{ labels: {city_labels}, datasets: [{{ data: {city_values}, backgroundColor: colors }}] }},
  options: {{ ...dft, plugins: {{ ...dft.plugins, title: {{ display: true, text: '城市分布', color: '#e2e8f0' }} }} }}
}});

new Chart(document.getElementById('expChart'), {{
  type: 'doughnut',
  data: {{ labels: {exp_labels}, datasets: [{{ data: {exp_values}, backgroundColor: colors }}] }},
  options: {{ ...dft, plugins: {{ ...dft.plugins, title: {{ display: true, text: '经验要求', color: '#e2e8f0' }} }} }}
}});

new Chart(document.getElementById('eduChart'), {{
  type: 'doughnut',
  data: {{ labels: {edu_labels}, datasets: [{{ data: {edu_values}, backgroundColor: colors }}] }},
  options: {{ ...dft, plugins: {{ ...dft.plugins, title: {{ display: true, text: '学历要求', color: '#e2e8f0' }} }} }}
}});

new Chart(document.getElementById('skillChart'), {{
  type: 'bar',
  data: {{ labels: {skill_labels_js}, datasets: [{{ label: '出现次数', data: {skill_values_js}, backgroundColor: '#38bdf8', borderRadius: 4 }}] }},
  options: {{ ...dft, indexAxis: 'y', plugins: {{ ...dft.plugins, title: {{ display: true, text: '技能需求频率 (从职位描述提取)', color: '#e2e8f0' }} }}, scales: {{ x: {{ ticks: {{ color: '#94a3b8' }}, grid: {{ color: '#334155' }} }}, y: {{ ticks: {{ color: '#94a3b8' }} }} }} }}
}});
</script>
</body>
</html>'''

if __name__ == "__main__":
    jobs = load()
    report_html = analyze(jobs)
    output_path = Path(DATA_FILE).stem + "_分析报告.html"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_html)
    print(f"报告已生成: {output_path}")
```

**生成脚本时**，将 `{{DATA_FILE}}` 替换为实际的数据文件路径。

### Step 3: 运行分析

```bash
source .venv/bin/activate && python analyzer.py
```

### Step 4: 打开报告

```bash
open *_分析报告.html   # macOS
# 或
xdg-open *_分析报告.html  # Linux
```

### Step 5: 呈现结果

分析完成后：
1. 自动用浏览器打开 HTML 报告
2. 向用户展示关键发现的摘要（3-5条）
3. 告知报告文件路径

## 报告包含的可视化

| 图表 | 类型 | 内容 |
|------|------|------|
| 月薪分布 | 柱状图 | 6个薪资区间的岗位数量 |
| 城市分布 | 环形图 | 各城市岗位占比 |
| 经验要求 | 环形图 | 各经验区间分布 |
| 学历要求 | 环形图 | 各学历层次分布 |
| 技能需求TOP15 | 横向柱状图 | 从职位描述中提取的热门技能 |
| 高薪vs入门 | 表格 | 技能出现率差异对比 |
| 招聘公司TOP15 | 表格+进度条 | 招聘量最大的企业 |
| 岗位明细TOP50 | 表格 | 按薪资排序的具体职位列表 |
