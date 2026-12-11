"""Project cards, the open-source solar system and the sunrise footer.

Everything is drawn twice (dark and light) from data/live.json:

    python scripts/live_data.py && python scripts/cards.py
"""
from __future__ import annotations

import json
import math
import random
from collections import deque
from pathlib import Path

from build_svgs import engraved_sphere, rays
from world import LIGHT, THEMES, card, swap_theme, defs, frame, glow_text, mix, stars, stats_line, svg, text, text_width

ROOT = Path(__file__).resolve().parent.parent


def _out(pal: dict, name: str) -> Path:
    d = ROOT / "assets" / ("light" if pal["name"] == "light" else "")
    d.mkdir(parents=True, exist_ok=True)
    return d / name


# ---------------------------------------------------------------- Codex History
def codex_card(pal: dict, d: dict) -> str:
    """Flying through a tunnel of past weeks: one ring per week."""
    gid = "c1" + pal["name"][0]
    vx, vy = 455, 182
    weeks = (d.get("weeks") or [0] * 26)[-26:]
    mx = max(weeks) or 1
    css = (f"<style>.tn{gid}{{transform-box:view-box;transform-origin:{vx}px {vy}px;animation:tn{gid} 10s linear infinite}}"
           f"@keyframes tn{gid}{{0%{{transform:scale(.02);opacity:0}}12%{{opacity:1}}88%{{opacity:1}}100%{{transform:scale(1.9);opacity:0}}}}</style>")
    a = [f'<circle cx="{vx}" cy="{vy}" r="150" fill="url(#glow{gid})"/>',
         rays(vx, vy, 20, 420, 72, 0.6, pal["ink"], 0.18)]
    rnd = random.Random(7)
    n = len(weeks)
    for i, v in enumerate(weeks):
        k = v / mx
        sw = 0.6 + 2.4 * k
        dots = []
        for _ in range(min(3, v)):
            ang = rnd.uniform(0, 2 * math.pi)
            dots.append(f'<rect x="{vx + math.cos(ang) * 150 - 1.3:.1f}" y="{vy + math.sin(ang) * 104 - 1.3:.1f}" width="2.6" height="2.6" fill="{pal["ink"]}"/>')
        a.append(f'<g class="tn{gid}" style="animation-delay:-{10 * i / n:.2f}s">'
                 f'<rect x="{vx - 150}" y="{vy - 104}" width="300" height="208" rx="34" fill="none" stroke="{pal["ink"]}" '
                 f'stroke-width="{sw:.2f}" opacity="{0.35 + 0.65 * k:.2f}" vector-effect="non-scaling-stroke"/>{"".join(dots)}</g>')
    rel = (d.get("repos", {}).get("codex-history", {}).get("release") or "").upper()
    if rel:
        a.append(glow_text(rel, vx, vy - 9, 18, 9, 4, 1.6, pal, gid, "middle"))
    s, _ = text("EACH RING · ONE WEEK OF MY WORK", vx, vy + 22, 6.5, 4.2, 2.2, 1, pal["dim"], "middle"); a.append(s)
    st = d.get("repos", {}).get("codex-history", {})
    return card(pal, gid, "01", "WINDOWS · RELEASED", ["CODEX", "HISTORY"],
                ["SEARCH CODEX SESSIONS, TOKENS AND", "API COSTS — ON YOUR OWN MACHINE."],
                stats_line(st, ["C# · WPF"]), "".join(a), css,
                ("Codex History", "Project card: Codex History. The camera flies through a tunnel of rings, one per week of recent work."))


# ---------------------------------------------------------------- TokenBar
def _gauge(cx, cy, r, val, label, pal, gid, delay):
    b = []
    maj, mnr = [], []
    for i in range(41):
        ang = math.pi * (0.8 + 1.4 * i / 40)
        r0 = r - (11 if i % 10 == 0 else 6)
        seg = f"M{cx + math.cos(ang) * r0:.1f} {cy + math.sin(ang) * r0:.1f}L{cx + math.cos(ang) * r:.1f} {cy + math.sin(ang) * r:.1f}"
        (maj if i % 10 == 0 else mnr).append(seg)
    b.append(f'<path d="{"".join(mnr)}" stroke="{pal["ink"]}" stroke-width="0.9" opacity=".7"/>')
    b.append(f'<path d="{"".join(maj)}" stroke="{pal["ink"]}" stroke-width="1.8"/>')
    a0, a1 = math.pi * 0.8, math.pi * 2.2
    rr = r + 9
    arc = (f"M{cx + math.cos(a0) * rr:.1f} {cy + math.sin(a0) * rr:.1f}"
           f"A{rr} {rr} 0 1 1 {cx + math.cos(a1) * rr:.1f} {cy + math.sin(a1) * rr:.1f}")
    b.append(f'<path d="{arc}" fill="none" stroke="{pal["ink"]}" stroke-width="1" opacity=".35"/>')
    v = val / 100
    b.append(f'<path d="{arc}" fill="none" stroke="{pal["ink"]}" stroke-width="4" pathLength="100" stroke-dasharray="100 100" '
             f'stroke-dashoffset="100" filter="url(#bloom{gid})">'
             f'<animate attributeName="stroke-dashoffset" values="100;{100 - val - 6};{100 - val + 2};{100 - val};{100 - val};100" '
             f'keyTimes="0;.25;.32;.38;.9;1" dur="8s" begin="{delay}s" repeatCount="indefinite"/></path>')
    rots = [-126 + 252 * x for x in (0, v + .06, v - .02, v, v, 0)]
    b.append(f'<g><path d="M{cx} {cy + 8}L{cx} {cy - r + 14}" stroke="{pal["ink"]}" stroke-width="2.2" stroke-linecap="round"/>'
             f'<animateTransform attributeName="transform" type="rotate" values="{";".join(f"{x:.1f} {cx} {cy}" for x in rots)}" '
             f'keyTimes="0;.25;.32;.38;.9;1" dur="8s" begin="{delay}s" repeatCount="indefinite"/></g>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{pal["top"]}" stroke="{pal["ink"]}" stroke-width="1.6"/>')
    b.append(glow_text(f"{val}%", cx, cy + 20, 14, 7.5, 3.4, 1.5, pal, gid, "middle"))
    s, _ = text(label, cx, cy + 44, 8, 5, 2.8, 1.2, pal["ink"], "middle"); b.append(s)
    s, _ = text("5H WINDOW", cx, cy + 58, 6.5, 4.2, 2.2, 1, pal["dim"], "middle"); b.append(s)
    return "".join(b)


def tokenbar_card(pal: dict, d: dict) -> str:
    gid = "c2" + pal["name"][0]
    a = [f'<circle cx="470" cy="178" r="190" fill="url(#glow{gid})" opacity=".8"/>',
         _gauge(398, 158, 50, 68, "CODEX", pal, gid, 0.6), _gauge(536, 158, 50, 41, "CLAUDE", pal, gid, 1.1)]
    s, _ = text("EXAMPLE VALUES", 467, 262, 6.5, 4.2, 2.2, 1, pal["dim"], "middle"); a.append(s)
    st = d.get("repos", {}).get("tokenbar", {})
    return card(pal, gid, "02", "WINDOWS · TRAY APP", ["TOKEN", "BAR"],
                ["A FLOATING BADGE FOR CODEX + CLAUDE", "CODE USAGE. READS LOCAL LOGS, NO NETWORK."],
                stats_line(st, ["C# · .NET · OFFLINE"]), "".join(a), "",
                ("TokenBar", "Project card: TokenBar. Two glowing dashboard gauges sweep to example Codex and Claude Code usage values."))


# ---------------------------------------------------------------- Tüpte Sen
def tupte_card(pal: dict, d: dict) -> str:
    gid = "c3" + pal["name"][0]
    acc = pal["acc"]
    xs = [352, 418, 484, 550]
    top, hgt, tw = 92, 164, 44
    slots = [top + hgt - 22 - k * 34 for k in range(4)]
    tubes = [[0, 1, 2, 3], [1, 0, 2, 1], [2, 0, 1], [3, 3, 3]]
    a = [f'<circle cx="451" cy="190" r="170" fill="url(#glow{gid})" opacity=".7"/>']
    dur = "7s"
    # tube 4 glows when it is completed
    for i, x in enumerate(xs):
        path = (f"M{x - tw / 2} {top}V{top + hgt - tw / 2}A{tw / 2} {tw / 2} 0 0 0 {x + tw / 2} {top + hgt - tw / 2}V{top}")
        a.append(f'<path d="{path}" fill="{pal["ink"]}" fill-opacity=".07" stroke="none"/>')
        for k, c in enumerate(tubes[i]):
            a.append(_ball(x, slots[k], acc[c], pal))
        glow = ""
        if i == 3:
            glow = ('<animate attributeName="stroke-width" values="1.4;1.4;3.4;3.4;1.4" keyTimes="0;.42;.48;.86;.9" '
                    f'dur="{dur}" repeatCount="indefinite"/>')
            a.append(f'<g opacity="0">{rays(x, top + hgt / 2, 34, 74, 36, 0.8, pal["ink"], 0.7)}'
                     f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;.44;.5;.75;1" dur="{dur}" repeatCount="indefinite"/></g>')
        a.append(f'<path d="{path}" fill="none" stroke="{pal["ink"]}" stroke-width="1.4" filter="url(#bloom{gid})">{glow}</path>')
        a.append(f'<path d="M{x - tw / 2 + 6} {top + 10}V{top + hgt - 30}" stroke="{pal["ink"]}" stroke-width="1.6" opacity=".45" stroke-linecap="round"/>')
        a.append(f'<path d="M{x - tw / 2 - 5} {top}H{x + tw / 2 + 5}" stroke="{pal["ink"]}" stroke-width="2"/>')
    # the moving ball: tube 1 top → over → tube 4 top
    x0, x3, y0, y3, up = xs[0], xs[3], slots[3], slots[3], top - 34
    kt = "0;.08;.2;.32;.4;.86;.87;.93;1"
    a.append(f'<g>{_ball(0, 0, acc[3], pal)}'
             f'<animateTransform attributeName="transform" type="translate" calcMode="spline" '
             f'keySplines="{";".join([".6 0 .3 1"] * 8)}" '
             f'values="{x0} {y0};{x0} {y0};{x0} {up};{x3} {up};{x3} {y3};{x3} {y3};{x0} {y0};{x0} {y0};{x0} {y0}" keyTimes="{kt}" '
             f'dur="{dur}" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;1;1;1;1;1;0;0;1" keyTimes="{kt}" dur="{dur}" repeatCount="indefinite"/></g>')
    s, _ = text("FLUTTER · ANDROID · TEAM OF 4", 451, 278, 6.5, 4.2, 2.2, 1, pal["dim"], "middle"); a.append(s)
    st = d.get("repos", {}).get("tupte-sen", {})
    return card(pal, gid, "03", "GOOGLE PLAY · IN TESTING", ["TÜPTE", "SEN"],
                ["SORT THE TUBES — PLAYED WITH YOUR", "OWN PHOTOS. AN OFFLINE PUZZLE GAME."],
                stats_line(st), "".join(a), "",
                ("Tüpte Sen", "Project card: Tüpte Sen, a tube-sorting puzzle game. A ball lifts out of one glass tube and drops into another, completing it."))


def _ball(x, y, color, pal) -> str:
    return (f'<circle cx="{x}" cy="{y}" r="15" fill="{color}"/>'
            f'<circle cx="{x}" cy="{y}" r="15" fill="none" stroke="{pal["top"]}" stroke-width="1.2" opacity=".5"/>'
            f'<ellipse cx="{x - 5}" cy="{y - 6}" rx="5" ry="3.4" fill="#FFFFFF" opacity=".55"/>')


# ---------------------------------------------------------------- Cemo Furki Bitirme
def _layout(nodes, edges, box, seed=3, iters=420):
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    pos = {n: [rnd.uniform(x0, x1), rnd.uniform(y0, y1)] for n in nodes}
    k = math.sqrt((x1 - x0) * (y1 - y0) / max(1, len(nodes))) * 0.62
    for it in range(iters):
        t = 12 * (1 - it / iters) + 0.4
        disp = {n: [0.0, 0.0] for n in nodes}
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                dx, dy = pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]
                dist = math.hypot(dx, dy) or 0.01
                f = k * k / dist
                disp[a][0] += dx / dist * f; disp[a][1] += dy / dist * f
                disp[b][0] -= dx / dist * f; disp[b][1] -= dy / dist * f
        for a, b, w in edges:
            dx, dy = pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]
            dist = math.hypot(dx, dy) or 0.01
            f = dist * dist / k * w
            disp[a][0] -= dx / dist * f; disp[a][1] -= dy / dist * f
            disp[b][0] += dx / dist * f; disp[b][1] += dy / dist * f
        cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
        for n in nodes:
            disp[n][0] -= (pos[n][0] - cxm) * 0.45
            disp[n][1] -= (pos[n][1] - cym) * 0.7
            dx, dy = disp[n]
            l = math.hypot(dx, dy) or 0.01
            pos[n][0] = min(x1, max(x0, pos[n][0] + dx / l * min(l, t)))
            pos[n][1] = min(y1, max(y0, pos[n][1] + dy / l * min(l, t)))
    return pos


def bitirme_card(pal: dict, d: dict) -> str:
    gid = "c4" + pal["name"][0]
    g = d.get("graph") or {"files": [], "imports": []}
    files = g["files"]
    nodes, tree = ["/"], []
    for f in files:
        parts = f.split("/")
        for i in range(1, len(parts) + 1):
            p = "/".join(parts[:i]) + ("/" if i < len(parts) else "")
            if p not in nodes:
                nodes.append(p)
                parent = "/".join(parts[:i - 1]) + "/" if i > 1 else "/"
                tree.append((parent, p))
    imports = [tuple(e) for e in g["imports"]]
    edges = [(a, b, 1.0) for a, b in tree] + [(a, b, 0.6) for a, b in imports]
    pos = _layout(nodes, edges, (330, 80, 586, 256))
    # agent route: entry point → memory core, over tree + import edges
    adj = {n: set() for n in nodes}
    for a, b, _ in edges:
        adj[a].add(b); adj[b].add(a)
    start = "calistir_mcp.py" if "calistir_mcp.py" in adj else nodes[-1]
    goal = "graf_hafiza/core.py" if "graf_hafiza/core.py" in adj else nodes[1]
    prev, q = {start: None}, deque([start])
    while q:
        u = q.popleft()
        for v in sorted(adj[u]):
            if v not in prev:
                prev[v] = u; q.append(v)
    route, cur = [], goal if goal in prev else start
    while cur is not None:
        route.append(cur); cur = prev[cur]
    route.reverse()
    css = (f"<style>.br{gid}{{transform-box:view-box;transform-origin:455px 182px;animation:br{gid} 7s ease-in-out infinite alternate}}"
           f"@keyframes br{gid}{{to{{transform:scale(1.035) rotate(.8deg)}}}}"
           f".hl{gid}{{opacity:0;animation:hl{gid} 6s ease-in-out infinite}}"
           f"@keyframes hl{gid}{{0%,100%{{opacity:0}}8%{{opacity:1}}45%{{opacity:0}}}}</style>")
    a = [f'<circle cx="455" cy="182" r="170" fill="url(#glow{gid})" opacity=".6"/>', f'<g class="br{gid}">']
    tp = "".join(f"M{pos[x][0]:.1f} {pos[x][1]:.1f}L{pos[y][0]:.1f} {pos[y][1]:.1f}" for x, y in tree)
    a.append(f'<path d="{tp}" stroke="{pal["ink"]}" stroke-width="0.7" opacity=".45"/>')
    ip = "".join(f"M{pos[x][0]:.1f} {pos[x][1]:.1f}Q{(pos[x][0] + pos[y][0]) / 2 + 14:.1f} {(pos[x][1] + pos[y][1]) / 2 - 14:.1f} {pos[y][0]:.1f} {pos[y][1]:.1f}" for x, y in imports)
    a.append(f'<path d="{ip}" fill="none" stroke="{pal["ink"]}" stroke-width="0.9" stroke-dasharray="2 3" opacity=".8"/>')
    for n in nodes:
        x, y = pos[n]
        if n.endswith("/"):
            a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if n == "/" else 4.4}" fill="{pal["top"]}" stroke="{pal["ink"]}" stroke-width="1.4"/>')
        elif n.endswith(".py"):
            a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{pal["ink"]}"/>')
        else:
            a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" fill="{pal["ink"]}" opacity=".6"/>')
    rp = "M" + "L".join(f"{pos[n][0]:.1f} {pos[n][1]:.1f}" for n in route)
    a.append(f'<path class="run" style="animation-duration:6s" pathLength="1" d="{rp}" fill="none" stroke="{pal["ink"]}" '
             f'stroke-width="3.4" stroke-linecap="round" filter="url(#bloom{gid})"/>')
    for i, n in enumerate(route):
        x, y = pos[n]
        a.append(f'<circle class="hl{gid}" style="animation-delay:{6 * i / len(route):.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="8" '
                 f'fill="none" stroke="{pal["ink"]}" stroke-width="1.6" filter="url(#bloom{gid})"/>')
    for n in (start, goal):
        x, y = pos[n]
        lbl = n.split("/")[-1].replace("_", "-").replace(".py", "").upper()
        if n == goal:
            lbl = "MEMORY CORE"
        anchor = "start" if x < 470 else "end"
        s, _ = text(lbl, x + (10 if anchor == "start" else -10), y - 14, 6.5, 4.2, 2.2, 1.1, pal["ink"], anchor)
        a.append(f'<rect x="{x - 2:.1f}" y="{y - 2:.1f}" width="4" height="4" fill="{pal["ink"]}"/>' + s)
    a.append("</g>")
    s, _ = text(f"{len(files)} REAL FILES · {len(imports)} IMPORTS · AGENT ROUTE", 458, 278, 6.5, 4.2, 2.2, 1, pal["dim"], "middle")
    a.append(s)
    st = d.get("repos", {}).get("cemo-furki-bitirme", {})
    return card(pal, gid, "04", "GRADUATION PROJECT · MCP", ["CEMO", "FURKI"],
                ["GIVES CODING AGENTS A LIVE CODE", "GRAPH + GIT HISTORY, OVER MCP."],
                stats_line(st, ["PYTHON"]), "".join(a), css,
                ("Cemo Furki Bitirme", "Project card: the graduation project's own files drawn as a breathing graph, with a light tracing an agent's route from the MCP entry point to the memory core."))


# ---------------------------------------------------------------- Open source solar system
def solar(pal: dict, d: dict) -> str:
    gid = "so" + pal["name"][0]
    W, H = 1280, 440
    prs = d.get("upstream") or []
    groups: dict[str, list] = {}
    for p in prs:
        groups.setdefault(p["repo"], []).append(p)
    order = sorted(groups, key=lambda r: (-len(groups[r]), r))
    dd, guse = defs(pal, gid)
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky{gid})"/>', stars(pal, W, H, 160, 11)]
    sx, sy = 92, 214
    cols = len(order) or 1
    xs = [250 + i * (1150 - 250) / max(1, cols - 1) for i in range(cols)] if cols > 1 else [700]
    # you: a bright star feeding every system
    b.append(f'<circle cx="{sx}" cy="{sy}" r="90" fill="url(#glow{gid})"/>')
    b.append(rays(sx, sy, 12, 40, 36, 1, pal["ink"], 0.8))
    b.append(f'<circle cx="{sx}" cy="{sy}" r="9" fill="{pal["ink"]}" filter="url(#bloom{gid})"/>')
    s, _ = text("CEMILCANOZ", sx, sy + 56, 8, 5, 2.8, 1.3, pal["ink"], "middle"); b.append(s)
    pr_rnd = random.Random(4)
    for i, repo in enumerate(order):
        x = xs[i]
        path = f"M{sx + 10} {sy}C{(sx + x) / 2} {sy - 120 + 60 * (i % 2)} {(sx + x) / 2} {sy + 80} {x} {sy}"
        b.append(f'<path d="{path}" fill="none" stroke="{pal["ink"]}" stroke-width="0.7" opacity=".3"/>')
        b.append(f'<path class="run" pathLength="1" style="animation-duration:{pr_rnd.uniform(4, 7):.1f}s;animation-delay:-{pr_rnd.uniform(0, 4):.1f}s" '
                 f'd="{path}" fill="none" stroke="{pal["ink"]}" stroke-width="2" filter="url(#bloom{gid})"/>')
    for i, repo in enumerate(order):
        items = groups[repo]
        x, y = xs[i], sy
        R = 18 + 5 * len(items)
        b.append(f'<circle cx="{x}" cy="{y}" r="{R * 2.4}" fill="url(#glow{gid})" opacity=".7"/>')
        b.append(f'<circle cx="{x}" cy="{y}" r="{R + 3}" fill="{pal["top"]}"/>')
        b.append(engraved_sphere(x, y, R, 3.2, seed=i + 2, color=pal["ink"]))
        b.append(f'<circle cx="{x}" cy="{y}" r="{R}" fill="none" stroke="{pal["ink"]}" stroke-width="1.2"/>')
        rx, ry = R + 34, (R + 34) * 0.34
        ang = math.radians(-14 + 9 * (i % 3))
        pts = []
        for k in range(73):
            t = 2 * math.pi * k / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((x + ex * math.cos(ang) - ey * math.sin(ang), y + ex * math.sin(ang) + ey * math.cos(ang), t))
        od = "M" + "L".join(f"{px:.1f} {py:.1f}" for px, py, _ in pts) + "Z"
        b.append(f'<path d="{od}" fill="none" stroke="{pal["ink"]}" stroke-width="0.8" opacity=".55"/>')
        ops = ";".join("0" if math.sin(t) < 0 and math.hypot(px - x, py - y) < R + 3 else "1" for px, py, t in pts)
        dur = 9 + 3 * i
        for k, p in enumerate(items):
            off = dur * k / len(items)
            if p["state"] == "merged":
                moon = f'<circle r="4.6" fill="{pal["ink"]}" filter="url(#bloom{gid})"/>'
            elif p["state"] == "open":
                moon = (f'<circle r="4.6" fill="{pal["top"]}" stroke="{pal["ink"]}" stroke-width="1.6"/>'
                        f'<circle r="8" fill="none" stroke="{pal["ink"]}" stroke-width=".8" class="pulse"/>')
            else:
                moon = f'<circle r="2.4" fill="{pal["dim"]}"/>'
            b.append(f'<g>{moon}<animateMotion dur="{dur}s" begin="-{off:.2f}s" repeatCount="indefinite" path="{od}"/>'
                     f'<animate attributeName="opacity" values="{ops}" dur="{dur}s" begin="-{off:.2f}s" repeatCount="indefinite"/></g>')
        org, name = repo.split("/")
        merged = sum(p["state"] == "merged" for p in items)
        opened = sum(p["state"] == "open" for p in items)
        closed = len(items) - merged - opened
        parts = []
        if merged:
            parts.append(f"{merged} MERGED")
        if opened:
            parts.append(f"{opened} IN REVIEW")
        if closed:
            parts.append(f"{closed} CLOSED")
        ly = y + 96
        s, _ = text(name.upper().replace("_", "-"), x, ly, 9, 5.8, 3, 1.4, pal["ink"], "middle"); b.append(s)
        s, _ = text(org.upper().replace("_", "-"), x, ly + 17, 7, 4.5, 2.4, 1, pal["dim"], "middle"); b.append(s)
        s, _ = text(" · ".join(parts), x, ly + 33, 7, 4.5, 2.4, 1.1, pal["ink"], "middle"); b.append(s)
    b.append(frame(W, H, 12, 1, pal["ink"]))
    s, _ = text("FIG. 04 — OPEN SOURCE, AS A SOLAR SYSTEM", 36, 34, 9, 5.8, 3, 1.3, pal["ink"]); b.append(s)
    leg = "● MERGED   ○ IN REVIEW   · CLOSED"
    s, _ = text(f"{len(prs)} PULL REQUESTS · {len(order)} PROJECTS · UPDATED {d['updated']}", W - 36, 34, 9, 5.8, 3, 1.1, pal["ink"], "end"); b.append(s)
    b.append(f'<path d="M34 58H{W - 34}" stroke="{pal["ink"]}" stroke-width="0.9" opacity="0.5"/>')
    b.append(f'<path d="M34 {H - 50}H{W - 34}" stroke="{pal["ink"]}" stroke-width="0.9" opacity="0.5"/>')
    lx = 36
    b.append(f'<circle cx="{lx + 4}" cy="{H - 31}" r="4" fill="{pal["ink"]}"/>')
    s, adv = text("MERGED", lx + 14, H - 35, 8, 5, 2.8, 1.2, pal["ink"]); b.append(s); lx += adv + 36
    b.append(f'<circle cx="{lx + 4}" cy="{H - 31}" r="4" fill="none" stroke="{pal["ink"]}" stroke-width="1.5"/>')
    s, adv = text("IN REVIEW", lx + 14, H - 35, 8, 5, 2.8, 1.2, pal["ink"]); b.append(s); lx += adv + 36
    b.append(f'<circle cx="{lx + 4}" cy="{H - 31}" r="2.4" fill="{pal["dim"]}"/>')
    s, _ = text("CLOSED", lx + 14, H - 35, 8, 5, 2.8, 1.2, pal["ink"]); b.append(s)
    s, _ = text("EVERY MOON IS ONE PULL REQUEST · REFRESHED DAILY", W - 36, H - 35, 8, 5, 2.8, 1.1, pal["dim"], "end"); b.append(s)
    b.append(guse)
    return svg(W, H, "Open source as a solar system",
               f"Each upstream project I contribute to is an engraved planet; each of my {len(prs)} pull requests is a moon "
               "orbiting it (filled when merged, hollow while in review). Light pulses travel from me to every project.",
               "".join(b), dd)


# ---------------------------------------------------------------- Sunrise footer
def sunrise(pal: dict, d: dict) -> str:
    gid = "ft" + pal["name"][0]
    W, H = 1280, 260
    dd, guse = defs(pal, gid, (
        f'<linearGradient id="dawn{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{pal["top"]}"/>'
        f'<stop offset=".6" stop-color="{pal["mid"]}"/><stop offset="1" stop-color="{mix(pal["mid"], pal["dawn"], .55)}"/></linearGradient>'
        "<style>.sun{transform:translateY(150px);animation:sun 6s cubic-bezier(.2,.7,.2,1) .4s forwards}"
        "@keyframes sun{to{transform:translateY(0)}}"
        ".spin{transform-box:view-box;animation:spin 160s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}</style>"))
    b = [f'<rect width="{W}" height="{H}" fill="url(#dawn{gid})"/>',
         f'<g>{stars(pal, W, 140, 90, 21)}<animate attributeName="opacity" values="1;.25" dur="6s" begin=".4s" fill="freeze"/></g>']
    cx, cy, r = W / 2, 150, 62
    sun = [f'<circle cx="{cx}" cy="{cy}" r="{r * 3}" fill="url(#glow{gid})"/>',
           f'<g class="spin" style="transform-origin:{cx}px {cy}px">{rays(cx, cy, r + 12, r * 3.4, 120, 0.7, pal["ink"], 0.35)}</g>',
           f'<circle cx="{cx}" cy="{cy}" r="{r + 4}" fill="{pal["mid"]}"/>',
           engraved_sphere(cx, cy, r, 3.6, seed=8, color=pal["ink"]),
           f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{pal["ink"]}" stroke-width="1.3"/>']
    b.append(f'<g class="sun">{"".join(sun)}</g>')
    for i in range(7):
        t = i / 6
        base = 176 + 70 * t ** 1.2
        amp = 14 + 30 * t
        ph = i * 1.7
        pts = []
        for j in range(161):
            u = j / 160
            x = -10 + (W + 20) * u
            yy = base - amp * (0.55 + 0.45 * math.sin(u * (5 + i) + ph) * math.sin(u * 2.3 + ph * 0.5))
            yy -= 50 * t * math.exp(-((u - (0.2 + 0.6 * ((i * 0.37) % 1))) / 0.08) ** 2)
            pts.append((x, yy))
        line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        b.append(f'<path d="{line}L{W + 10} {H}L-10 {H}Z" fill="{mix(pal["low"], pal["deep"], t)}"/>')
        b.append(f'<path class="w" pathLength="1" style="animation-delay:{.2 + i * .15:.2f}s" d="{line}" fill="none" '
                 f'stroke="{pal["ink"]}" stroke-width="{0.7 + t:.2f}" stroke-opacity="{0.35 + 0.65 * t:.2f}"/>')
    b.append(glow_text("THANKS FOR READING · TEŞEKKÜRLER", W / 2, 34, 20, 11.5, 6, 1.8, pal, gid, "middle"))
    s, _ = text("SEE YOU AT THE NEXT COMMIT →", W / 2, 74, 8, 5, 2.8, 1.1, pal["dim"], "middle"); b.append(s)
    b.append(frame(W, H, 10, 1, pal["ink"]))
    b.append(guse)
    return svg(W, H, "Thanks for reading", "Closing scene: an engraved sun rises over layered hills at dawn while the stars fade. Thanks for reading.",
               "".join(b), dd)


def main() -> None:
    d = json.loads((ROOT / "data" / "live.json").read_text(encoding="utf-8"))
    jobs = [("card-codex-history.svg", codex_card), ("card-tokenbar.svg", tokenbar_card),
            ("card-tupte-sen.svg", tupte_card), ("card-bitirme.svg", bitirme_card),
            ("opensource.svg", solar), ("footer.svg", sunrise)]
    for pal in THEMES:
        for name, fn in jobs:
            p = _out(pal, name)
            p.write_text(fn(pal, d), encoding="utf-8")
            print(f"{pal['name']:5} {name:24} {p.stat().st_size / 1024:6.1f} KB")
    # the planet header and the stats card are drawn in blue/cream: recolour them for light mode
    for name in ("header.svg", "live.svg"):
        src = ROOT / "assets" / name
        if src.exists():
            _out(LIGHT, name).write_text(swap_theme(src.read_text(encoding="utf-8"), LIGHT), encoding="utf-8")


if __name__ == "__main__":
    main()
