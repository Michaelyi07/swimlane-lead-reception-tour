# -*- coding: utf-8 -*-
"""gen_drawio.py — 从 flow_spec 生成 diagram/swimlane.drawio（draw.io 可直接打开编辑）。"""
import html
import xml.etree.ElementTree as ET
from pathlib import Path
import flow_spec as fs

ROOT = Path(__file__).parent

def esc(s):
    return html.escape(s, quote=True)

def cell(cid, value, style, x, y, w, h, parent="1", vertex=True, edge_src=None, edge_tgt=None, waypoints=None):
    c = ET.Element("mxCell", {"id": cid, "value": value, "style": style, "parent": parent})
    if vertex:
        ET.SubElement(c, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})
    else:
        g = ET.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})
        if edge_src:
            c.set("source", edge_src)
        if edge_tgt:
            c.set("target", edge_tgt)
        if waypoints:
            a = ET.SubElement(g, "Array", {"as": "points"})
            for p in waypoints:
                ET.SubElement(a, "mxPoint", {"x": str(p[0]), "y": str(p[1])})
    return c

def build():
    mxfile = ET.Element("mxfile", {"host": "app.diagrams.net", "modified": "2026-12-06T00:00:00.000Z", "agent": "flow_spec", "version": "24.0.0"})
    diagram = ET.SubElement(mxfile, "diagram", {"id": "reception-swimlane", "name": fs.TITLE})
    model = ET.SubElement(diagram, "mxGraphModel", {"dx": "1400", "dy": "900", "grid": "0", "page": "1",
                                                    "pageWidth": str(fs.CANVAS_W), "pageHeight": str(fs.CANVAS_H)})
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    # 标题栏
    root.append(cell("title", fs.TITLE,
                     "text;html=1;align=center;verticalAlign=middle;fontSize=20;fontStyle=1;type=title;",
                     0, 0, fs.CANVAS_W, 50))

    # 泳道（横向条带，左侧标题栏）
    for lane in fs.LANES:
        root.append(cell(lane["id"], lane["name"],
                         f"swimlane;horizontal=0;rounded=0;whiteSpace=wrap;html=1;fontSize=16;fontStyle=1;fillColor=#F5F5F5;type=lane;",
                         0, lane["y"], fs.CANVAS_W, lane["h"]))

    lane_y = {l["id"]: l["y"] for l in fs.LANES}

    def node_style(t):
        return {
            "step":   "rounded=1;whiteSpace=wrap;html=1;fontSize=14;fillColor=#DAE8FC;strokeColor=#6C8EBF;type=step;",
            "xor":    "rhombus;whiteSpace=wrap;html=1;fontSize=13;fillColor=#FFE6CC;strokeColor=#D79B00;type=xor;",
            "timer":  "ellipse;whiteSpace=wrap;html=1;fontSize=13;fillColor=#FFF2CC;strokeColor=#D6B656;type=timer;",
            "start":  "ellipse;whiteSpace=wrap;html=1;fontSize=13;fillColor=#D5E8D4;strokeColor=#82B366;type=start;",
            "end":    "ellipse;whiteSpace=wrap;html=1;fontSize=13;fillColor=#F8CECC;strokeColor=#B85450;type=end;",
        }[t]

    for n in fs.STEPS:
        val = f'<b>{esc(n["name"])}</b><br/>{esc(n["note"])}'
        root.append(cell(n["id"], val, node_style("step"), n["x"], n["y"], n["w"], n["h"]))

    for g in fs.GATEWAYS:
        val = f'<b>{esc(g["name"])}</b><br/>{"、".join(esc(b) for b in g["branches"])}'
        root.append(cell(g["id"], val, node_style("xor"), g["x"], g["y"], g["w"], g["h"]))

    for t in fs.TIMERS:
        val = f'<b>{esc(t["name"])}</b><br/>{esc(t["note"])}'
        root.append(cell(t["id"], val, node_style("timer"), t["x"], t["y"], t["w"], t["h"]))

    root.append(cell(fs.START["id"], esc(fs.START["name"]), node_style("start"),
                     fs.START["x"], fs.START["y"], fs.START["w"], fs.START["h"]))

    for e in fs.ENDS:
        root.append(cell(e["id"], esc(e["name"]), node_style("end"), e["x"], e["y"], e["w"], e["h"]))

    # 规则标注框（红字文本，与 PNG 渲染同源）
    for a in fs.ANNOTATIONS:
        val = "<br/>".join(f'<b>{esc(a["lines"][0])}</b>' if i == 0 else esc(ln)
                           for i, ln in enumerate(a["lines"]))
        root.append(cell(a["id"], val,
                         "text;html=1;align=left;verticalAlign=middle;fontSize=13;fontColor=#B03030;type=note;",
                         a["x"], a["y"], a["w"], a["h"]))

    # 连线（正交路由；复杂绕行边给出 waypoints）
    WAYPOINTS = {
        "e02": [(470, 135), (470, 280)],
        "e07": [(1250, 345), (1250, 475)],
        "e09": [(1665, 500), (1665, 830)],
        "e10": [(1650, 585), (1650, 960)],
        "e11": [(1690, 940), (1690, 505)],
        "e16": [(2515, 490), (2515, 550)],
        "e17": [(2380, 555)],
        "e18": [(2465, 635)],
        "e19": [(2455, 720)],
    }
    for eid, src, tgt, lbl, style in fs.EDGES:
        st = "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=12;type=edge;"
        if style == "dashed":
            st += "dashed=1;strokeColor=#999999;"
        root.append(cell(eid, esc(lbl), st, 0, 0, 0, 0, vertex=False,
                         edge_src=src, edge_tgt=tgt, waypoints=WAYPOINTS.get(eid, [])))

    ET.indent(mxfile, space="  ")
    out = ROOT / "diagram" / "swimlane.drawio"
    out.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(mxfile, encoding="unicode").encode("utf-8"))
    print(f"written {out} ({out.stat().st_size} bytes)")

if __name__ == "__main__":
    build()
