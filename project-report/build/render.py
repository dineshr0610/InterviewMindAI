"""Render the report's diagrams from small JSON specs (no external graph tools needed).

Usage: python render.py [spec.json ...]      (default: every diagrams/*.json)  -> ../assets/<id>.png

Spec types
  flow    : {"id","type":"flow","title"?,"rows":[[node,...],...],"edges":[[src,dst,label?,style?],...],"groups"?}
            node = {"id","text","shape"?: box|round|decision|terminal|db|actor|doc|cloud|io, "x"?: 0..1, "w"?: units}
            edge style: "solid" (default) | "dashed" | "thick";  optional 5th item "left"/"right" forces a side route
            groups = [{"label","members":[ids],"color"?}]
  sequence: {"id","type":"sequence","participants":[{"id","label","kind"?:"actor"|"box"|"db"}],
             "messages":[{"from","to","text","dashed"?:bool}] | {"note":"text","over":[ids]} | {"section":"text"}}
  er      : {"id","type":"er","rows":[[entity_id,...]],"entities":{id:{"title","fields":[...]}},
             "relations":[[a,b,label]]}
  usecase : {"id","type":"usecase","system":"name","actors":[{"id","label","side":"left"|"right"}],
             "cases":[{"id","text"}],"links":[[actor,case]],"extra"?:[[case,case,"<<include>>"]]}
"""
from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
FONT = "DejaVu Sans"
FS = 8.6
LINE = 0.245          # text line height (units)
UNIT_W = 0.118        # average width of one character (units)
K = 0.62              # inches per layout unit (fixed, so text and boxes keep their proportions)
INK = "#1f2933"
EDGE = "#334e68"
FILL = {"box": "#e8f1fb", "round": "#e8f1fb", "decision": "#fff4d6", "terminal": "#dff3e4", "db": "#efe7fb",
        "actor": "#ffffff", "doc": "#fdf0e6", "cloud": "#e9f7f7", "io": "#f2f2f2"}
GROUP_COLORS = ["#4c78a8", "#59a14f", "#e15759", "#b07aa1", "#f28e2b", "#76b7b2", "#9c755f"]
plt.rcParams.update({"font.family": FONT, "font.size": FS})


def wrap(text: str, width_units: float) -> list[str]:
    chars = max(6, int(width_units / UNIT_W))
    lines = []
    for para in str(text).split("\n"):
        lines += textwrap.wrap(para, chars) or [""]
    return lines


def save(fig, spec):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{spec['id']}.png"
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.06, facecolor="white")
    plt.close(fig)
    return path


# ============================================================================== flow / block diagrams

def node_size(n):
    shape = n.get("shape", "box")
    w = float(n.get("w") or (2.3 if shape != "decision" else 2.5))
    inner = w * (0.62 if shape == "decision" else 0.9)
    lines = wrap(n["text"], inner)
    h = max(0.52, LINE * len(lines) + 0.3)
    if shape == "decision":
        h = max(0.9, h * 1.65)
    if shape == "actor":
        h = 0.95 + LINE * len(lines)
    if shape == "db":
        h += 0.18
    return w, h, lines


def draw_node(ax, n, x, y, w, h, lines):
    shape = n.get("shape", "box")
    fc = n.get("fill") or FILL.get(shape, "#e8f1fb")
    kw = dict(facecolor=fc, edgecolor=EDGE, linewidth=1.0, zorder=3)
    if shape in ("box", "io"):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.04", **kw))
    elif shape in ("round", "cloud"):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.18", **kw))
    elif shape == "terminal":
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}", **kw))
    elif shape == "decision":
        ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)], closed=True, **kw))
    elif shape == "doc":
        ax.add_patch(Polygon([(x - w / 2, y + h / 2), (x + w / 2, y + h / 2), (x + w / 2, y - h / 2 + 0.08),
                              (x, y - h / 2 - 0.04), (x - w / 2, y - h / 2 + 0.08)], closed=True, **kw))
    elif shape == "db":
        e = 0.16
        ax.add_patch(Rectangle((x - w / 2, y - h / 2 + e / 2), w, h - e, **kw))
        ax.add_patch(Ellipse((x, y + h / 2 - e / 2), w, e, **kw))
        ax.add_patch(Ellipse((x, y - h / 2 + e / 2), w, e, facecolor=fc, edgecolor=EDGE, linewidth=1.0, zorder=2))
        ax.plot([x - w / 2, x - w / 2], [y - h / 2 + e / 2, y + h / 2 - e / 2], color=EDGE, lw=1.0, zorder=4)
        ax.plot([x + w / 2, x + w / 2], [y - h / 2 + e / 2, y + h / 2 - e / 2], color=EDGE, lw=1.0, zorder=4)
    elif shape == "actor":
        top = y + h / 2
        ax.add_patch(plt.Circle((x, top - 0.12), 0.1, facecolor="white", edgecolor=EDGE, lw=1.1, zorder=3))
        ax.plot([x, x], [top - 0.22, top - 0.55], color=EDGE, lw=1.1, zorder=3)
        ax.plot([x - 0.2, x + 0.2], [top - 0.32, top - 0.32], color=EDGE, lw=1.1, zorder=3)
        ax.plot([x, x - 0.16], [top - 0.55, top - 0.8], color=EDGE, lw=1.1, zorder=3)
        ax.plot([x, x + 0.16], [top - 0.55, top - 0.8], color=EDGE, lw=1.1, zorder=3)
        ty = top - 0.92 - LINE / 2
        for i, line in enumerate(lines):
            ax.text(x, ty - i * LINE, line, ha="center", va="center", color=INK, zorder=5)
        return
    ty = y + (len(lines) - 1) * LINE / 2
    for i, line in enumerate(lines):
        weight = "bold" if (i == 0 and n.get("bold_first")) else "normal"
        ax.text(x, ty - i * LINE, line, ha="center", va="center", color=INK, zorder=5, fontweight=weight)


def layout_flow(spec):
    rows = spec["rows"]
    width = float(spec.get("width", 10.0))
    pos, size = {}, {}
    y = 0.0
    row_of = {}
    gap = float(spec.get("row_gap", 0.55))
    for r, row in enumerate(rows):
        sizes = [node_size(n) for n in row]
        h_row = max(s[1] for s in sizes)
        hgap = float(spec.get("col_gap", 0.75))
        total = sum(s[0] for s in sizes) + hgap * (len(row) - 1)
        cursor = width / 2 - total / 2
        for i, (n, s) in enumerate(zip(row, sizes)):
            if "x" in n:
                x = n["x"] * width
            else:
                x = cursor + s[0] / 2
            cursor += s[0] + hgap
            pos[n["id"]] = (x, y - h_row / 2)
            size[n["id"]] = s
            row_of[n["id"]] = r
        y -= h_row + gap
    return pos, size, row_of, width


def anchor(pos, size, nid, side):
    x, y = pos[nid]
    w, h, _ = size[nid]
    return {"top": (x, y + h / 2), "bottom": (x, y - h / 2), "left": (x - w / 2, y), "right": (x + w / 2, y)}[side]


def arrow(ax, pts, style="solid", label=None, label_at=None):
    ls = "--" if style == "dashed" else "-"
    lw = 1.6 if style == "thick" else 1.0
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=EDGE, lw=lw, ls=ls, zorder=2, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=10, color=EDGE, lw=lw,
                                 linestyle=ls, zorder=2, shrinkA=0, shrinkB=0))
    if label:
        lx, ly = label_at or ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
        ax.text(lx, ly, label, ha="center", va="center", fontsize=FS - 1.2, color="#102a43", zorder=6,
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none"))


def draw_flow(spec):
    pos, size, row_of, width = layout_flow(spec)
    nodes = {n["id"]: n for row in spec["rows"] for n in row}
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    minx = min(x - size[i][0] / 2 for i, (x, _) in pos.items())
    maxx = max(x + size[i][0] / 2 for i, (x, _) in pos.items())
    miny = min(y - size[i][1] / 2 for i, (_, y) in pos.items())
    maxy = max(y + size[i][1] / 2 for i, (_, y) in pos.items())
    margin_l, margin_r = minx - 0.55, maxx + 0.55
    span_x = (margin_r + 0.6) - (margin_l - 0.6)
    span_y = (maxy + 0.6) - (miny - 0.6)
    fig, ax = plt.subplots(figsize=(span_x * K, span_y * K))
    ax.set_xlim(margin_l - 0.6, margin_r + 0.6)
    ax.set_ylim(miny - 0.6, maxy + 0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    # groups
    for gi, g in enumerate(spec.get("groups", [])):
        mem = [m for m in g["members"] if m in pos]
        if not mem:
            continue
        gx0 = min(pos[m][0] - size[m][0] / 2 for m in mem) - 0.22
        gx1 = max(pos[m][0] + size[m][0] / 2 for m in mem) + 0.22
        gy0 = min(pos[m][1] - size[m][1] / 2 for m in mem) - 0.2
        gy1 = max(pos[m][1] + size[m][1] / 2 for m in mem) + 0.38
        col = g.get("color") or GROUP_COLORS[gi % len(GROUP_COLORS)]
        ax.add_patch(FancyBboxPatch((gx0, gy0), gx1 - gx0, gy1 - gy0, boxstyle="round,pad=0,rounding_size=0.1",
                                    facecolor=col, alpha=0.06, edgecolor=col, lw=1.1, ls="--", zorder=0))
        ax.text(gx0 + 0.1, gy1 - 0.17, g["label"], ha="left", va="center", fontsize=FS - 0.4, fontweight="bold",
                color=col, zorder=1)
    for nid, n in nodes.items():
        x, y = pos[nid]
        w, h, lines = size[nid]
        draw_node(ax, n, x, y, w, h, lines)
    # several edges leaving the bottom (or entering the top) of one node get distinct anchor points
    down = [e for e in spec.get("edges", []) if row_of[e[1]] > row_of[e[0]] and not (len(e) > 4 and e[4])]
    out_slots, in_slots = {}, {}
    for e in down:
        out_slots.setdefault(e[0], []).append(e[1])
        in_slots.setdefault(e[1], []).append(e[0])
    for d in (out_slots, in_slots):
        for k in d:
            d[k].sort(key=lambda other: pos[other][0])

    def slot_x(node, other, slots):
        lst = slots.get(node, [])
        if len(lst) <= 1:
            return pos[node][0]
        w = size[node][0] * (0.5 if nodes[node].get("shape") == "decision" else 0.7)
        i = lst.index(other)
        return pos[node][0] - w / 2 + w * i / (len(lst) - 1)

    side_lanes = {"left": margin_l, "right": margin_r}
    lane_used = {"left": 0, "right": 0}
    for e in spec.get("edges", []):
        src, dst = e[0], e[1]
        label = e[2] if len(e) > 2 else None
        style = e[3] if len(e) > 3 and e[3] else "solid"
        force = e[4] if len(e) > 4 else None
        (sx, sy), (dx, dy) = pos[src], pos[dst]
        rs, rd = row_of[src], row_of[dst]
        if force in ("left", "right") or rd < rs:
            side = force or ("right" if dx >= sx else "left")
            lane = side_lanes[side] + (0.18 * lane_used[side] if side == "right" else -0.18 * lane_used[side])
            lane_used[side] += 1
            a = anchor(pos, size, src, side)
            b = anchor(pos, size, dst, side)
            pts = [a, (lane, a[1]), (lane, b[1]), b]
            arrow(ax, pts, style, label, label_at=(lane, (a[1] + b[1]) / 2))
        elif rd == rs:
            if dx > sx:
                a, b = anchor(pos, size, src, "right"), anchor(pos, size, dst, "left")
            else:
                a, b = anchor(pos, size, src, "left"), anchor(pos, size, dst, "right")
            ly = a[1] + 0.2
            if label and len(label) * UNIT_W * 0.86 > abs(b[0] - a[0]) - 0.1:  # too long for the gap: above both boxes
                ly = max(pos[src][1] + size[src][1] / 2, pos[dst][1] + size[dst][1] / 2) + 0.16
            arrow(ax, [a, b], style, label, label_at=((a[0] + b[0]) / 2, ly) if label else None)
        else:
            a = anchor(pos, size, src, "bottom")
            b = anchor(pos, size, dst, "top")
            if nodes[src].get("shape") != "decision":
                a = (slot_x(src, dst, out_slots), a[1])
            if nodes[dst].get("shape") != "decision":
                b = (slot_x(dst, src, in_slots), b[1])
            if abs(a[0] - b[0]) < 0.05:
                arrow(ax, [a, b], style, label)
            else:
                midy = a[1] - min(0.28, (a[1] - b[1]) / 2)
                pts = [a, (a[0], midy), (b[0], midy), b]
                arrow(ax, pts, style, label, label_at=((a[0] + b[0]) / 2, midy) if label else None)
    return save(fig, spec)


# ============================================================================== sequence diagrams

def draw_sequence(spec):
    parts = spec["participants"]
    n = len(parts)
    col_w = float(spec.get("col_w", 2.0))
    xs = {p["id"]: i * col_w for i, p in enumerate(parts)}
    items = spec["messages"]
    heights = []
    for m in items:
        if "note" in m:
            heights.append(LINE * len(wrap(m["note"], col_w * max(1, len(m.get("over", [])) ) * 0.95)) + 0.35)
        elif "section" in m:
            heights.append(0.45)
        else:
            span = abs(xs[m["to"]] - xs[m["from"]]) or col_w
            heights.append(LINE * len(wrap(m["text"], span * 0.95)) + 0.3)
    total = sum(heights) + 0.6
    head_h = 0.75
    width = (n - 1) * col_w + col_w
    fig, ax = plt.subplots(figsize=((width + 0.4) * K, (total + head_h + 0.6) * K))
    ax.set_xlim(-col_w / 2 - 0.2, (n - 1) * col_w + col_w / 2 + 0.2)
    ax.set_ylim(-total - 0.3, head_h + 0.3)
    ax.set_aspect("equal")
    ax.axis("off")
    for p in parts:
        x = xs[p["id"]]
        lines = wrap(p["label"], col_w * 0.85)
        bh = LINE * len(lines) + 0.22
        kind = p.get("kind", "box")
        fc = {"actor": "#dff3e4", "db": "#efe7fb", "ext": "#e9f7f7"}.get(kind, "#e8f1fb")
        ax.add_patch(FancyBboxPatch((x - col_w * 0.45, head_h - bh), col_w * 0.9, bh,
                                    boxstyle="round,pad=0,rounding_size=0.05", facecolor=fc, edgecolor=EDGE, lw=1.0))
        for i, line in enumerate(lines):
            ax.text(x, head_h - 0.11 - LINE / 2 - i * LINE, line, ha="center", va="center", fontweight="bold",
                    fontsize=FS - 0.3)
        ax.plot([x, x], [head_h - bh, -total], color="#9fb3c8", lw=0.9, ls="--", zorder=0)
    y = -0.1
    num = 0
    for m, h in zip(items, heights):
        if "section" in m:
            ax.plot([-col_w / 2, (n - 1) * col_w + col_w / 2], [y - 0.2, y - 0.2], color="#829ab1", lw=0.8)
            ax.text(-col_w / 2 + 0.05, y - 0.1, m["section"], fontsize=FS - 1, fontweight="bold", color="#486581",
                    va="bottom")
        elif "note" in m:
            ov = m.get("over") or [parts[0]["id"]]
            x0 = min(xs[o] for o in ov) - col_w * 0.45
            x1 = max(xs[o] for o in ov) + col_w * 0.45
            lines = wrap(m["note"], (x1 - x0) * 0.95)
            ax.add_patch(Rectangle((x0, y - h + 0.08), x1 - x0, h - 0.16, facecolor="#fff8db", edgecolor="#d9b44a",
                                   lw=0.8, zorder=3))
            for i, line in enumerate(lines):
                ax.text((x0 + x1) / 2, y - 0.17 - LINE / 2 - i * LINE, line, ha="center", va="center",
                        fontsize=FS - 1, zorder=4)
        else:
            num += 1
            x0, x1 = xs[m["from"]], xs[m["to"]]
            lines = wrap(f"{num}. {m['text']}", (abs(x1 - x0) or col_w) * 0.95)
            ty = y - 0.08
            for i, line in enumerate(lines):
                ax.text((x0 + x1) / 2 if x0 != x1 else x0 + 0.45, ty - i * LINE - LINE / 2, line,
                        ha="center" if x0 != x1 else "left", va="center", fontsize=FS - 1)
            ay = y - h + 0.12
            ls = "--" if m.get("dashed") else "-"
            if x0 == x1:
                loop = [(x0, ay + 0.16), (x0 + 0.35, ay + 0.16), (x0 + 0.35, ay - 0.04)]
                ax.plot([p[0] for p in loop], [p[1] for p in loop], color=EDGE, lw=1.0)
                ax.add_patch(FancyArrowPatch((x0 + 0.35, ay - 0.04), (x0, ay - 0.04), arrowstyle="-|>",
                                             mutation_scale=9, color=EDGE, lw=1.0, shrinkA=0, shrinkB=0))
            else:
                ax.add_patch(FancyArrowPatch((x0, ay), (x1, ay), arrowstyle="-|>", mutation_scale=10, color=EDGE,
                                             lw=1.0, linestyle=ls, shrinkA=0, shrinkB=0))
        y -= h
    return save(fig, spec)


# ============================================================================== ER diagrams

def draw_er(spec):
    ents = spec["entities"]
    col_w = float(spec.get("col_w", 2.6))
    pos, size = {}, {}
    y = 0.0
    for row in spec["rows"]:
        hs = []
        for e in row:
            hs.append(0.36 + LINE * 0.95 * len(ents[e]["fields"]) + 0.12)
        h_row = max(hs)
        n = len(row)
        for i, e in enumerate(row):
            x = (i + 0.5) * col_w if "x" not in ents[e] else ents[e]["x"] * col_w
            pos[e] = (x, y)
            size[e] = (col_w * 0.86, hs[i])
        y -= h_row + 0.55
    maxx = max(p[0] for p in pos.values()) + col_w / 2
    miny = min(pos[e][1] - size[e][1] for e in pos)
    fig, ax = plt.subplots(figsize=((maxx + 0.2) * K, (-miny + 0.4) * K))
    ax.set_xlim(-0.1, maxx + 0.1)
    ax.set_ylim(miny - 0.2, 0.2)
    ax.set_aspect("equal")
    ax.axis("off")
    for a, b, label in spec.get("relations", []):
        (ax0, ay0), (bx0, by0) = pos[a], pos[b]
        ca = (ax0, ay0 - size[a][1] / 2)
        cb = (bx0, by0 - size[b][1] / 2)
        ax.plot([ca[0], cb[0]], [ca[1], cb[1]], color="#829ab1", lw=1.0, zorder=0)
        ax.text((ca[0] + cb[0]) / 2, (ca[1] + cb[1]) / 2, label, fontsize=FS - 1.6, ha="center", va="center",
                color="#243b53", bbox=dict(boxstyle="round,pad=0.1", facecolor="white", edgecolor="none"), zorder=1)
    for e, (x, y0) in pos.items():
        w, h = size[e]
        ax.add_patch(Rectangle((x - w / 2, y0 - h), w, h, facecolor="white", edgecolor=EDGE, lw=1.0, zorder=2))
        ax.add_patch(Rectangle((x - w / 2, y0 - 0.36), w, 0.36, facecolor="#d9e8f6", edgecolor=EDGE, lw=1.0, zorder=3))
        ax.text(x, y0 - 0.18, ents[e]["title"], ha="center", va="center", fontweight="bold", fontsize=FS - 0.4, zorder=4)
        for i, f in enumerate(ents[e]["fields"]):
            weight = "bold" if f.startswith("PK") else "normal"
            color = "#7c2d12" if f.startswith("FK") else INK
            ax.text(x - w / 2 + 0.08, y0 - 0.36 - 0.12 - (i + 0.5) * LINE * 0.95, f, ha="left", va="center",
                    fontsize=FS - 1.6, fontweight=weight, color=color, zorder=4)
    return save(fig, spec)


# ============================================================================== use-case diagrams

def draw_usecase(spec):
    cases = spec["cases"]
    n = len(cases)
    cols = 2 if n > 6 else 1
    per_col = -(-n // cols)
    cw, ch = 2.7, 0.62
    sys_x0 = 2.2
    sys_w = cols * (cw + 0.5) + 0.4
    pos = {}
    for i, c in enumerate(cases):
        col, row = divmod(i, per_col)
        pos[c["id"]] = (sys_x0 + 0.45 + cw / 2 + col * (cw + 0.5), -0.75 - row * (ch + 0.32))
    sys_h = per_col * (ch + 0.32) + 0.75
    width = sys_x0 + sys_w + 2.2
    fig, ax = plt.subplots(figsize=(width * K, (sys_h + 0.5) * K))
    ax.set_xlim(0, width)
    ax.set_ylim(-sys_h - 0.25, 0.25)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((sys_x0, -sys_h), sys_w, sys_h, facecolor="#f7fafc", edgecolor=EDGE, lw=1.1))
    ax.text(sys_x0 + sys_w / 2, -0.25, spec["system"], ha="center", va="center", fontweight="bold")
    actor_pos = {}
    sides = {"left": [], "right": []}
    for a in spec["actors"]:
        sides[a.get("side", "left")].append(a)
    for side, lst in sides.items():
        for i, a in enumerate(lst):
            x = 1.0 if side == "left" else sys_x0 + sys_w + 1.1
            yy = -sys_h * (i + 1) / (len(lst) + 1)
            actor_pos[a["id"]] = (x, yy, side)
            node = {"text": a["label"], "shape": "actor"}
            w, h, lines = node_size(node)
            draw_node(ax, node, x, yy, w, h, lines)
    for a, c in spec.get("links", []):
        x, yy, side = actor_pos[a]
        cx, cy = pos[c]
        ax.plot([x + (0.25 if side == "left" else -0.25), cx + (-cw / 2 if side == "left" else cw / 2)],
                [yy + 0.1, cy], color="#829ab1", lw=0.9, zorder=1)
    for a, b, label in spec.get("extra", []):
        (x0, y0), (x1, y1) = pos[a], pos[b]
        ax.add_patch(FancyArrowPatch((x0, y0 - ch / 2), (x1, y1 + ch / 2), arrowstyle="-|>", mutation_scale=9,
                                     color=EDGE, lw=0.9, linestyle="--"))
        ax.text((x0 + x1) / 2 + 0.1, (y0 + y1) / 2, label, fontsize=FS - 1.8, color="#486581")
    for c in cases:
        x, y = pos[c["id"]]
        ax.add_patch(Ellipse((x, y), cw, ch, facecolor="#e8f1fb", edgecolor=EDGE, lw=1.0, zorder=2))
        lines = wrap(c["text"], cw * 0.8)
        for i, line in enumerate(lines):
            ax.text(x, y + (len(lines) - 1) * LINE / 2 - i * LINE, line, ha="center", va="center",
                    fontsize=FS - 0.8, zorder=3)
    return save(fig, spec)


DRAW = {"flow": draw_flow, "blocks": draw_flow, "sequence": draw_sequence, "er": draw_er, "usecase": draw_usecase}


def render(path: Path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    return DRAW[spec["type"]](spec)


if __name__ == "__main__":
    files = [Path(a) for a in sys.argv[1:]] or sorted((HERE / "diagrams").glob("*.json"))
    bad = 0
    for f in files:
        try:
            print("ok ", render(f).name)
        except Exception as exc:  # report and continue
            bad += 1
            print("ERR", f.name, type(exc).__name__, exc)
    sys.exit(1 if bad else 0)
