# 招商接待与参观流程泳道图（线索分配、带看到跟进）

商务会员空间平台「招商接待与参观流程」业务蓝图交付包。全部内容为虚构流程设计，不含任何真实个人或企业信息。

## 交付物清单

| 文件 | 说明 |
|---|---|
| `diagram/swimlane.drawio` | 泳道图源文件（draw.io / app.diagrams.net 可直接打开编辑） |
| `diagram/swimlane.png` | 泳道图 PNG（6000×2160，144dpi 渲染） |
| `diagram/swimlane.pdf` | 泳道图 PDF |
| `tables/steps.xlsx` | 步骤说明表（8 列 × 14 步骤） |
| `tables/status_enum.xlsx` | 线索状态枚举表（10 状态 + 11 条流转，含触发条件/角色/守卫） |
| `tables/steps.json`、`tables/status_enum.json`、`rules/rules.json` | 结构化数据旁车（供程序化校验） |
| `rules/assignment_conflict_rules.md` | 分配与撞单规则说明（含规则→步骤对应关系） |
| `tests/test_verify.py`、`tests/checker.py` | 验收校验测试（机制级断言） |

## 设计要点（对照验收标准）

1. **5 条岗位泳道**（逐字）：访客或潜在客户、会员空间平台、招商、招商主管、前台；**14 个步骤**（S1–S14）；**两个排他网关**：G1 查重（新线索 / 合并到已有线索）、G2 去向（进入报价 / 继续培育 / 无效 / 流失）。
2. **定时事件 T_first_response**：首次响应超时（2 工作小时）→ 提醒对象为招商主管；挂接在 S5 首次响应步骤。
3. **线索状态枚举 10 状态**（逐字）：新线索、已分配、已联系、已预约、已参观、跟进中、进入报价、培育中、无效、流失；每条流转写明触发条件，→无效 / →流失 守卫强制附原因。
4. **分配规则 ≥2**：AR1 按行业分配（行业→招商负责池，负载最低优先）、AR2 轮询分配（next_owner_index 顺序）；**撞单规则 ≥2**：CR1 同一企业已被他人跟进→招商主管裁定归属并留痕、CR2 两个招商同日认领→招商主管仲裁并留痕。规则 ID 标注在图中 S4 / S3 步骤节点，完整文本见泳道内红字标注框与规则说明文件。每条规则带 `step_id`，孤儿规则在校验中 fail-closed 拒绝。

## 运行与测试方法

环境：Python 3.11+，依赖 `openpyxl`、`pillow`、`pytest`。

```bash
# 重新生成全部交付物（单一数据源 flow_spec.py）
python gen_drawio.py
python gen_png_pdf.py
python gen_tables.py

# 运行验收校验（解析真实产物文件，全断言）
pytest -v
```

## 与依赖工单的对接点（S1-INT 调研与访谈工具，接口桩/mock 先行）

- AR1 的「行业→招商负责池」映射与 AR2 的轮询索引 `next_owner_index` 预留为 S1-INT 调研产出后的可配置参数。
- 若核心团队提供访谈纪要或 SOP 卡片，以其为准修订图与说明，并在修订处标注修订来源。
- 报价审批子流程（图中 S11）为外部子流程引用，本单不展开其内部步骤。

## 校验说明

`pytest` 的全部断言基于对**真实交付文件**的解析（drawio XML 计数、xlsx 行列核对、JSON 规则校验），不依赖生成过程的内存状态；孤儿规则注入测试验证 fail-closed 行为。验证记录（命令 + 原始输出 + 环境版本）见交付正文。
