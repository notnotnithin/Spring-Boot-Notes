"""Build diagram-design style dark diagrams (self-contained HTML + inline SVG).

Two builders:
  flow(spec)  - grid-placed boxes / diamonds / cylinders with orthogonal, rounded connectors
  seq(spec)   - sequence diagram: actors, lifelines, messages, notes, alt/loop frames

Palette and type ramp follow the diagram-design dark skin (references/style-guide.md,
references/output-spec.md "standard" ramp). Text widths use the skill's own budget
(0.60em sans, 0.62em mono per character) so self_check.py agrees with the wrapping.
"""
from __future__ import annotations

import html
import math
import re

PAPER, NODE, INK, MUTED, SOFT, ACC = "#2d3142", "#393e53", "#f5f5f5", "#bfc0c0", "#949eb2", "#f08a59"
STROKE = "rgba(245,245,245,0.32)"
ACC_TINT = "rgba(240,138,89,0.10)"
SANS, MONO = "'Geist', sans-serif", "'Geist Mono', monospace"
NAME_PX, SUB_PX, LABEL_PX = 12, 9, 8
LINE_NAME, LINE_SUB = 16, 13
MARGIN = 40

FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1'
             '&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" rel="stylesheet">')


# ---------------------------------------------------------------- text helpers
def esc(s: str) -> str:
    return html.escape(s, quote=True)


def w_sans(s: str, px: float = NAME_PX) -> float:
    return len(s) * 0.60 * px


def w_mono(s: str, px: float = SUB_PX, track: float = 0.0) -> float:
    return len(s) * (0.62 * px + track * px)


def w_label(s: str) -> float:
    return w_mono(s, LABEL_PX, 0.08)


def wrap(text: str, max_w: float, measure) -> list[str]:
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            cand = word if not line else line + " " + word
            if measure(cand) <= max_w or not line:
                line = cand
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


CODEISH = re.compile(r"[()@./_=<>{}\[\]:+~#$*]|[a-z][A-Z]|[A-Z]{2,}[a-z]")


def label_text(s: str) -> str:
    """Arrow labels are all caps unless they carry code, where case is meaning."""
    return s if CODEISH.search(s) else s.upper()


def rounded(pts, r=8):
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    d = f"M {pts[0][0]:g} {pts[0][1]:g}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        a = (x1 - x0, y1 - y0)
        b = (x2 - x1, y2 - y1)
        la, lb = math.hypot(*a), math.hypot(*b)
        if la == 0 or lb == 0 or a[0] * b[1] - a[1] * b[0] == 0:
            d += f" L {x1:g} {y1:g}"
            continue
        ra, rb = min(r, la / 2), min(r, lb / 2)
        rr = min(ra, rb)
        p1 = (x1 - a[0] / la * rr, y1 - a[1] / la * rr)
        p2 = (x1 + b[0] / lb * rr, y1 + b[1] / lb * rr)
        sweep = 1 if a[0] * b[1] - a[1] * b[0] > 0 else 0
        d += f" L {p1[0]:g} {p1[1]:g} A {rr:g} {rr:g} 0 0 {sweep} {p2[0]:g} {p2[1]:g}"
    d += f" L {pts[-1][0]:g} {pts[-1][1]:g}"
    return d


def g4(v: float) -> int:
    """Round up to the 4px grid."""
    return int(math.ceil(v / 4.0) * 4)


# ---------------------------------------------------------------- svg pieces
class Canvas:
    def __init__(self, slug):
        self.slug = slug
        self.zones, self.edges, self.labels, self.nodes, self.top = [], [], [], [], []

    def label(self, text, x, y, color=MUTED, anchor="middle"):
        """Arrow label on an opaque mask; (x, y) is the mask's centre."""
        t = label_text(text)
        w = g4(w_label(t) + 10)
        self.labels.append(
            f'<rect x="{x - w / 2:g}" y="{y - 6:g}" width="{w}" height="12" rx="2" fill="{PAPER}"/>\n'
            f'<text x="{x:g}" y="{y + 3:g}" fill="{color}" font-size="{LABEL_PX}" font-family="{MONO}" '
            f'text-anchor="middle" letter-spacing="0.08em">{esc(t)}</text>')
        return w

    def path(self, pts, dashed=False, accent=False, marker=True, both=False):
        col = ACC if accent else MUTED
        ref = f'url(#{self.slug}-arrow{"-accent" if accent else ""})'
        mk = f' marker-end="{ref}"' if marker else ""
        if both:
            mk += f' marker-start="{ref}"'
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        sw = 1.4 if accent else 1.2
        self.edges.append(f'<path d="{rounded(pts)}" fill="none" stroke="{col}" stroke-width="{sw}"{dash}{mk}/>')

    def text_block(self, cx, cy, lines, out):
        """lines: list of (text, kind) where kind in name|sub. Vertically centred on cy."""
        hs = [LINE_NAME if k == "name" else LINE_SUB for _, k in lines]
        y = cy - sum(hs) / 2
        for (t, k), h in zip(lines, hs):
            base = y + h * 0.72
            if k == "name":
                out.append(f'<text x="{cx:g}" y="{base:g}" fill="{INK}" font-size="{NAME_PX}" font-weight="600" '
                           f'font-family="{SANS}" text-anchor="middle">{esc(t)}</text>')
            else:
                out.append(f'<text x="{cx:g}" y="{base:g}" fill="{MUTED}" font-size="{SUB_PX}" '
                           f'font-family="{MONO}" text-anchor="middle">{esc(t)}</text>')
            y += h

    def document(self, title, desc, W, H, eyebrow):
        s = self.slug
        body = "\n".join(self.zones + self.edges + self.labels + self.nodes + self.top)
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  {FONT_LINK}
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Geist', system-ui, sans-serif; background: {PAPER}; color: {INK};
           min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 3rem 2rem; }}
    .frame {{ max-width: {max(W, 600)}px; width: 100%; }}
    .eyebrow {{ font-family: 'Geist Mono', monospace; font-size: 0.66rem; font-weight: 500; letter-spacing: 0.18em;
               text-transform: uppercase; color: {MUTED}; margin-bottom: 0.5rem; }}
    h1 {{ font-family: 'Instrument Serif', serif; font-size: 1.75rem; font-weight: 400; letter-spacing: -0.02em;
         line-height: 1.15; color: {INK}; margin-bottom: 1.5rem; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    svg {{ width: 100%; min-width: {W}px; display: block; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="frame">
    <p class="eyebrow">{esc(eyebrow)} · Spring Boot notes</p>
    <h1>{esc(title)}</h1>
    <div class="diagram-container">
      <svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{s}-title {s}-desc">
        <title id="{s}-title">{esc(title)}</title>
        <desc id="{s}-desc">{esc(desc)}</desc>
        <defs>
          <marker id="{s}-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto-start-reverse"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>
          <marker id="{s}-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto-start-reverse"><polygon points="0 0, 8 3, 0 6" fill="{ACC}"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="{PAPER}"/>
{body}
      </svg>
    </div>
  </div>
</body>
</html>
"""


def split_name(text: str):
    """'Name | sublabel' -> name and mono sublabel."""
    if " | " in text:
        a, b = text.split(" | ", 1)
        return a, b
    return text, None


def box_lines(text, max_w):
    name, sub = split_name(text)
    lines = [(l, "name") for l in wrap(name, max_w, w_sans)]
    if sub:
        lines += [(l, "sub") for l in wrap(sub, max_w, w_mono)]
    width = max(w_sans(t) if k == "name" else w_mono(t) for t, k in lines)
    height = sum(LINE_NAME if k == "name" else LINE_SUB for _, k in lines)
    return lines, width, height


# ---------------------------------------------------------------- flowchart
class N:
    def __init__(self, nid, spec, default_wrap):
        self.id = nid
        self.text = spec["t"]
        self.kind = spec.get("k", "box")        # box | dia | db | note
        self.col, self.row = spec["at"]
        self.focal = spec.get("focal", False)
        maxw = spec.get("wrap", default_wrap if self.kind != "dia" else 150)
        self.lines, tw, th = box_lines(self.text, maxw)
        if self.kind == "note":
            self.lines = [(l, "sub") for l in wrap(self.text.replace(" | ", "\n"), maxw, w_mono)]
            tw = max(w_mono(l) for l, _ in self.lines)
            th = LINE_SUB * len(self.lines)
        if self.kind == "dia":
            self.w = g4(max(2 * tw + 40, 96))
            self.h = g4(max(2 * th + 32, 72))
        elif self.kind == "db":
            self.w = g4(max(tw + 32, 72))
            self.h = g4(max(th + 36, 56))
        else:
            self.w = g4(max(tw + 32, spec.get("minw", 96)))
            self.h = g4(max(th + 24, 48))
        if "w" in spec:
            self.w = spec["w"]
        self.x = self.y = 0

    # geometry
    @property
    def cx(self): return self.x + self.w / 2

    @property
    def cy(self): return self.y + self.h / 2

    def port(self, side, k=1, n=1):
        if self.kind == "dia":
            k, n = 1, 1
        if side in ("top", "bottom"):
            x = self.x + self.w * k / (n + 1)
            if self.kind == "db" and side == "top":
                return (x, self.y)
            return (x, self.y if side == "top" else self.y + self.h)
        y = self.y + self.h * k / (n + 1)
        return (self.x if side == "left" else self.x + self.w, y)


def flow(spec):
    slug = spec["slug"]
    td = spec.get("dir", "TD") == "TD"
    nodes = {k: N(k, v, spec.get("wrap", 200)) for k, v in spec["nodes"].items()}
    edges = [dict(zip(("a", "b"), e[:2]), **(e[2] if len(e) > 2 else {})) for e in spec["edges"]]

    # ---- sides per edge
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        if "sides" in e:
            continue
        if td:
            if b.row > a.row:
                e["sides"] = ("bottom", "top")
            elif b.row < a.row:
                e["sides"] = ("top", "bottom")
            else:
                e["sides"] = ("right", "left") if b.col > a.col else ("left", "right")
        else:
            if b.col > a.col:
                e["sides"] = ("right", "left")
            elif b.col < a.col:
                e["sides"] = ("left", "right")
            else:
                e["sides"] = ("bottom", "top") if b.row > a.row else ("top", "bottom")

    # ---- grid sizes
    cols = sorted({n.col for n in nodes.values()})
    rows = sorted({n.row for n in nodes.values()})
    colw = {c: max(n.w for n in nodes.values() if n.col == c) for c in cols}
    rowh = {r: max(n.h for n in nodes.values() if n.row == r) for r in rows}

    # flow-axis gaps must fit lanes and labels
    def flow_gap(i):
        lo, hi = (rows if td else cols)[i], (rows if td else cols)[i + 1]
        crossing = [e for e in edges
                    if e["sides"] == (("bottom", "top") if td else ("right", "left"))
                    and getattr(nodes[e["a"]], "row" if td else "col") == lo]
        lanes = len([e for e in crossing if e.get("lane") is None]) or 1
        labw = max([w_label(label_text(e["label"])) + 10 for e in crossing if e.get("label")] or [0])
        if td:
            need = 20 + 12 * (lanes - 1) + (36 if labw else 24)
        else:
            need = 16 + 12 * (lanes - 1) + (labw + 28 if labw else 28)
        return g4(max(need, spec.get("gap", 48)))

    cross_gap = spec.get("xgap", 40)
    flow_axis = rows if td else cols
    gaps = {i: flow_gap(i) for i in range(len(flow_axis) - 1)}
    gaps.update({int(k): v for k, v in spec.get("gaps", {}).items()})
    xgaps = {int(k): v for k, v in spec.get("xgaps", {}).items()}

    def positions(axis, sizes, gapf):
        pos, cur = {}, MARGIN
        for i, v in enumerate(axis):
            pos[v] = cur
            cur += sizes[v] + (gapf(i) if i < len(axis) - 1 else 0)
        return pos, cur

    if td:
        rowy, H = positions(rows, rowh, lambda i: gaps[i])
        colx, W = positions(cols, colw, lambda i: xgaps.get(i, cross_gap))
    else:
        colx, W = positions(cols, colw, lambda i: gaps[i])
        rowy, H = positions(rows, rowh, lambda i: xgaps.get(i, cross_gap))
    pad = spec.get("zone_pad", 0)
    for n in nodes.values():
        n.x = g4(colx[n.col] + (colw[n.col] - n.w) / 2) + pad
        n.y = g4(rowy[n.row] + (rowh[n.row] - n.h) / 2) + pad
        if "dx" in spec["nodes"][n.id]:
            n.x += spec["nodes"][n.id]["dx"]
        if "dy" in spec["nodes"][n.id]:
            n.y += spec["nodes"][n.id]["dy"]

    for n in nodes.values():
        sp = spec["nodes"][n.id]
        if "midx" in sp:
            ref = [nodes[i] for i in sp["midx"]]
            n.x = g4((min(r.x for r in ref) + max(r.x + r.w for r in ref)) / 2 - n.w / 2)
        if "midy" in sp:
            ref = [nodes[i] for i in sp["midy"]]
            n.y = g4((min(r.y for r in ref) + max(r.y + r.h for r in ref)) / 2 - n.h / 2)

    # ---- ports: spread edges sharing a node side
    attach = {}
    for e in edges:
        attach.setdefault((e["a"], e["sides"][0]), []).append((e, "a"))
        attach.setdefault((e["b"], e["sides"][1]), []).append((e, "b"))
    for (nid, side), lst in attach.items():
        def other(item):
            e, end = item
            o = nodes[e["b"] if end == "a" else e["a"]]
            return (o.cx if side in ("top", "bottom") else o.cy)
        lst.sort(key=other)
        n = nodes[nid]
        for k, (e, end) in enumerate(lst, 1):
            e["p" + end] = n.port(side, k, len(lst))
    # straighten single aligned pairs
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        if len(attach[(e["a"], e["sides"][0])]) == 1 and len(attach[(e["b"], e["sides"][1])]) == 1:
            pa, pb = e["pa"], e["pb"]
            if e["sides"][0] in ("top", "bottom") and e["sides"][1] in ("top", "bottom"):
                lo, hi = max(a.x, b.x) + 12, min(a.x + a.w, b.x + b.w) - 12
                if lo <= hi and a.kind != "dia" and b.kind != "dia":
                    x = min(max((pa[0] + pb[0]) / 2, lo), hi)
                    e["pa"], e["pb"] = (x, pa[1]), (x, pb[1])
            if e["sides"][0] in ("left", "right") and e["sides"][1] in ("left", "right"):
                lo, hi = max(a.y, b.y) + 12, min(a.y + a.h, b.y + b.h) - 12
                if lo <= hi and a.kind != "dia" and b.kind != "dia":
                    y = min(max((pa[1] + pb[1]) / 2, lo), hi)
                    e["pa"], e["pb"] = (pa[0], y), (pb[0], y)

    # snap near-aligned ends onto a diamond's vertex so the line stays straight
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        s0, s1 = e["sides"]
        i = 0 if s0 in ("top", "bottom") and s1 in ("top", "bottom") else (
            1 if s0 in ("left", "right") and s1 in ("left", "right") else None)
        if i is None or s0 == s1 or "pts" in e:
            continue
        d = e["pb"][i] - e["pa"][i]
        if 0 < abs(d) < 16:
            if a.kind == "dia":
                v = e["pa"][i]
                e["pb"] = (v, e["pb"][1]) if i == 0 else (e["pb"][0], v)
            elif b.kind == "dia":
                v = e["pb"][i]
                e["pa"] = (v, e["pa"][1]) if i == 0 else (e["pa"][0], v)
            else:
                v = e["pa"][i]
                lo, hi = (b.x, b.x + b.w) if i == 0 else (b.y, b.y + b.h)
                if lo + 12 <= v <= hi - 12:
                    e["pb"] = (v, e["pb"][1]) if i == 0 else (e["pb"][0], v)

    # ---- lanes in each flow gap
    lane_groups = {}
    for e in edges:
        s0, s1 = e["sides"]
        vertical = s0 in ("top", "bottom") and s1 in ("top", "bottom")
        horizontal = s0 in ("left", "right") and s1 in ("left", "right")
        if vertical and abs(e["pa"][0] - e["pb"][0]) > 0.5 and s0 != s1:
            lane_groups.setdefault(("v", round(e["pa"][1])), []).append(e)
        elif horizontal and abs(e["pa"][1] - e["pb"][1]) > 0.5 and s0 != s1:
            lane_groups.setdefault(("h", round(e["pa"][0])), []).append(e)
    for (axis, start), grp in lane_groups.items():
        i = 0 if axis == "v" else 1
        j = 1 - i
        neg = sorted([e for e in grp if e["pb"][i] < e["pa"][i]], key=lambda e: e["pa"][i])
        pos = sorted([e for e in grp if e["pb"][i] > e["pa"][i]], key=lambda e: -e["pa"][i])
        for order in (neg, pos):
            for k, e in enumerate(order):
                sign = 1 if e["pb"][j] > e["pa"][j] else -1
                e.setdefault("lane_off", 16 + 12 * k)
                a = nodes[e["a"]]
                if axis == "v":
                    base = rowy[a.row] + rowh[a.row] if sign > 0 else rowy[a.row]
                else:
                    base = colx[a.col] + colw[a.col] if sign > 0 else colx[a.col]
                base = max(base, e["pa"][j]) if sign > 0 else min(base, e["pa"][j])
                e["lane_at"] = base + sign * e["lane_off"]

    cv = Canvas(slug)
    # ---- route
    for e in edges:
        a, b = nodes[e["a"]], nodes[e["b"]]
        pa, pb = e["pa"], e["pb"]
        s0, s1 = e["sides"]
        if "pts" in e:
            pts = e["pts"](nodes) if callable(e["pts"]) else e["pts"]
        elif s0 == s1:  # around
            off = e.get("off", 24)
            if s0 == "right":
                X = max(a.x + a.w, b.x + b.w) + off
                pts = [pa, (X, pa[1]), (X, pb[1]), pb]
            elif s0 == "left":
                X = min(a.x, b.x) - off
                pts = [pa, (X, pa[1]), (X, pb[1]), pb]
            elif s0 == "bottom":
                Y = max(a.y + a.h, b.y + b.h) + off
                pts = [pa, (pa[0], Y), (pb[0], Y), pb]
            else:
                Y = min(a.y, b.y) - off
                pts = [pa, (pa[0], Y), (pb[0], Y), pb]
        elif s0 in ("top", "bottom") and s1 in ("top", "bottom"):
            if abs(pa[0] - pb[0]) < 0.5:
                pts = [pa, pb]
            else:
                y = e.get("lane_at", (pa[1] + pb[1]) / 2)
                pts = [pa, (pa[0], y), (pb[0], y), pb]
        elif s0 in ("left", "right") and s1 in ("left", "right"):
            if abs(pa[1] - pb[1]) < 0.5:
                pts = [pa, pb]
            else:
                x = e.get("lane_at", (pa[0] + pb[0]) / 2)
                pts = [pa, (x, pa[1]), (x, pb[1]), pb]
        elif s0 in ("top", "bottom"):   # vertical then horizontal
            pts = [pa, (pa[0], pb[1]), pb]
        else:                            # horizontal then vertical
            pts = [pa, (pb[0], pa[1]), pb]
        e["route"] = pts
        cv.path(pts, dashed=e.get("dash", False), accent=e.get("accent", False), marker=not e.get("nohead"), both=e.get("both", False))
        if e.get("label"):
            place_label(cv, e, pts)

    # ---- zones
    zbox = []
    for z in spec.get("zones", []):
        mem = [nodes[i] for i in z["of"]]
        zp = z.get("pad", 20)
        x0 = min(n.x for n in mem) - zp
        y0 = min(n.y for n in mem) - zp - 16
        x1 = max(n.x + n.w for n in mem) + zp
        y1 = max(n.y + n.h for n in mem) + zp
        x0, y0 = g4(x0 - 3), g4(y0 - 3)
        x1, y1 = g4(x1), g4(y1)
        x1 = max(x1, g4(x0 + w_mono(z["t"]) + 28))
        x1 += z.get("grow_r", 0)
        zbox.append((x0, y0, x1, y1))
        cv.zones.append(
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="8" fill="rgba(245,245,245,0.025)" '
            f'stroke="rgba(245,245,245,0.22)" stroke-width="1" stroke-dasharray="4,3"/>\n'
            f'<text x="{x0 + 12}" y="{y0 + 17}" fill="{SOFT}" font-size="{SUB_PX}" font-family="{MONO}" '
            f'letter-spacing="0.04em">{esc(z["t"])}</text>')

    # ---- nodes
    for n in nodes.values():
        stroke = ACC if n.focal else STROKE
        fill = ACC_TINT if n.focal else NODE
        out = cv.nodes
        if n.kind == "dia":
            cx, cy = n.cx, n.cy
            out.append(f'<polygon points="{cx:g},{n.y} {n.x + n.w},{cy:g} {cx:g},{n.y + n.h} {n.x},{cy:g}" '
                       f'fill="{PAPER}" stroke="none"/>')
            out.append(f'<polygon points="{cx:g},{n.y} {n.x + n.w},{cy:g} {cx:g},{n.y + n.h} {n.x},{cy:g}" '
                       f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
        elif n.kind == "db":
            ry = 6
            x, y, w, h = n.x, n.y, n.w, n.h
            out.append(f'<path d="M {x} {y + ry} A {w / 2:g} {ry} 0 0 1 {x + w} {y + ry} L {x + w} {y + h - ry} '
                       f'A {w / 2:g} {ry} 0 0 1 {x} {y + h - ry} Z" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
            out.append(f'<path d="M {x} {y + ry} A {w / 2:g} {ry} 0 0 0 {x + w} {y + ry}" fill="none" '
                       f'stroke="{stroke}" stroke-width="1"/>')
        elif n.kind == "note":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="6" fill="{PAPER}" '
                       f'stroke="{SOFT}" stroke-width="1" stroke-dasharray="4,3"/>')
        else:
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="6" fill="{fill}" '
                       f'stroke="{stroke}" stroke-width="1"/>')
        cv.text_block(n.cx, n.cy + (3 if n.kind == "db" else 0), n.lines, out)

    # ---- canvas size: bounding box of everything + margin
    xs = [n.x + n.w for n in nodes.values()] + [z[2] for z in zbox]
    ys = [n.y + n.h for n in nodes.values()] + [z[3] for z in zbox]
    for e in edges:
        xs += [p[0] for p in e["route"]]
        ys += [p[1] for p in e["route"]]
        if e.get("lab_box"):
            xs.append(e["lab_box"][2]); ys.append(e["lab_box"][3])
    minx = min([n.x for n in nodes.values()] + [z[0] for z in zbox] + [p[0] for e in edges for p in e["route"]]
               + [e["lab_box"][0] for e in edges if e.get("lab_box")])
    miny = min([n.y for n in nodes.values()] + [z[1] for z in zbox] + [p[1] for e in edges for p in e["route"]]
               + [e["lab_box"][1] for e in edges if e.get("lab_box")])
    shift_x, shift_y = g4(MARGIN - minx) if minx < MARGIN else 0, g4(MARGIN - miny) if miny < MARGIN else 0
    W, H = g4(max(xs) + MARGIN + shift_x), g4(max(ys) + MARGIN + shift_y)
    doc = cv.document(spec["title"], spec["desc"], W, H, "Flowchart" if spec.get("eyebrow") is None else spec["eyebrow"])
    if shift_x or shift_y:
        doc = doc.replace("<rect width=\"100%\" height=\"100%\" fill=\"" + PAPER + "\"/>\n",
                          "<rect width=\"100%\" height=\"100%\" fill=\"" + PAPER + "\"/>\n"
                          f"<g transform=\"translate({shift_x} {shift_y})\">\n", 1)
        doc = doc.replace("\n      </svg>", "\n</g>\n      </svg>", 1)
    return doc


def place_label(cv, e, pts):
    """Put the label beside the segment that best fits it, never on the stroke."""
    t = label_text(e["label"])
    w = g4(w_label(t) + 10)
    col = ACC if e.get("accent") else MUTED
    segs = list(zip(pts, pts[1:]))
    pick = e.get("label_seg")
    if pick is None:
        # prefer the last segment that is long enough
        pick = len(segs) - 1
        for i in range(len(segs) - 1, -1, -1):
            (x0, y0), (x1, y1) = segs[i]
            L = abs(x1 - x0) + abs(y1 - y0)
            need = (w + 24) if y0 == y1 else 36
            if L >= need:
                pick = i
                break
    (x0, y0), (x1, y1) = segs[pick]
    side = e.get("label_side")
    if y0 == y1:   # horizontal: above (or below)
        cx = (x0 + x1) / 2 + e.get("label_dx", 0)
        cy = y0 - 12 if side != "below" else y0 + 12
    else:          # vertical: right (or left)
        cy = (y0 + y1) / 2 + e.get("label_dy", 0)
        cx = x0 + 8 + w / 2 if side != "left" else x0 - 8 - w / 2
    cv.label(t, cx, cy, col)
    e["lab_box"] = (cx - w / 2, cy - 6, cx + w / 2, cy + 6)


# ---------------------------------------------------------------- sequence
def seq(spec):
    slug = spec["slug"]
    actors = spec["actors"]                       # list of "Name | sub"
    items = spec["items"]
    na = len(actors)
    info = [box_lines(a, spec.get("actor_wrap", 150)) for a in actors]
    aw = [g4(max(t[1] + 28, 112)) for t in info]
    ah = g4(max(t[2] for t in info) + 24)
    ah = max(ah, 48)

    # minimum centre distances between adjacent actors
    gap = [aw[i] / 2 + aw[i + 1] / 2 + 32 for i in range(na - 1)]
    idx = {a.split(" | ")[0]: i for i, a in enumerate(actors)}
    for k, v in spec.get("alias", {}).items():
        idx[k] = v

    def need(span_lo, span_hi, width):
        cur = sum(gap[span_lo:span_hi])
        if cur < width:
            extra = (width - cur) / (span_hi - span_lo)
            for g in range(span_lo, span_hi):
                gap[g] += extra

    msgs = []
    for it in items:
        if it[0] == "msg":
            a, b, text = idx[it[1]], idx[it[2]], it[3]
            w = w_label(label_text(text)) + 10
            if a == b:
                if a < na - 1:
                    need(a, a + 1, w + 56)
            else:
                lo, hi = min(a, b), max(a, b)
                need(lo, hi, w + 40)
        elif it[0] == "note":
            lo, hi = idx[it[1]], idx[it[2]]
            lines = wrap(it[3], 10_000, w_mono)
            tw = max(w_mono(l) for l in lines) + 24
            if hi > lo:
                need(lo, hi, tw - 24)
    xs = [MARGIN + aw[0] / 2]
    for g in gap:
        xs.append(xs[-1] + g)
    xs = [g4(x) for x in xs]

    cv = Canvas(slug)
    y = MARGIN + ah + 32
    frames, life_top = [], MARGIN + ah
    right_extent = xs[-1] + aw[-1] / 2
    left_extent = xs[0] - aw[0] / 2
    for it in items:
        kind = it[0]
        if kind == "msg":
            a, b, text = idx[it[1]], idx[it[2]], it[3]
            opt = it[4] if len(it) > 4 else {}
            dashed = opt.get("dash", False)
            acc = opt.get("accent", False)
            t = label_text(text)
            w = g4(w_label(t) + 10)
            if a == b:
                x = xs[a]
                pts = [(x, y), (x + 32, y), (x + 32, y + 24), (x + 2, y + 24)]
                cv.path(pts, dashed=dashed, accent=acc)
                cv.label(text, x + 40 + w / 2, y + 12, ACC if acc else MUTED)
                right_extent = max(right_extent, x + 40 + w)
                y += 56
            else:
                x1 = xs[b] + (-2 if b > a else 2)
                cv.path([(xs[a], y), (x1, y)], dashed=dashed, accent=acc)
                lo, hi = min(xs[a], xs[b]), max(xs[a], xs[b])
                # keep the label in the gap next to the sender when it fits there
                near = xs[a + 1] if b > a else xs[a - 1]
                cx = (xs[a] + near) / 2 if abs(near - xs[a]) >= w + 24 else (lo + hi) / 2
                cv.label(text, cx, y - 12, ACC if acc else MUTED)
                y += 40
        elif kind == "note":
            lo, hi = sorted((idx[it[1]], idx[it[2]]))
            lines = wrap(it[3], max(xs[hi] - xs[lo] + 120, 220), w_mono)
            tw = max(w_mono(l) for l in lines)
            x0 = g4(min(xs[lo] - 40, (xs[lo] + xs[hi]) / 2 - tw / 2 - 12))
            x1 = g4(max(xs[hi] + 40, (xs[lo] + xs[hi]) / 2 + tw / 2 + 12))
            h = g4(len(lines) * LINE_SUB + 14)
            y0 = y - 16
            cv.nodes.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{h}" rx="4" fill="{PAPER}" '
                            f'stroke="{SOFT}" stroke-width="1" stroke-dasharray="4,3"/>')
            cv.text_block((x0 + x1) / 2, y0 + h / 2, [(l, "sub") for l in lines], cv.nodes)
            left_extent = min(left_extent, x0)
            right_extent = max(right_extent, x1)
            y = y0 + h + 32
        elif kind in ("alt", "loop", "opt"):
            frames.append({"op": kind.upper(), "cond": it[1], "y0": y - 20, "elses": [],
                           "lo": idx[it[2]], "hi": idx[it[3]]})
            y += 20
        elif kind == "else":
            frames[-1]["elses"].append((y - 8, it[1]))
            y += 28
        elif kind == "end":
            f = frames.pop()
            f["y1"] = y - 16
            x0 = xs[f["lo"]] - 24
            x1 = xs[f["hi"]] + 24
            # frame body
            cv.zones.append(f'<rect x="{x0}" y="{f["y0"]}" width="{x1 - x0}" height="{f["y1"] - f["y0"]}" rx="4" '
                            f'fill="rgba(245,245,245,0.025)" stroke="rgba(245,245,245,0.28)" stroke-width="1"/>')
            tabw = g4(w_label(f["op"]) + 16)
            cv.zones.append(f'<path d="M {x0} {f["y0"] + 16} L {x0 + tabw} {f["y0"] + 16} L {x0 + tabw + 6} {f["y0"] + 10} '
                            f'L {x0 + tabw + 6} {f["y0"]}" fill="none" stroke="rgba(245,245,245,0.28)" stroke-width="1"/>')
            cv.top.append(f'<text x="{x0 + 8}" y="{f["y0"] + 11}" fill="{INK}" font-size="{LABEL_PX}" font-family="{MONO}" '
                          f'letter-spacing="0.08em">{f["op"]}</text>')
            cv.top.append(f'<text x="{x0 + tabw + 14}" y="{f["y0"] + 11}" fill="{SOFT}" font-size="{SUB_PX}" '
                          f'font-family="{MONO}">[{esc(f["cond"])}]</text>')
            for ey, cond in f["elses"]:
                cv.zones.append(f'<line x1="{x0}" y1="{ey}" x2="{x1}" y2="{ey}" stroke="rgba(245,245,245,0.28)" '
                                f'stroke-width="1" stroke-dasharray="4,3"/>')
                cv.top.append(f'<text x="{x0 + 8}" y="{ey + 13}" fill="{SOFT}" font-size="{SUB_PX}" '
                              f'font-family="{MONO}">[{esc(cond)}]</text>')
            left_extent = min(left_extent, x0)
            right_extent = max(right_extent, x1)
        elif kind == "gap":
            y += it[1]
    life_bot = y - 8
    for i, x in enumerate(xs):
        cv.zones.insert(0, f'<line x1="{x}" y1="{life_top}" x2="{x}" y2="{life_bot}" stroke="rgba(245,245,245,0.22)" '
                           f'stroke-width="1" stroke-dasharray="3,3"/>')
    focal = set(spec.get("focal", []))
    for i, (x, (lines, _, _)) in enumerate(zip(xs, info)):
        x0 = g4(x - aw[i] / 2)
        stroke = ACC if i in focal else STROKE
        fill = ACC_TINT if i in focal else NODE
        cv.nodes.append(f'<rect x="{x0}" y="{MARGIN}" width="{aw[i]}" height="{ah}" rx="6" fill="{PAPER}"/>')
        cv.nodes.append(f'<rect x="{x0}" y="{MARGIN}" width="{aw[i]}" height="{ah}" rx="6" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="1"/>')
        cv.text_block(x, MARGIN + ah / 2, lines, cv.nodes)
    shift = g4(MARGIN - left_extent) if left_extent < MARGIN else 0
    W = g4(right_extent + MARGIN + shift)
    H = g4(life_bot + MARGIN - 8)
    doc = cv.document(spec["title"], spec["desc"], W, H, "Sequence")
    if shift:
        doc = doc.replace(f'<rect width="100%" height="100%" fill="{PAPER}"/>\n',
                          f'<rect width="100%" height="100%" fill="{PAPER}"/>\n<g transform="translate({shift} 0)">\n', 1)
        doc = doc.replace("\n      </svg>", "\n</g>\n      </svg>", 1)
    return doc
