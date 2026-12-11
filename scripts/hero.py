"""Cinematic hero: a year of contributions as a night mountain range.

The name stands huge behind the ridges, an engraved sun rises behind it,
stars blink, and light pulses race along the nearest ridges. Every week is
one ridge line (oldest at the back); every active day lifts a peak.

    python scripts/hero.py      (run after scripts/live_data.py)
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from build_svgs import engraved_sphere, grain, rays, svg, text, text_width, _simplify
from world import THEMES

ROOT = Path(__file__).resolve().parent.parent
W, H = 1280, 640
SKY_TOP, SKY_MID, SKY_LOW = "#06106B", "#1430E0", "#5A74FF"
DEEP = "#050C55"


def _mix(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


CSS = (
    "<style>"
    ".w{stroke-dasharray:1 1;stroke-dashoffset:1;animation:draw 2.6s cubic-bezier(.65,0,.25,1) forwards}"
    ".r{stroke-dasharray:1 1;stroke-dashoffset:1;animation:draw 1.6s cubic-bezier(.4,0,.2,1) forwards}"
    "@keyframes draw{to{stroke-dashoffset:0}}"
    ".rise{transform:translateY(170px);animation:rise 5s cubic-bezier(.2,.7,.2,1) .3s forwards}"
    "@keyframes rise{to{transform:translateY(0)}}"
    ".spin{transform-box:view-box;animation:spin 200s linear infinite}"
    "@keyframes spin{to{transform:rotate(360deg)}}"
    ".p{stroke-dasharray:.07 .93;stroke-dashoffset:1;animation:run linear infinite;opacity:0}"
    "@keyframes run{0%{stroke-dashoffset:1;opacity:0}6%{opacity:1}94%{opacity:1}100%{stroke-dashoffset:0;opacity:0}}"
    ".tw{animation:tw ease-in-out infinite alternate}"
    "@keyframes tw{from{opacity:.15}to{opacity:1}}"
    ".fade{opacity:0;animation:fade 1.2s forwards}"
    "@keyframes fade{to{opacity:1}}"
    ".pulse{animation:pulse 2.4s ease-in-out infinite}"
    "@keyframes pulse{50%{opacity:.2}}"
    "@media (prefers-reduced-motion:reduce){.w,.r{stroke-dashoffset:0;animation:none}"
    ".rise{transform:none;animation:none}.spin,.tw,.pulse{animation:none}.p{display:none}.fade{opacity:1;animation:none}}"
    "</style>"
)


def hero(d: dict, pal: dict) -> str:
    INK, DIM = pal["ink"], pal["dim"]
    SKY_TOP, SKY_MID, SKY_LOW, DEEP = pal["top"], pal["mid"], pal["low"], pal["deep"]
    cal = d.get("calendar") or []
    n = len(cal)
    gdefs, guse = grain("gh", 0.12 if pal["name"] == "dark" else 0.05)
    defs = CSS + gdefs + (
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{SKY_TOP}"/><stop offset=".55" stop-color="{SKY_MID}"/>'
        f'<stop offset="1" stop-color="{SKY_LOW}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{INK}" stop-opacity=".55"/>'
        f'<stop offset=".35" stop-color="{INK}" stop-opacity=".16"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>'
        '<filter id="bloom" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']

    # stars
    rnd = random.Random(42)
    still, blink = [], []
    for i in range(190):
        x, y = rnd.uniform(20, W - 20), rnd.uniform(64, 330) ** 1.0
        s = rnd.choice([1, 1, 1, 1.4, 1.4, 2, 2.6])
        dot = f'<rect x="{x:.0f}" y="{y:.0f}" width="{s}" height="{s}"'
        if i % 5 == 0:
            blink.append(f'{dot} class="tw" style="animation-duration:{rnd.uniform(1.6, 4.5):.1f}s;animation-delay:-{rnd.uniform(0, 4):.1f}s"/>')
        else:
            still.append(f'{dot} opacity="{rnd.uniform(.25, .8):.2f}"/>')
    b.append(f'<g fill="{INK}">{"".join(still)}{"".join(blink)}</g>')
    # a shooting star every 11 s
    b.append(f'<g opacity="0"><path d="M0 0L-120 -26" stroke="{INK}" stroke-width="1.6" stroke-linecap="round"/>'
             '<animateTransform attributeName="transform" type="translate" values="260 70;560 135;560 135" keyTimes="0;.07;1" dur="11s" begin="4s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;.02;.07;1" dur="11s" begin="4s" repeatCount="indefinite"/></g>')

    # sun rising behind everything
    cx, cy, r = 905, 300, 118
    sun = [f'<circle cx="{cx}" cy="{cy}" r="{r * 3.2}" fill="url(#glow)"/>',
           f'<g class="spin" style="transform-origin:{cx}px {cy}px">{rays(cx, cy, r + 16, r * 2.9, 144, 0.7, INK, 0.3)}'
           f'{rays(cx, cy, r + 16, r + 40, 288, 0.8, INK, 0.65)}</g>',
           f'<circle cx="{cx}" cy="{cy}" r="{r + 6}" fill="{SKY_MID}"/>',
           engraved_sphere(cx, cy, r, 4.0, seed=5, color=INK),
           f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="1.4"/>']
    b.append(f'<g class="rise">{"".join(sun)}</g>')

    # the name, huge, behind the mountains
    nh, nw, ntr = 138, 66, 24
    name = "CEMIL CAN ÖZ"
    s, adv = text(name, W / 2, 112, nh, nw, ntr, 3.2, INK, "middle")
    s = s.replace('<path d=', '<path class="w" pathLength="1" d=', 1).replace('<g fill=', '<g class="fade" style="animation-delay:2s" fill=', 1)
    b.append(f'<g filter="url(#bloom)">{s}</g>')

    # ridges
    x0, x1 = -10, W + 10
    y_back, y_front = 318, 580
    cmax = max((c for w in cal for c in w["days"]), default=1) or 1
    rows = []
    for i, wk in enumerate(cal):
        t = i / max(1, n - 1)
        p = t ** 1.35                                   # perspective: rows bunch up at the back
        base = y_back + (y_front - y_back) * p
        scale = 0.32 + 0.68 * p
        rr = random.Random(500 + i)
        peaks = []
        for k, c in enumerate(wk["days"]):
            if c > 0:
                a = 270 * scale * (c / cmax) ** 0.5
                pcx = x0 + (x1 - x0) * (k + 0.1 + 0.8 * rr.random()) / 7
                sg = (x1 - x0) * (0.022 + 0.045 * math.sqrt(c / cmax))
                peaks.append((a, pcx, sg))
        pts = []
        steps = 280
        for j in range(steps + 1):
            u = j / steps
            x = x0 + (x1 - x0) * u
            terrain = (math.sin(u * 5.1 + t * 2.3 + 1.0) * 0.5 + math.sin(u * 11.7 - t * 3.1 + 2.0) * 0.3
                       + math.sin(u * 23.0 + t * 5.0) * 0.12 + 0.9) * 26 * scale
            hill = 0.0
            for a, pcx, sg in peaks:
                q = abs(x - pcx) / sg
                # sharp summit, wide shoulders, a little rocky detail
                hill += a * (0.55 * math.exp(-q * 1.6) + 0.45 * math.exp(-q * q)) * (1 + 0.09 * math.sin(x * 0.21 + i))
            pts.append((x, base - terrain - hill))
        pts = _simplify(pts, 0.12)
        rows.append(("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts), base, t, peaks, wk, pts))

    for i, (line, base, t, peaks, wk, _) in enumerate(rows):
        fill = _mix(SKY_LOW, DEEP, t ** 0.7)
        b.append(f'<path d="{line}L{x1} {H}L{x0} {H}Z" fill="{fill}"/>')
        b.append(f'<path class="r" pathLength="1" style="animation-delay:{0.4 + i * 0.05:.2f}s" d="{line}" fill="none" '
                 f'stroke="{INK}" stroke-opacity="{0.28 + 0.72 * t:.2f}" stroke-width="{0.6 + 1.3 * t:.2f}" stroke-linejoin="round"/>')

    # light pulses racing along the nearest ridges
    pr = random.Random(9)
    pulses = []
    for line, base, t, peaks, wk, _ in rows[-9:]:
        dur = pr.uniform(5, 9)
        pulses.append(f'<path class="p" pathLength="1" style="animation-duration:{dur:.1f}s;animation-delay:{3 + pr.uniform(0, 5):.1f}s" '
                      f'd="{line}" fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>')
    b.append(f'<g filter="url(#bloom)">{"".join(pulses)}</g>')

    # busiest week marker
    if rows:
        bi = max(range(n), key=lambda i: sum(rows[i][4]["days"]))
        line, base, t, peaks, wk, pts = rows[bi]
        if peaks:
            a, pcx, sg = max(peaks)
            pcx, py = min((p for p in pts if abs(p[0] - pcx) < sg), key=lambda p: p[1])
            py -= 10
            l1 = f"SUMMIT · {sum(wk['days'])} CONTRIBUTIONS"
            l2 = "WEEK OF " + wk["start"].replace("-", ".")
            lx, ly = pcx - 46, py + 34
            lw = max(text_width(l1, 5.4, 2.8), text_width(l2, 4.8, 2.6))
            b.append(f'<g class="fade" style="animation-delay:4.5s">'
                     f'<rect x="{lx - lw - 10:.1f}" y="{ly - 9:.1f}" width="{lw + 20:.1f}" height="38" fill="{DEEP}" opacity=".82"/>'
                     f'<path d="M{pcx:.1f} {py:.1f}L{lx + 10:.1f} {ly + 10:.1f}" fill="none" stroke="{INK}" stroke-width="1"/>'
                     f'<circle cx="{pcx:.1f}" cy="{py:.1f}" r="3.4" fill="{DEEP}" stroke="{INK}" stroke-width="1.5"/>')
            s1, _ = text(l1, lx, ly - 2, 8.5, 5.4, 2.8, 1.3, INK, "end")
            s2, _ = text(l2, lx, ly + 14, 7.5, 4.8, 2.6, 1, DIM, "end")
            b.append(s1 + s2 + "</g>")

    # top and bottom bars
    b.append(f'<rect x="0" y="{H - 56}" width="{W}" height="56" fill="{DEEP}"/>')
    b.append(f'<path d="M36 {H - 56}H{W - 36}" stroke="{INK}" stroke-width="0.9" opacity="0.5"/>')
    s, _ = text("BUILD USEFUL THINGS.", 36, H - 38, 14, 9, 4.4, 1.6, INK); b.append(s)
    s, _ = text("C# · .NET · WPF · PYTHON · JS · KOTLIN — LOCAL TOOLS FOR AI-ASSISTED WORK", W - 36, H - 35, 8.5, 5.4, 2.8, 1.1, DIM, "end"); b.append(s)
    s, _ = text("COMPUTER ENGINEERING · TR / EN", 36, 30, 9, 5.8, 3, 1.2, INK); b.append(s)
    lbl = f"{d.get('total', 0)} CONTRIBUTIONS · {n} WEEKS · UPDATED {d['updated']}"
    lw = text_width(lbl, 5.8, 3)
    b.append(f'<rect class="pulse" x="{W - 36 - lw - 16:.1f}" y="31" width="7" height="7" fill="{INK}"/>')
    s, _ = text(lbl, W - 36, 30, 9, 5.8, 3, 1.2, INK, "end"); b.append(s)
    b.append(guse)
    return svg(W, H, "Cemil Can Öz — Build useful things.",
               f"Animated night poster: the name Cemil Can Öz stands huge behind a mountain range made from {d.get('total', 0)} "
               f"GitHub contributions over {n} weeks (one ridge per week, one peak per active day). An engraved sun rises "
               "behind it, stars blink, and light pulses run along the nearest ridges.",
               "".join(b), defs)


def main() -> None:
    d = json.loads((ROOT / "data" / "live.json").read_text(encoding="utf-8"))
    for pal in THEMES:
        out = ROOT / "assets" / ("light" if pal["name"] == "light" else "") / "hero.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(hero(d, pal), encoding="utf-8")
        print(f"{pal['name']:5} hero.svg {out.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
