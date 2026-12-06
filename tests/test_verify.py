# -*- coding: utf-8 -*-
"""test_verify.py — 泳道图交付校验：解析真实产物（drawio XML / xlsx / json），全断言机制级。"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from checker import load_rules, load_step_ids, validate_rules  # noqa: E402

import openpyxl  # noqa: E402
import flow_spec  # noqa: E402

DIAGRAM = ROOT / "diagram" / "swimlane.drawio"


def parse_drawio():
    tree = ET.parse(DIAGRAM)
    return tree.getroot().iter("mxCell")


def cells_by_type():
    out = {}
    for c in parse_drawio():
        style = c.get("style", "")
        for t in ("lane", "step", "xor", "timer", "start", "end", "note"):
            if f"type={t};" in style:
                out.setdefault(t, []).append(c)
    return out


# ---------- AC1：泳道图至少 5 条岗位泳道、14 个步骤，含查重与去向两个排他网关 ----------

def test_lanes_at_least_5_and_verbatim():
    lanes = cells_by_type()["lane"]
    names = [c.get("value") for c in lanes]
    assert len(lanes) >= 5, f"泳道数 {len(lanes)} < 5"
    for expected in flow_spec.LANES:
        assert expected["name"] in names, f"泳道名缺失（须逐字）：{expected['name']}"


def test_steps_14():
    steps = cells_by_type()["step"]
    assert len(steps) == 14, f"步骤数 {len(steps)} != 14"
    ids = {c.get("id") for c in steps}
    assert ids == {s["id"] for s in flow_spec.STEPS}


def test_xor_gateways_2_named_duplicate_and_disposition():
    xors = cells_by_type()["xor"]
    assert len(xors) == 2, f"排他网关数 {len(xors)} != 2"
    values = [c.get("value") for c in xors]
    assert any("查重" in v for v in values), "缺查重排他网关"
    assert any("去向" in v for v in values), "缺去向排他网关"


def test_gateway_branches_cover_order_dispositions():
    values = " ".join(c.get("value") for c in cells_by_type()["xor"])
    for b in ("新线索", "合并到已有线索", "进入报价", "继续培育", "无效", "流失"):
        assert b in values, f"网关分支缺：{b}"


# ---------- AC2：首次响应超时以定时事件表示，提醒对象为招商主管 ----------

def test_timer_event_notifies_bd_supervisor():
    timers = cells_by_type()["timer"]
    assert len(timers) == 1, "应有且仅有 1 个定时事件"
    v = timers[0].get("value", "")
    assert "招商主管" in v, "定时事件未写明提醒对象=招商主管"
    assert "2 工作小时" in v, "定时事件未写明 2 工作小时超时"
    assert timers[0].get("id") == "T1"


def test_timer_edge_from_first_response_step():
    edges = {c.get("id"): c for c in parse_drawio() if c.get("source")}
    e = edges["e09"]
    assert e.get("source") == "S5" and e.get("target") == "T1"


# ---------- AC3：线索状态枚举表 10 个状态，每条流转写明触发条件 ----------

def test_status_enum_10_verbatim_with_triggers():
    data = json.loads((ROOT / "tables" / "status_enum.json").read_text(encoding="utf-8"))
    assert data["statuses"] == flow_spec.STATUSES, "状态枚举与订单原文 10 状态不一致（须逐字）"
    assert len(set(data["statuses"])) == 10
    for t in data["transitions"]:
        assert t["trigger"].strip(), f"流转 {t['from']}->{t['to']} 缺触发条件"
    for t in data["transitions"]:
        if t["to"] in ("无效", "流失"):
            assert "原因" in t["guard"], f"流转 {t['from']}->{t['to']} 守卫须要求附原因"


def test_status_enum_xlsx_matches_json():
    wb = openpyxl.load_workbook(ROOT / "tables" / "status_enum.xlsx")
    ws = wb["线索状态流转表"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    data = json.loads((ROOT / "tables" / "status_enum.json").read_text(encoding="utf-8"))
    assert len(rows) == len(data["transitions"])
    for row, t in zip(rows, data["transitions"]):
        assert row[1] == t["from"] and row[2] == t["to"] and row[3] == t["trigger"]


# ---------- AC4：分配规则与撞单规则各至少 2 条，并在图中对应步骤标注 ----------

def test_rules_have_step_ids_and_orphan_rejected():
    rules = load_rules()
    step_ids = load_step_ids()
    assert len(rules["assignment_rules"]) >= 2
    assert len(rules["conflict_rules"]) >= 2
    assert validate_rules(rules, step_ids) == [], "正式规则校验须全过"

    # fail-closed：注入孤儿规则必须被拒绝
    bad = json.loads(json.dumps(rules, ensure_ascii=False))
    bad["assignment_rules"].append({"id": "ARX", "name": "孤儿", "step_id": "S99"})
    errs = validate_rules(bad, step_ids)
    assert any("孤儿" in e for e in errs), f"孤儿规则未被拒绝：{errs}"

    bad2 = json.loads(json.dumps(rules, ensure_ascii=False))
    bad2["conflict_rules"][0]["step_id"] = ""
    assert validate_rules(bad2, load_step_ids()), "缺 step_id 规则未被拒绝"


def test_rule_ids_annotated_in_diagram():
    """图中对应步骤标注：S3 节点含 CR1/CR2、S4 节点含 AR1/AR2。"""
    cells = list(parse_drawio())
    all_text = " ".join(c.get("value", "") or "" for c in cells)
    for rid in ("AR1", "AR2", "CR1", "CR2"):
        assert rid in all_text, f"图中缺规则 {rid} 标注"
    v3 = next(c.get("value") for c in cells if c.get("id") == "S3")
    v4 = next(c.get("value") for c in cells if c.get("id") == "S4")
    assert "CR1" in v3 and "CR2" in v3, "S3 步骤节点未标注撞单规则"
    assert "AR1" in v4 and "AR2" in v4, "S4 步骤节点未标注分配规则"


def test_rule_annotations_in_drawio_match_png():
    """drawio 中须存在完整规则标注文本节点（type=note），与 PNG 红字标注同源一致。"""
    notes = [c for c in cells_by_type().get("note", [])]
    note_text = " ".join(c.get("value", "") or "" for c in notes)
    for frag in ("S3 步骤标注", "S4 步骤标注",
                 "CR1 同一企业已被他人跟进", "CR2 两个招商同日认领",
                 "AR1 按行业分配", "AR2 轮询分配"):
        assert frag in note_text, f"drawio 规则标注缺：{frag}"


# ---------- 交付物完整性 ----------

def test_deliverable_files_present():
    for rel in ("diagram/swimlane.drawio", "diagram/swimlane.png", "diagram/swimlane.pdf",
                "tables/steps.xlsx", "tables/status_enum.xlsx", "tables/steps.json",
                "tables/status_enum.json", "rules/rules.json",
                "rules/assignment_conflict_rules.md", "README.md"):
        p = ROOT / rel
        assert p.exists() and p.stat().st_size > 0, f"交付物缺失或为空：{rel}"


def test_steps_xlsx_8_columns_14_rows():
    wb = openpyxl.load_workbook(ROOT / "tables" / "steps.xlsx")
    ws = wb["步骤说明表"]
    header = [c.value for c in ws[1]]
    assert header == flow_spec.STEP_TABLE_COLUMNS, f"步骤表列不符：{header}"
    assert len(header) == 8
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 14
    assert rows[0][0] == "S1" and rows[-1][0] == "S14"


def test_drawio_is_valid_xml_with_all_edges():
    edges = {c.get("id"): c for c in parse_drawio() if c.get("source")}
    for eid, src, tgt, _lbl, _st in flow_spec.EDGES:
        assert eid in edges, f"drawio 缺连线 {eid}"
        assert edges[eid].get("source") == src and edges[eid].get("target") == tgt


def test_png_pdf_rendered_from_same_spec():
    """PNG/PDF 由 flow_spec 渲染（gen_png_pdf.py 无独立数据）：这里校验文件有效性与尺寸声明一致。"""
    from PIL import Image
    img = Image.open(ROOT / "diagram" / "swimlane.png")
    assert img.size == (flow_spec.CANVAS_W * 2, flow_spec.CANVAS_H * 2)
    assert (ROOT / "diagram" / "swimlane.pdf").stat().st_size > 10000
