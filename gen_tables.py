# -*- coding: utf-8 -*-
"""gen_tables.py — 生成 tables/steps.xlsx、tables/status_enum.xlsx、JSON 旁车与 rules/assignment_conflict_rules.md。"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import flow_spec as fs

ROOT = Path(__file__).parent
HDR_FILL = PatternFill("solid", fgColor="333F50")
HDR_FONT = Font(color="FFFFFF", bold=True, size=11)
WRAP = Alignment(wrap_text=True, vertical="top")
THIN = Border(*[Side(style="thin", color="B0BEC5")] * 4)

def style_sheet(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.alignment = Alignment(vertical="center")
    for row in ws.iter_rows(min_row=1):
        for c in row:
            c.border = THIN
            if c.row > 1:
                c.alignment = WRAP
    ws.freeze_panes = "A2"

def gen_steps_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "步骤说明表"
    ws.append(fs.STEP_TABLE_COLUMNS)
    for row in fs.STEP_TABLE_ROWS:
        ws.append(row)
    style_sheet(ws, [8, 22, 14, 26, 30, 30, 10, 22])
    out = ROOT / "tables" / "steps.xlsx"
    wb.save(out)
    print(f"written {out}")

def gen_status_enum_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "线索状态流转表"
    ws.append(["序号", "当前状态 (from)", "流转后状态 (to)", "触发条件 (trigger)", "执行角色 (actor)", "守卫/约束 (guard)"])
    for i, t in enumerate(fs.TRANSITIONS, 1):
        ws.append([i, t["from"], t["to"], t["trigger"], t["actor"], t["guard"]])
    style_sheet(ws, [6, 14, 14, 52, 14, 34])

    ws2 = wb.create_sheet("状态枚举")
    ws2.append(["序号", "状态名称"])
    for i, s in enumerate(fs.STATUSES, 1):
        ws2.append([i, s])
    style_sheet(ws2, [6, 16])
    out = ROOT / "tables" / "status_enum.xlsx"
    wb.save(out)
    print(f"written {out}")

def gen_json():
    steps = [{"id": s["id"], "name": s["name"], "lane": next(l["name"] for l in fs.LANES if l["id"] == s["lane"]),
              "note": s["note"]} for s in fs.STEPS]
    (ROOT / "tables" / "steps.json").write_text(
        json.dumps({"steps": steps}, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "tables" / "status_enum.json").write_text(
        json.dumps({"statuses": fs.STATUSES, "transitions": fs.TRANSITIONS},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "rules" / "rules.json").write_text(
        json.dumps({"assignment_rules": fs.ASSIGNMENT_RULES, "conflict_rules": fs.CONFLICT_RULES},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print("written tables/steps.json, tables/status_enum.json, rules/rules.json")

def gen_rules_md():
    lines = [
        "# 分配与撞单规则说明",
        "",
        "> 本文件为招商接待与参观流程泳道图的配套规则说明。全部内容为虚构流程设计，不含任何真实个人或企业信息。",
        "",
        "## 一、分配规则（图中 S4 分配招商步骤标注）",
        "",
    ]
    for r in fs.ASSIGNMENT_RULES:
        lines += [f"- **{r['id']} {r['name']}**（关联步骤：{r['step_id']}，{r['annotation']}）",
                  f"  规则：{r['rule']}"]
    lines += ["", "分配动作完成后启动首次响应计时；工作时间内 2 小时未完成首次响应，由定时事件 T_first_response 超时提醒招商主管（图中 T_first_response 节点）。", ""]
    lines += ["## 二、撞单规则（图中 S3 合并到已有线索步骤标注）", ""]
    for r in fs.CONFLICT_RULES:
        lines += [f"- **{r['id']} {r['name']}**（关联步骤：{r['step_id']}，{r['annotation']}）",
                  f"  规则：{r['rule']}"]
    lines += [
        "",
        "## 三、规则与图中步骤的对应关系（fail-closed 校验）",
        "",
        "每条规则必须携带 step_id 且该 step_id 必须存在于泳道图步骤清单中；孤儿规则（step_id 不存在或缺失）在交付校验中直接拒绝（见 tests/test_verify.py::test_rules_have_step_ids_and_orphan_rejected）。",
        "",
        "| 规则ID | 类型 | 关联步骤 | 图中标注 |",
        "|---|---|---|---|",
    ]
    for r in fs.ASSIGNMENT_RULES:
        lines.append(f"| {r['id']} | 分配规则 | {r['step_id']} | 步骤节点内规则ID标注 + 本泳道红字标注框 |")
    for r in fs.CONFLICT_RULES:
        lines.append(f"| {r['id']} | 撞单规则 | {r['step_id']} | 步骤节点内规则ID标注 + 本泳道红字标注框 |")
    lines += [
        "",
        "## 四、与依赖工单的对接点（S1-INT 调研与访谈工具）",
        "",
        "- 本单按订单依赖条款以接口桩/mock 先行：若核心团队后续提供访谈纪要或 SOP 卡片，以其为准修订本图与本说明，并在修订处标注修订来源（订单原文要求）。",
        "- 分配规则 AR1 的「行业→招商负责池」映射、AR2 的轮询索引 next_owner_index，预留为 S1-INT 调研产出后的可配置参数。",
        "- 报价审批子流程（图中 S11）为引用外部子流程，本单不展开其内部步骤。",
        "",
    ]
    out = ROOT / "rules" / "assignment_conflict_rules.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"written {out}")

if __name__ == "__main__":
    gen_steps_xlsx()
    gen_status_enum_xlsx()
    gen_json()
    gen_rules_md()
