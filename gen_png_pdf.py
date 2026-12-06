# -*- coding: utf-8 -*-
"""gen_png_pdf.py — 从 flow_spec 几何渲染 diagram/swimlane.png 与 swimlane.pdf（与 drawio 同一数据源）。"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import flow_spec as fs

ROOT = Path(__file__).parent
SCALE = 2
FONT_PATHS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyh.ttf", "C:/Windows/Fonts/simhei.ttf"]

def font(size):
    for p in FONT_PATHS:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    raise RuntimeError("no CJK font found")

def wrap(text, n):
    return [text[i:i + n] for i in range(0, len(text), n)]

def anchor(node, side):
    x, y, w, h = node["x"], node["y"], node["w"], node["h"]
    cx, cy = x + w / 2, y + h / 2
    return {"l": (x, cy), "r": (x + w, cy), "t": (cx, y), "b": (cx, y + h)}[side]

ROUTING = {  # eid -> (src_side, tgt_side, waypoints)
    "e01": ("r", "l", []),
    "e02": ("r", "l", [(470, 135), (470, 280)]),
    "e03": ("r", "l", []),
    "e04": ("r", "l", []),
    "e05": ("r", "l", []),
    "e06": ("r", "l", []),
    "e07": ("r", "l", [(1250, 345), (1250, 475)]),
    "e08": ("b", "t", []),
    "e09": ("r", "l", [(1665, 500), (1665, 830)]),
    "e10": ("r", "r", [(1650, 585), (1650, 960)]),
    "e11": ("r", "l", [(1690, 940), (1690, 505)]),
    "e12": ("r", "l", []),
    "e13": ("r", "l", []),
    "e14": ("r", "l", []),
    "e15": ("r", "l", []),
    "e16": ("r", "l", [(2515, 490), (2515, 550)]),
    "e17": ("l", "b", [(2380, 555)]),
    "e18": ("b", "l", [(2465, 635)]),
    "e19": ("b", "l", [(2455, 720)]),
    "e20": ("r", "l", []),
    "e21": ("r", "l", []),
    "e22": ("r", "l", []),
}

ANCHOR_OVERRIDE = {
    "e04": ((795, 255), (860, 250)),   # G1 -> S3（上分支）
    "e05": ((795, 305), (860, 345)),   # G1 -> S4（下分支）
    "e09": ((1620, 500), (1900, 830)),  # S5 -> T1
    "e10": ((1620, 585), (1620, 960)),  # S6 -> S7 右侧绕行
    "e11": ((1620, 940), (1680, 505)),  # S7 -> S8 右侧绕行
    "e15": ((2490, 465), (2540, 465)),
    "e20": ((2760, 465), (2820, 570)),
    "e21": ((2760, 635), (2820, 600)),
    "e22": ((2760, 720), (2820, 620)),
}

LABEL_POS = {
    "e02": (470, 200), "e04": (795, 220), "e05": (795, 340),
    "e07": (1250, 410), "e09": (1665, 660), "e10": (1650, 770),
    "e11": (1690, 730), "e15": (2515, 440), "e16": (2515, 520),
    "e17": (2450, 555), "e18": (2465, 600), "e19": (2455, 700),
}

def main():
    W, H = fs.CANVAS_W * SCALE, fs.CANVAS_H * SCALE
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f_title = font(24 * SCALE)
    f_lane = font(18 * SCALE)
    f_node = font(15 * SCALE)
    f_note = font(13 * SCALE)
    f_lbl = font(13 * SCALE)
    f_rule = font(14 * SCALE)

    def S(v):
        return int(v * SCALE)

    # 标题栏
    d.rectangle([0, 0, W, S(50)], fill="#333F50")
    d.text((W // 2, S(25)), fs.TITLE, font=f_title, fill="white", anchor="mm")

    # 泳道条带
    for i, lane in enumerate(fs.LANES):
        y1, y2 = S(lane["y"]), S(lane["y"] + lane["h"])
        fill = "#FAFAFA" if i % 2 else "#F0F4F8"
        d.rectangle([0, y1, W, y2], fill=fill, outline="#8C9BAA", width=2)
        d.rectangle([0, y1, S(fs.LANE_W), y2], fill="#E2E8F0", outline="#8C9BAA", width=2)
        d.text((S(fs.LANE_W // 2), (y1 + y2) // 2), "\n".join(lane["name"]),
               font=f_lane, fill="#1F2A38", anchor="mm")

    nodes = {}

    def put(n, kind):
        nodes[n["id"]] = n
        x1, y1, x2, y2 = S(n["x"]), S(n["y"]), S(n["x"] + n["w"]), S(n["y"] + n["h"])
        colors = {"step": ("#DAE8FC", "#6C8EBF", "#1B3A5C"),
                  "xor": ("#FFE6CC", "#D79B00", "#7A4A00"),
                  "timer": ("#FFF2CC", "#D6B656", "#6B5200"),
                  "start": ("#D5E8D4", "#82B366", "#204020"),
                  "end": ("#F8CECC", "#B85450", "#601010")}
        fill, stroke, tcol = colors[kind]
        if kind == "xor":
            d.polygon([(S(n["x"] + n["w"] / 2), y1), (x2, S(n["y"] + n["h"] / 2)),
                       (S(n["x"] + n["w"] / 2), y2), (x1, S(n["y"] + n["h"] / 2))],
                      fill=fill, outline=stroke, width=2)
            d.text(((x1 + x2) // 2, (y1 + y2) // 2), n["id"].replace("G", "G\n"), font=f_node,
                   fill=tcol, anchor="mm", spacing=0, align="center")
        elif kind == "start":
            d.ellipse([x1, y1, x2, y2], fill=fill, outline=stroke, width=2)
            d.text(((x1 + x2) // 2, (y1 + y2) // 2), "开始", font=f_note, fill=tcol, anchor="mm")
        elif kind == "end":
            d.ellipse([x1, y1, x2, y2], fill=fill, outline=stroke, width=2)
            d.text(((x1 + x2) // 2, (y1 + y2) // 2), "\n".join(wrap(n["name"], 8)), font=f_note,
                   fill=tcol, anchor="mm")
        elif kind == "timer":
            d.rounded_rectangle([x1, y1, x2, y2], radius=S(40), fill=fill, outline=stroke, width=2)
            yy = (y1 + y2) // 2 - int(15 * SCALE)
            for ln in [n["name"]] + wrap(n["note"], 16):
                d.text(((x1 + x2) // 2, yy), ln, font=f_note, fill=tcol, anchor="mm")
                yy += int(17 * SCALE)
        else:  # step
            d.rounded_rectangle([x1, y1, x2, y2], radius=S(10), fill=fill, outline=stroke, width=2)
            d.text(((x1 + x2) // 2, y1 + S(12)), n["name"], font=f_node, fill=tcol, anchor="mm")
            yy = y1 + S(26)
            for ln in wrap(n["note"], max(10, n["w"] // 15)):
                d.text(((x1 + x2) // 2, yy), ln, font=f_note, fill="#2B3A4A", anchor="mm")
                yy += int(16 * SCALE)

    for n in fs.STEPS: put(n, "step")
    for n in fs.GATEWAYS: put(n, "xor")
    for n in fs.TIMERS: put(n, "timer")
    put(fs.START, "start")
    for n in fs.ENDS: put(n, "end")

    # 连线
    def edge_label(pos, text):
        if not text:
            return
        tw = d.textlength(text, font=f_lbl)
        d.rectangle([S(pos[0]) - tw / 2 - S(4), S(pos[1]) - 11 * SCALE,
                     S(pos[0]) + tw / 2 + S(4), S(pos[1]) + 11 * SCALE], fill="white")
        d.text((S(pos[0]), S(pos[1])), text, font=f_lbl, fill="#333333", anchor="mm")

    for eid, src, tgt, lbl, style in fs.EDGES:
        a, b, wps = ROUTING[eid]
        if eid in ANCHOR_OVERRIDE:
            p0, p1 = ANCHOR_OVERRIDE[eid]
        else:
            p0, p1 = anchor(nodes[src], a), anchor(nodes[tgt], b)
        pts = [p0] + wps + [p1]
        color = "#999999" if style == "dashed" else "#5A6B7B"
        sp = [(S(px), S(py)) for px, py in pts]
        for i in range(len(sp) - 1):
            d.line([sp[i], sp[i + 1]], fill=color, width=max(2, SCALE - 1), joint="curve")
        x1p, y1p = sp[-2]; x2p, y2p = sp[-1]
        ang = math.atan2(y2p - y1p, x2p - x1p)
        L = 12 * SCALE
        pA = (x2p - L * math.cos(ang - math.radians(25)), y2p - L * math.sin(ang - math.radians(25)))
        pB = (x2p - L * math.cos(ang + math.radians(25)), y2p - L * math.sin(ang + math.radians(25)))
        d.polygon([(x2p, y2p), pA, pB], fill=color)
        if eid in LABEL_POS:
            edge_label(LABEL_POS[eid], lbl)

    # 规则标注框（红字，从 flow_spec.ANNOTATIONS 读取，与 drawio 同源）
    for a in fs.ANNOTATIONS:
        for i, ln in enumerate(a["lines"]):
            d.text((S(a["x"] + 6), S(a["y"] + 18 + i * 24)), ln,
                   font=f_rule if i == 0 else f_note, fill="#B03030", anchor="lm")

    png_path = ROOT / "diagram" / "swimlane.png"
    pdf_path = ROOT / "diagram" / "swimlane.pdf"
    img.save(png_path, "PNG")
    img.save(pdf_path, "PDF", resolution=144.0)
    print(f"written {png_path} ({png_path.stat().st_size} bytes)")
    print(f"written {pdf_path} ({pdf_path.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
