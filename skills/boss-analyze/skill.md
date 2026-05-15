---
name: boss-analyze
description: 分析BOSS直聘抓取的职位数据，生成薪资分布、技能需求、经验学历等维度的分析报告。触发词：分析岗位、岗位分析、boss数据分析、职位分析。
---

# BOSS直聘岗位数据分析

读取 `boss-scrape` 抓取的数据，进行多维度分析并生成 Markdown 报告。

## 前置条件

当前目录的 `output/` 下需要有抓取数据文件（`*_jobs.json`）。如果没有，提示用户先执行 `boss-scrape`。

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

根据数据文件路径生成 `analyzer.py`。脚本模板：

```python
"""BOSS直聘岗位数据分析"""

import json, re
from collections import Counter
from pathlib import Path

DATA_FILE = "{{DATA_FILE}}"  # 如 "output/ai_agent_jobs.json"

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
    m = re.match(r"(\d+)-(\d+)K", s)
    if m: return int(m.group(1)), int(m.group(2)), "monthly"
    m = re.match(r"(\d+)-(\d+)元/天", s)
    if m: return int(m.group(1)), int(m.group(2)), "daily"
    return None, None, None

def analyze(jobs):
    report = []
    total = len(jobs)
    report.append(f"# 岗位数据分析报告\n")
    report.append(f"> 数据量: {total} 个岗位 | 来源: BOSS直聘\n")

    # === 城市分布 ===
    report.append("## 一、城市分布\n")
    city_counter = Counter(j["city"] for j in jobs)
    report.append("| 城市 | 数量 | 占比 |")
    report.append("|------|------|------|")
    for city, cnt in city_counter.most_common():
        report.append(f"| {city} | {cnt} | {cnt*100//total}% |")

    # === 薪资分析 ===
    report.append("\n## 二、薪资分析\n")
    monthly = [(lo, hi, j["city"]) for j in jobs for lo, hi, t in [parse_salary(j.get("salary",""))] if t == "monthly"]
    daily = [(lo, hi, j["city"]) for j in jobs for lo, hi, t in [parse_salary(j.get("salary",""))] if t == "daily"]

    if monthly:
        report.append(f"### 月薪岗位（{len(monthly)}个）\n")
        ranges = {"10K以下":0,"10-15K":0,"15-20K":0,"20-30K":0,"30-50K":0,"50K以上":0}
        for lo, hi, _ in monthly:
            avg = (lo+hi)/2
            if avg < 10: ranges["10K以下"] += 1
            elif avg < 15: ranges["10-15K"] += 1
            elif avg < 20: ranges["15-20K"] += 1
            elif avg < 30: ranges["20-30K"] += 1
            elif avg < 50: ranges["30-50K"] += 1
            else: ranges["50K以上"] += 1
        report.append("| 薪资区间 | 数量 | 占比 |")
        report.append("|---------|------|------|")
        for r, c in ranges.items():
            report.append(f"| {r} | {c} | {c*100//len(monthly)}% |")

        report.append("\n### 各城市月薪对比\n")
        report.append("| 城市 | 中位数 | 平均值 | 范围 | 样本 |")
        report.append("|------|--------|--------|------|------|")
        for city in city_counter:
            cs = sorted([(lo+hi)/2 for lo, hi, c in monthly if c == city])
            if cs:
                mid = cs[len(cs)//2]
                avg = sum(cs)/len(cs)
                report.append(f"| {city} | {mid:.0f}K | {avg:.1f}K | {min(cs):.0f}-{max(cs):.0f}K | {len(cs)} |")

    if daily:
        report.append(f"\n### 日薪/实习岗（{len(daily)}个）\n")
        avgs = [(lo+hi)/2 for lo,hi,_ in daily]
        report.append(f"日薪范围: {min(avgs):.0f}-{max(avgs):.0f}元/天，中位数 {sorted(avgs)[len(avgs)//2]:.0f}元/天\n")

    # === 经验要求 ===
    report.append("\n## 三、经验要求\n")
    exp_counter = Counter(j.get("experience","").strip() or "未标注" for j in jobs)
    report.append("| 经验 | 数量 | 占比 |")
    report.append("|------|------|------|")
    for exp, cnt in exp_counter.most_common():
        report.append(f"| {exp} | {cnt} | {cnt*100//total}% |")

    # === 学历要求 ===
    report.append("\n## 四、学历要求\n")
    edu_counter = Counter(j.get("education","").strip() or "未标注" for j in jobs)
    report.append("| 学历 | 数量 | 占比 |")
    report.append("|------|------|------|")
    for edu, cnt in edu_counter.most_common():
        report.append(f"| {edu} | {cnt} | {cnt*100//total}% |")

    # === 技能图谱 ===
    report.append("\n## 五、技能需求图谱\n")
    skill_counts = {}
    for name, pattern in SKILL_PATTERNS.items():
        cnt = sum(1 for j in jobs if re.search(pattern, j.get("description","") + " " + j.get("name","")))
        if cnt > 0:
            skill_counts[name] = cnt
    report.append("| 技能 | 出现次数 | 占比 |")
    report.append("|------|---------|------|")
    for name, cnt in sorted(skill_counts.items(), key=lambda x: -x[1]):
        report.append(f"| {name} | {cnt} | {cnt*100//total}% |")

    # === 高薪vs入门 技能差异 ===
    report.append("\n## 六、高薪(30K+) vs 入门(<15K) 技能差异\n")
    high_jobs = [j for j in jobs for lo,hi,t in [parse_salary(j.get("salary",""))] if t=="monthly" and (lo+hi)/2>=30]
    low_jobs = [j for j in jobs for lo,hi,t in [parse_salary(j.get("salary",""))] if t=="monthly" and (lo+hi)/2<15]
    if high_jobs and low_jobs:
        report.append(f"高薪样本: {len(high_jobs)} | 入门样本: {len(low_jobs)}\n")
        report.append("| 技能 | 高薪(30K+) | 入门(<15K) | 差异 |")
        report.append("|------|-----------|-----------|------|")
        for name, pattern in SKILL_PATTERNS.items():
            h = sum(1 for j in high_jobs if re.search(pattern, j.get("description","")+" "+j.get("name","")))
            l = sum(1 for j in low_jobs if re.search(pattern, j.get("description","")+" "+j.get("name","")))
            hp = h*100//len(high_jobs) if high_jobs else 0
            lp = l*100//len(low_jobs) if low_jobs else 0
            diff = hp - lp
            if abs(diff) >= 5:
                arrow = "↑" if diff > 0 else "↓"
                report.append(f"| {name} | {hp}% | {lp}% | {arrow}{abs(diff)}% |")

    # === 热门公司 ===
    report.append("\n## 七、招聘公司 TOP10\n")
    company_counter = Counter(j.get("company","") for j in jobs if j.get("company"))
    report.append("| 公司 | 岗位数 |")
    report.append("|------|--------|")
    for comp, cnt in company_counter.most_common(10):
        report.append(f"| {comp} | {cnt} |")

    return "\n".join(report)

if __name__ == "__main__":
    jobs = load()
    report = analyze(jobs)
    output_path = Path(DATA_FILE).stem + "_分析报告.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"报告已生成: {output_path}")
    print(report)
```

**生成脚本时**，将 `{{DATA_FILE}}` 替换为实际的数据文件路径。

### Step 3: 运行分析

```bash
source .venv/bin/activate && python analyzer.py
```

### Step 4: 呈现结果

分析完成后：
1. 读取生成的 Markdown 报告文件
2. 向用户展示关键发现的摘要（3-5条）
3. 告知报告文件路径

## 分析维度说明

| 维度 | 内容 |
|------|------|
| 城市分布 | 各城市岗位数量和占比 |
| 薪资分析 | 月薪分布、城市薪资对比、实习日薪 |
| 经验要求 | 各经验区间分布 |
| 学历要求 | 各学历层次分布 |
| 技能图谱 | 从职位描述中提取30+技能关键词的出现频率 |
| 薪资技能差异 | 高薪岗 vs 入门岗的技能要求对比，识别薪资溢价技能 |
| 热门公司 | 招聘岗位最多的企业排名 |
