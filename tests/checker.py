# -*- coding: utf-8 -*-
"""checker.py — 规则→步骤引用校验（fail-closed：孤儿规则直接拒绝）。"""
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent

def load_rules():
    return json.loads((ROOT / "rules" / "rules.json").read_text(encoding="utf-8"))

def load_step_ids():
    return {s["id"] for s in json.loads((ROOT / "tables" / "steps.json").read_text(encoding="utf-8"))["steps"]}

def validate_rules(rules, step_ids):
    """校验分配/撞单规则：各至少 2 条、每条带 step_id、step_id 必须存在。
    返回错误列表；非空即 fail-closed 拒绝。"""
    errors = []
    for kind, key in (("分配规则", "assignment_rules"), ("撞单规则", "conflict_rules")):
        rules_of_kind = rules.get(key, [])
        if len(rules_of_kind) < 2:
            errors.append(f"{kind}数量不足：{len(rules_of_kind)} < 2")
        for r in rules_of_kind:
            sid = r.get("step_id")
            if not sid:
                errors.append(f"{kind} {r.get('id', '?')} 缺少 step_id")
            elif sid not in step_ids:
                errors.append(f"{kind} {r['id']} 的 step_id={sid} 不存在于步骤清单（孤儿规则）")
    return errors
