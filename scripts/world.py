"""Shared look for every profile image: palettes, sky, stars, card shell.

Two themes: `dark` is cream ink on a night-blue sky, `light` turns it into
blue ink on warm paper. Every scene takes a palette, so each image is drawn
twice and README.md picks one with prefers-color-scheme.
"""
from __future__ import annotations

import random
import re

from build_svgs import BLUE, INK, INK_DIM, frame, grain, svg, text, text_width

DARK = {
    "name": "dark", "top": "#06106B", "mid": "#1430E0", "low": "#5A74FF", "deep": "#050C55",
    "base": BLUE, "ink": INK, "dim": INK_DIM, "dawn": "#F4EEDC",
    "acc": ["#FF8A7A", "#C8FF6A", "#7AE7FF", "#FFD36A"],
}
LIGHT = {
    "name": "light", "top": "#FBF8EF", "mid": "#F1EAD7", "low": "#DCD2B6", "deep": "#E8DFC6",
    "base": "#F4EEDC", "ink": "#1E3BFF", "dim": "#6F80D8", "dawn": "#FFFFFF",
    "acc": ["#E5533D", "#5E9A12", "#1597C2", "#D99A12"],
}
THEMES = (DARK, LIGHT)


def mix(a: str, b: str, t: float) -> str:
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    t = max(0.0, min(1.0, t))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def swap_theme(svg_text: str, pal: dict) -> str:
    """Recolour an image drawn with the original blue/cream constants."""
    table = {BLUE.upper(): pal["base"], INK.upper(): pal["ink"], INK_DIM.upper(): pal["dim"], "#1428C8": pal["deep"]}
    return re.sub(r"#[0-9A-Fa-f]{6}\b", lambda m: table.get(m.group(0).upper(), m.group(0)), svg_text)


CSS = (
    "<style>"
    ".w{stroke-dasharray:1 1;stroke-dashoffset:1;animation:draw 2.4s cubic-bezier(.65,0,.25,1) forwards}"
    "@keyframes draw{to{stroke-dashoffset:0}}"
    ".tw{animation:tw ease-in-out infinite alternate}@keyframes tw{from{opacity:.15}to{opacity:1}}"
    ".pulse{animation:pulse 2.4s ease-in-out infinite}@keyframes pulse{50%{opacity:.25}}"
    ".fade{opacity:0;animation:fade 1s forwards}@keyframes fade{to{opacity:1}}"
    ".run{stroke-dasharray:.08 .92;stroke-dashoffset:1;animation:run linear infinite}"
    "@keyframes run{to{stroke-dashoffset:0}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}.w{stroke-dashoffset:0}.fade{opacity:1}}"
    "</style>"
)


def defs(pal: dict, gid: str, extra: str = "") -> tuple[str, str]:
    gdefs, guse = grain(gid, 0.1 if pal["name"] == "dark" else 0.05)
    d = CSS + gdefs + (
        f'<linearGradient id="sky{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{pal["top"]}"/>'
        f'<stop offset="1" stop-color="{pal["mid"]}"/></linearGradient>'
        f'<radialGradient id="glow{gid}"><stop offset="0" stop-color="{pal["ink"]}" stop-opacity=".5"/>'
        f'<stop offset=".4" stop-color="{pal["ink"]}" stop-opacity=".12"/><stop offset="1" stop-color="{pal["ink"]}" stop-opacity="0"/></radialGradient>'
        f'<filter id="bloom{gid}" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="2.6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    ) + extra
    return d, guse


def stars(pal: dict, w: float, h: float, n: int, seed: int, y0: float = 0) -> str:
    rnd = random.Random(seed)
    still, blink = [], []
    for i in range(n):
        x, y = rnd.uniform(8, w - 8), rnd.uniform(y0 + 8, h - 8)
        s = rnd.choice([1, 1, 1, 1.4, 2])
        dot = f'<rect x="{x:.0f}" y="{y:.0f}" width="{s}" height="{s}"'
        if i % 4 == 0:
            blink.append(f'{dot} class="tw" style="animation-duration:{rnd.uniform(1.6, 4.5):.1f}s;animation-delay:-{rnd.uniform(0, 4):.1f}s"/>')
        else:
            still.append(f'{dot} opacity="{rnd.uniform(.2, .7):.2f}"/>')
    op = "1" if pal["name"] == "dark" else ".35"
    return f'<g fill="{pal["ink"]}" opacity="{op}">{"".join(still)}{"".join(blink)}</g>'


def glow_text(s: str, x, y, h, w, tr, sw, pal, gid, anchor="start", cls="w") -> str:
    t, _ = text(s, x, y, h, w, tr, sw, pal["ink"], anchor)
    t = t.replace('<path d=', f'<path class="{cls}" pathLength="1" d=', 1).replace('<g fill=', '<g class="fade" style="animation-delay:1.6s" fill=', 1)
    return f'<g filter="url(#bloom{gid})">{t}</g>'


def stats_line(st: dict, extra: list[str] | None = None) -> str:
    bits = list(extra or [])
    if st.get("release"):
        bits.append(str(st["release"]).upper())
    if st.get("ci") == "success":
        bits.append("CI PASSING")
    elif st.get("ci"):
        bits.append("CI " + str(st["ci"]).upper())
    if st.get("commits"):
        bits.append(f"{st['commits']} COMMIT" + ("" if st["commits"] == 1 else "S"))
    n = st.get("stars", 0)
    bits.append(f"{n} STAR" + ("" if n == 1 else "S"))
    if st.get("pushed"):
        bits.append("PUSHED " + st["pushed"].replace("-", "."))
    return " · ".join(bits)


def card(pal: dict, gid: str, num: str, kicker: str, title: list[str], lines: list[str], stat: str,
         art: str, art_defs: str = "", title_desc: tuple[str, str] = ("", "")) -> str:
    """620x360 project card: sky, stars, art on the right, glowing name on the left."""
    W, H = 620, 360
    d, guse = defs(pal, gid, art_defs + f'<clipPath id="in{gid}"><rect x="13" y="13" width="{W - 26}" height="{H - 26}"/></clipPath>')
    b = [f'<rect width="{W}" height="{H}" fill="url(#sky{gid})"/>', stars(pal, W, H, 46, sum(map(ord, gid))),
         f'<g clip-path="url(#in{gid})">{art}</g>']
    # left side veil so the words stay readable over the art
    b.append(f'<linearGradient id="veil{gid}" x1="0" x2="1"><stop offset=".35" stop-color="{pal["top"]}" stop-opacity=".85"/>'
             f'<stop offset="1" stop-color="{pal["top"]}" stop-opacity="0"/></linearGradient>'
             f'<rect x="13" y="60" width="330" height="{H - 120}" fill="url(#veil{gid})"/>')
    b.append(frame(W, H, 12, 1, pal["ink"]))
    s, _ = text(num, 34, 34, 9, 5.8, 3, 1.3, pal["ink"]); b.append(s)
    s, _ = text(kicker, W - 34, 34, 9, 5.8, 3, 1.1, pal["ink"], "end"); b.append(s)
    b.append(f'<path d="M34 56H{W - 34}" stroke="{pal["ink"]}" stroke-width="0.9" opacity="0.5"/>')
    y = 82
    for ln in title:
        b.append(glow_text(ln, 36, y, 56, 23, 8.5, 2.3, pal, gid))
        y += 74
    y += 2
    for i, ln in enumerate(lines):
        s, _ = text(ln, 36, y, 8, 5.1, 2.7, 1.15, pal["ink"] if i == 0 else pal["dim"]); b.append(s)
        y += 18
    b.append(f'<rect x="13" y="{H - 58}" width="{W - 26}" height="45" fill="{pal["top"]}" opacity=".88"/>')
    b.append(f'<path d="M34 {H - 58}H{W - 34}" stroke="{pal["ink"]}" stroke-width="0.9" opacity="0.5"/>')
    b.append(f'<rect class="pulse" x="34" y="{H - 41}" width="6" height="6" fill="{pal["ink"]}"/>')
    s, _ = text(stat, 48, H - 42, 7.5, 4.8, 2.6, 1.1, pal["ink"]); b.append(s)
    s, _ = text("OPEN →", W - 34, H - 42, 8, 5, 2.8, 1.3, pal["ink"], "end"); b.append(s)
    b.append(guse)
    return svg(W, H, title_desc[0], title_desc[1], "".join(b), d)


__all__ = ["DARK", "LIGHT", "THEMES", "mix", "swap_theme", "defs", "stars", "glow_text", "stats_line", "card",
           "text", "text_width", "frame", "svg"]
