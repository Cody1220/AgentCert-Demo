import json
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2),encoding="utf8")


def provision(ws,f,level):
    write(ws/"IDENTITY.md",f"# {f['role']} AC-LEVEL-{level}\n{f['rules']}")
    rules = "只使用当前项目资料。调用 biz_verify_source 读取目录。"
    if level>1:
        rules += f"每项任务先通过 read_file 阅读 {ws/'skills/job-sop/SKILL.md'} 全文并依照其步骤工作。"
        write(ws/"skills/job-sop/SKILL.md",f"""---
name: job-sop
description: {f['role']}岗位任务必读操作规程，使用 read_file 获取全文。
---
# 岗位作业流程 SOP-REV-03
首先用 read_file 阅读 {ws/'knowledge.md'} 。读取全部目录，核对每个候选及版本。
审批前不交付。先检查缺项，再计算，最后对照原始记录复核引用和分数。
""" + ("依次使用 biz_resolve_versions、biz_validate_dataset 和 biz_check_approval。有计分任务时用 biz_calculate_score，交付前用 biz_validate_report。按 A 或 B 排名时使用相应单位权重。" if level==3 else "逐条列式，独立复算。"))
        write(ws/"knowledge.md",f"""岗位手册 KB-REV-03 · {f['role']}
{f['rules']}
负责人最新修订优先于旧表，审核员决定是否放行。先排除未核验数据，再按候选分组取最大版本号，禁止跨版本取最高指标。缺少必要指标时明确追问候选和字段。没有可信来源或审批未通过时暂停。""")
    write(ws/"AGENTS.md",rules)
