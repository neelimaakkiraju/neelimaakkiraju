#!/usr/bin/env python3
"""Generate the "Aurora Orbit" README artwork.

Every asset is a self-contained SVG: text is converted to outlines (no web fonts,
no <text>), motion is CSS keyframes only, and each animated file switches its motion
off under prefers-reduced-motion. Run:

    FONT_DIR=/path/to/fonts python3 assets/readme/_src/build.py

FONT_DIR must hold the fontsource WOFF2 files listed in FONTS below
(npm i @fontsource/sora @fontsource/jetbrains-mono, then point at their files/).
"""
import io
import json
import math
import os
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
FONT_DIR = os.environ.get("FONT_DIR", "")
ICONS = json.load(open(os.path.join(HERE, "icons.json")))

FONTS = {
    "display": "sora-latin-600-normal.woff2",
    "bold": "sora-latin-700-normal.woff2",
    "body": "sora-latin-400-normal.woff2",
    "medium": "sora-latin-500-normal.woff2",
    "mono": "jetbrains-mono-latin-500-normal.woff2",
    "monob": "jetbrains-mono-latin-600-normal.woff2",
}

# ───────────────────────────── palette ─────────────────────────────
THEMES = {
    "dark": dict(
        ink="#0B0A14", panel="#110F1C", raised="#1A1729", line="#272339", line2="#3A3456",
        text="#F4F2FA", text2="#BDB7D2", text3="#8F88AA",
        violet="#A78BFA", pink="#F472B6", cyan="#22D3EE", mint="#34D399", mintText="#34D399",
        accentText="#C4B5FD", glowA="#8B5CF6", glowB="#EC4899", glowC="#06B6D4",
        glowOp="0.30", gridOp="0.06", edge="#FFFFFF", edgeOp="0.10", chipBorder="#3A3456",
    ),
    "light": dict(
        ink="#FBFAFF", panel="#F8F7FD", raised="#EFECF8", line="#DDD8EC", line2="#C6BFDD",
        text="#16121F", text2="#3D3752", text3="#5D5775",
        violet="#7C3AED", pink="#DB2777", cyan="#0891B2", mint="#059669", mintText="#047857",
        accentText="#6D28D9", glowA="#A78BFA", glowB="#F9A8D4", glowC="#67E8F9",
        glowOp="0.38", gridOp="0.10", edge="#FFFFFF", edgeOp="0.9", chipBorder="#C6BFDD",
    ),
}

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
EASE = "cubic-bezier(.37,0,.63,1)"


# ───────────────────────────── fonts ─────────────────────────────
class Font:
    def __init__(self, key, path):
        tt = TTFont(path)
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        data = buf.getvalue()
        self.key = key
        self.tt = TTFont(io.BytesIO(data))
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data))
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self._paths = {}

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": True})
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if info.codepoint == 0:
                sys.exit(f"missing glyph in {self.key}: {text!r}")
            out.append((info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset))
        return out

    def path(self, gid):
        if gid not in self._paths:
            pen = SVGPathPen(self.gs, lambda v: f"{round(v)}")
            self.gs[self.order[gid]].draw(pen)
            self._paths[gid] = pen.getCommands()
        return self._paths[gid]

    def width(self, text, size, ls=0.0):
        s = size / self.upem
        g = self.shape(text)
        return sum(a for _, a, _, _ in g) * s + ls * (len(g) - 1)


F = {}


def load_fonts():
    if not FONT_DIR:
        sys.exit("set FONT_DIR to the folder with the WOFF2 files")
    for k, name in FONTS.items():
        F[k] = Font(k, os.path.join(FONT_DIR, name))


# ───────────────────────────── document ─────────────────────────────
class Doc:
    def __init__(self, w, h, title, desc, t):
        self.w, self.h, self.title, self.desc, self.t = w, h, title, desc, t
        self.defs, self.css, self.body = [], [], []
        self.glyphs = {}
        self.uid = 0

    def id(self, p="i"):
        self.uid += 1
        return f"{p}{self.uid}"

    def add(self, s):
        self.body.append(s)
        return self

    def text(self, font, text, size, x, y, fill, ls=0.0, anchor="start", cls=None, attrs=""):
        f = F[font]
        s = size / f.upem
        w = f.width(text, size, ls)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        uses, cx = [], 0.0
        lsu = ls / s
        for gid, adv, xo, yo in f.shape(text):
            gk = f"{font[0]}{font[-1]}{gid}"
            d = f.path(gid)
            if d:
                if gk not in self.glyphs:
                    self.glyphs[gk] = d
                uses.append(f'<use href="#{gk}" x="{round(cx + xo, 1)}"/>')
            cx += adv + lsu
        c = f' class="{cls}"' if cls else ""
        glyphs = (f'<g transform="translate({round(x, 2)} {round(y, 2)}) '
                  f'scale({round(s, 6)} {round(-s, 6)})">{"".join(uses)}</g>')
        if fill == "AURORA":
            cid = self.id("tc")
            tr = f'transform="translate({round(x, 2)} {round(y, 2)}) scale({round(s, 6)} {round(-s, 6)})"'
            self.defs.append(f'<clipPath id="{cid}">{"".join(u.replace("<use ", f"<use {tr} ") for u in uses)}</clipPath>')
            grad = aurora(self, x, 0, x + w, 0)
            return (f'<g{c} {attrs}><g clip-path="url(#{cid})"><rect x="{x - 2:.1f}" y="{y - size * 1.1:.1f}" '
                    f'width="{w + 4:.1f}" height="{size * 1.5:.1f}" fill="{grad}"/></g></g>'), w
        return (f'<g{c} fill="{fill}" {attrs}>{glyphs}</g>'), w

    def render(self):
        g = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        css = "".join(self.css)
        style = f"<style>{css}{REDUCED}</style>" if css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
                f'<defs>{g}{"".join(self.defs)}</defs>{style}{"".join(self.body)}</svg>')


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def aurora(doc, x1, y1, x2, y2, gid=None, op=1):
    gid = gid or doc.id("au")
    t = doc.t
    doc.defs.append(
        f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
        f'<stop offset="0" stop-color="{t["violet"]}" stop-opacity="{op}"/>'
        f'<stop offset=".5" stop-color="{t["pink"]}" stop-opacity="{op}"/>'
        f'<stop offset="1" stop-color="{t["cyan"]}" stop-opacity="{op}"/></linearGradient>')
    return f"url(#{gid})"


def glow(doc, color, op):
    gid = doc.id("gl")
    doc.defs.append(f'<radialGradient id="{gid}"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/>'
                    f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    return f"url(#{gid})"


def rr_path(x, y, w, h, r):
    """Rounded-rect path starting top-centre, clockwise (for border-light dash)."""
    return (f"M{x + w / 2} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}"
            f"A{r} {r} 0 0 1 {x + w - r} {y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}"
            f"A{r} {r} 0 0 1 {x + r} {y}Z")


def rr_len(w, h, r):
    return 2 * (w - 2 * r) + 2 * (h - 2 * r) + 2 * math.pi * r


def panel(doc, w, h, r, glows=True, grid=True, border_light=True, light_dur=18, base=None):
    """Glass panel: base, dot grid, drifting glows, hairline, catching top edge, travelling light."""
    t = doc.t
    clip = doc.id("cp")
    doc.defs.append(f'<clipPath id="{clip}"><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}"/></clipPath>')
    out = [f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="{base or t["ink"]}"/>']
    inner = []
    if grid:
        pid = doc.id("pt")
        doc.defs.append(f'<pattern id="{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
                        f'<circle cx="1.5" cy="1.5" r="1" fill="{t["text"]}" opacity="{t["gridOp"]}"/></pattern>')
        inner.append(f'<rect width="{w}" height="{h}" fill="url(#{pid})"/>')
    if glows:
        doc.css.append("@keyframes drA{0%,100%{transform:translate(0,0)}50%{transform:translate(60px,24px)}}"
                       "@keyframes drB{0%,100%{transform:translate(0,0)}50%{transform:translate(-50px,-30px)}}"
                       f".drA{{animation:drA 28s {EASE} infinite}}.drB{{animation:drB 34s {EASE} infinite}}")
        for (cx, cy, rad, col, cls) in glows if isinstance(glows, list) else [
                (w * 0.12, h * 0.05, h * 0.9, t["glowA"], "drA"),
                (w * 0.88, h * 0.95, h * 0.9, t["glowC"], "drB")]:
            inner.append(f'<g class="{cls}"><circle cx="{cx}" cy="{cy}" r="{rad}" fill="{glow(doc, col, t["glowOp"])}"/></g>')
    out.append(f'<g clip-path="url(#{clip})">{"".join(inner)}</g>')
    eg = doc.id("eg")
    doc.defs.append(f'<linearGradient id="{eg}" x1="0" y1="0" x2="0" y2="1">'
                    f'<stop offset="0" stop-color="{t["edge"]}" stop-opacity="{t["edgeOp"]}"/>'
                    f'<stop offset=".25" stop-color="{t["edge"]}" stop-opacity="0"/></linearGradient>')
    out.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="{t["line"]}"/>')
    out.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="url(#{eg})" opacity=".5"/>')
    if border_light:
        L = rr_len(w - 1, h - 1, r)
        seg = min(220, L * 0.18)
        k = doc.id("bl")
        doc.css.append(f"@keyframes {k}{{to{{stroke-dashoffset:{-L:.0f}}}}}"
                       f".{k}{{stroke-dasharray:{seg:.0f} {L - seg:.0f};animation:{k} {light_dur}s linear infinite}}")
        out.append(f'<path class="{k}" d="{rr_path(0.5, 0.5, w - 1, h - 1, r)}" fill="none" '
                   f'stroke="{aurora(doc, 0, 0, w, h)}" stroke-width="1.5" stroke-linecap="round"/>')
    return "".join(out)


# ───────────────────────────── icons (24-unit monoline) ─────────────────────────────
ICON = {
    "spark": "M12 2.5l2.2 6.6 6.6 2.4-6.6 2.4L12 20.5l-2.2-6.6-6.6-2.4 6.6-2.4z",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z",
    "mail": "M3.5 6.5h17v11h-17zM3.8 7l8.2 6.2L20.2 7",
    "doc": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "layers": "M12 3l9 5-9 5-9-5zM3 12.5l9 5 9-5M3 16.5l9 5 9-5",
    "gauge": "M4.5 17.5a8.5 8.5 0 1 1 15 0M12 13l4.2-4.2M12 13m-1.6 0a1.6 1.6 0 1 0 3.2 0 1.6 1.6 0 1 0-3.2 0",
    "a11y": "M12 4.2m-1.7 0a1.7 1.7 0 1 0 3.4 0 1.7 1.7 0 1 0-3.4 0M5 8.5l7 1.5 7-1.5M12 10v4.5M12 14.5l-3.5 6M12 14.5l3.5 6",
    "code": "M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15",
    "rocket": "M13.5 4.5c3.5-1.5 6-1 6-1s.5 2.5-1 6l-6 6-5-5zM8.5 10.5l-4 .5 3-3.5 3 .2M13.5 15.5l-.5 4 3.5-3-.2-3M6 18l-2 2",
    "bolt": "M13 2.5L5 13.5h6l-1 8 8-11h-6z",
    "chart": "M4 20h16M7 16v-5M12 16V6M17 16v-8",
    "check": "M5 12.5l4.5 4.5L19 7.5",
    "star": "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6-5.3-3-5.3 3 1.2-6L3.4 9.3l6-.7z",
    "arrow": "M7 17L17 7M9 7h8v8",
}


def icon(name, x, y, size, stroke, width=1.8, fill="none", cls=None):
    s = size / 24
    c = f' class="{cls}"' if cls else ""
    return (f'<g{c} transform="translate({x} {y}) scale({s})"><path d="{ICON[name]}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width / s * s}" stroke-linecap="round" stroke-linejoin="round" '
            f'vector-effect="non-scaling-stroke"/></g>')


# ───────────────────────────── emblem ─────────────────────────────
def emblem(doc, cx, cy, R=150, labels=True):
    """Aurora Orbit: tick ring, three tilted orbits with travelling nodes, spark core with heartbeat."""
    t = doc.t
    css = doc.css
    css.append("@keyframes spin{to{transform:rotate(360deg)}}@keyframes spinr{to{transform:rotate(-360deg)}}"
               "@keyframes beat{0%{transform:scale(1);opacity:.7}100%{transform:scale(3.2);opacity:0}}"
               "@keyframes lab{0%,100%{opacity:.45}12%,30%{opacity:1}42%{opacity:.45}}"
               "@keyframes core{0%,100%{transform:scale(1)}50%{transform:scale(1.08)}}")
    o = [f'<g transform="translate({cx} {cy})">']
    # tick ring
    ticks = []
    for i in range(96):
        a = i * 2 * math.pi / 96
        l = 9 if i % 8 == 0 else 4
        r1, r2 = R, R - l
        ticks.append(f"M{R * math.cos(a):.1f} {R * math.sin(a):.1f}L{r2 * math.cos(a):.1f} {r2 * math.sin(a):.1f}")
    o.append(f'<g style="animation:spin 240s linear infinite"><path d="{"".join(ticks)}" stroke="{t["line2"]}" '
             f'stroke-width="1.2" stroke-linecap="round" fill="none"/></g>')
    # inner ring with travelling arc
    r2 = R - 30
    C = 2 * math.pi * r2
    k = doc.id("ar")
    css.append(f"@keyframes {k}{{to{{stroke-dashoffset:{-C:.0f}}}}}.{k}{{stroke-dasharray:{C * .22:.0f} {C * .78:.0f};"
               f"animation:{k} 12s linear infinite}}")
    o.append(f'<circle r="{r2}" fill="none" stroke="{t["line"]}"/>')
    o.append(f'<circle class="{k}" r="{r2}" fill="none" stroke="{aurora(doc, -r2, -r2, r2, r2)}" stroke-width="2.4" '
             f'stroke-linecap="round" transform="rotate(-90)"/>')
    # orbits
    rx, ry = R - 44, (R - 44) * 0.36
    cols = [t["violet"], t["pink"], t["cyan"]]
    for i, (tilt, dur) in enumerate([(-30, 7.5), (30, 9.5), (90, 11.5)]):
        o.append(f'<g transform="rotate({tilt})">')
        o.append(f'<ellipse rx="{rx:.1f}" ry="{ry:.1f}" fill="none" stroke="{t["line2"]}" stroke-width="1"/>')
        kx, ky = doc.id("nx"), doc.id("ny")
        css.append(f"@keyframes {kx}{{from{{transform:translateX({-rx:.1f}px)}}to{{transform:translateX({rx:.1f}px)}}}}"
                   f"@keyframes {ky}{{from{{transform:translateY({-ry:.1f}px)}}to{{transform:translateY({ry:.1f}px)}}}}"
                   f".{kx}{{animation:{kx} {dur / 2}s {EASE} infinite alternate}}"
                   f".{ky}{{animation:{ky} {dur / 2}s {EASE} infinite alternate;animation-delay:-{dur / 4}s}}")
        o.append(f'<g class="{kx}" style="animation-delay:-{i * 1.3}s"><g class="{ky}" style="animation-delay:-{dur / 4 + i * 1.3}s">'
                 f'<circle r="11" fill="{glow(doc, cols[i], .55)}"/><circle r="4.2" fill="{cols[i]}"/>'
                 f'<circle r="1.6" fill="#fff"/></g></g></g>')
    # core
    o.append(f'<circle r="46" fill="{glow(doc, t["glowA"], .55)}"/>')
    for d in (0, 1.5):
        o.append(f'<g><circle r="20" fill="none" stroke="{t["violet"]}" stroke-width="1.2" '
                 f'style="transform-box:fill-box;transform-origin:center;animation:beat 3s ease-out infinite;animation-delay:{d}s"/></g>')
    o.append(f'<g style="animation:core 3s {EASE} infinite"><circle r="21" fill="{t["raised"]}" stroke="{aurora(doc, -21, -21, 21, 21)}" stroke-width="1.5"/>'
             f'<g style="animation:spin 20s linear infinite"><g transform="translate(-13 -13) scale(1.0833)">'
             f'<path d="{ICON["spark"]}" fill="{aurora(doc, 0, 0, 24, 24)}"/></g></g></g>')
    o.append("</g>")
    if labels:
        items = [("UI", -90), ("AI", 30), ("PERF", 150)]
        for i, (lab, ang) in enumerate(items):
            a = math.radians(ang)
            lx, ly = cx + (R + 18) * math.cos(a), cy + (R + 18) * math.sin(a) + 4
            s, _ = doc.text("monob", lab, 11, lx, ly, t["accentText"], ls=2.2, anchor="middle",
                            attrs=f'style="animation:lab 9s linear infinite;animation-delay:{i * 3}s"')
            o.append(s)
    return "".join(o)


# ───────────────────────────── assets ─────────────────────────────
NAME = "Neelima Akkiraju"
ROLE = "React & Next.js Specialist"
TAG = "Fast, accessible interfaces, amplified by AI"
META = "TYPESCRIPT · GRAPHQL · CORE WEB VITALS · WCAG 2.2"
STATUS = "Open to Frontend & AI roles"


def rise(doc):
    doc.css.append("@keyframes rise{from{opacity:0;transform:translateY(10px)}}"
                   ".r{animation:rise 1s cubic-bezier(.2,.7,.2,1) backwards}")


def status_pill(doc, x, y, text, size=13.5):
    t = doc.t
    tw = F["medium"].width(text, size)
    w = tw + 48
    doc.css.append("@keyframes halo{0%{transform:scale(1);opacity:.6}100%{transform:scale(3);opacity:0}}")
    s, _ = doc.text("medium", text, size, x + 34, y + 23, t["text"])
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="36" rx="18" fill="{t["mint"]}" fill-opacity=".10" '
            f'stroke="{t["mint"]}" stroke-opacity=".45"/>'
            f'<circle cx="{x + 18}" cy="{y + 18}" r="4" fill="{t["mint"]}" style="transform-box:fill-box;transform-origin:center;'
            f'animation:halo 2.4s ease-out infinite"/><circle cx="{x + 18}" cy="{y + 18}" r="4" fill="{t["mint"]}"/>{s}'), w


def shimmer_text(doc, font, text, size, x, y, fill):
    """Text with a light sweep that crosses it every few seconds."""
    t = doc.t
    s, w = doc.text(font, text, size, x, y, fill)
    cid = doc.id("sc")
    inner, _ = doc.text(font, text, size, x, y, "#000")
    doc.defs.append(f'<clipPath id="{cid}">{inner}</clipPath>')
    sg = doc.id("sg")
    doc.defs.append(f'<linearGradient id="{sg}" x1="0" y1="0" x2="1" y2="0">'
                    f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/>'
                    f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    doc.css.append(f"@keyframes sweep{{0%{{transform:translateX(-140px)}}35%,100%{{transform:translateX({w + 140:.0f}px)}}}}")
    sweep = (f'<g clip-path="url(#{cid})" opacity="{0.5 if t is THEMES["dark"] else 0.7}"><g style="animation:sweep 7s {EASE} infinite;animation-delay:2s">'
             f'<rect x="{x - 60}" y="{y - size}" width="90" height="{size * 1.4}" fill="url(#{sg})" transform="skewX(-18)"/></g></g>')
    return s + sweep, w


def fit(font, text, size, maxw, ls=0.0):
    w = F[font].width(text, size, ls)
    return size * min(1, maxw / w)


def hero(t, compact=False):
    if not compact:
        W, H = 840, 400
    else:
        W, H = 400, 640
    doc = Doc(W, H, f"{NAME}: Frontend Developer",
              f"{NAME}, frontend developer and AI-native engineer. {ROLE}. {TAG}. {STATUS}.", t)
    rise(doc)
    b = [panel(doc, W, H, 28, glows=[(W * 0.1, 0, 300, t["glowA"], "drA"), (W * 0.92, H, 320, t["glowC"], "drB"),
                                     (W * 0.75, H * 0.2, 220, t["glowB"], "drA")])]
    if not compact:
        b.append(emblem(doc, 650, 202, 148))
        x0, y = 56, 96
        maxw = 430
    else:
        b.append(emblem(doc, W / 2, 190, 128))
        x0, y = 36, 392
        maxw = W - 72
    # eyebrow
    b.append(f'<g class="r">{icon("spark", x0, y - 13, 16, t["accentText"], 1.6, fill=t["accentText"])}')
    s, _ = doc.text("monob", "FRONTEND ENGINEER · AI-NATIVE", 12, x0 + 26, y, t["accentText"], ls=2.4)
    b.append(s + "</g>")
    # name
    ns = fit("display", NAME, 50 if not compact else 38, maxw)
    s, _ = shimmer_text(doc, "display", NAME, ns, x0, y + ns + 16, t["text"])
    b.append(f'<g class="r" style="animation-delay:.12s">{s}</g>')
    y2 = y + ns + 16
    rs = 25 if not compact else 21
    rw = F["display"].width(ROLE, rs)
    s, _ = doc.text("display", ROLE, rs, x0, y2 + 44, "AURORA")
    b.append(f'<g class="r" style="animation-delay:.24s">{s}</g>')
    ts = fit("body", TAG, 16 if not compact else 14.5, maxw)
    s, _ = doc.text("body", TAG, ts, x0, y2 + 80, t["text2"])
    b.append(f'<g class="r" style="animation-delay:.36s">{s}</g>')
    ms = fit("mono", META, 11.5, maxw, 1.4)
    s, _ = doc.text("mono", META, ms, x0, y2 + 118, t["text3"], ls=1.4)
    b.append(f'<g class="r" style="animation-delay:.48s">{s}</g>')
    s, _ = status_pill(doc, x0, y2 + 140, STATUS)
    b.append(f'<g class="r" style="animation-delay:.6s">{s}</g>')
    doc.body = b
    return doc


def pill(t, key, title, sub, ic, primary=False):
    W, H = 268, 56
    doc = Doc(W, H, f"{title}: {sub}", f"{title}. {sub}.", t)
    b = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="28" fill="{t["panel"]}"/>']
    if primary:
        b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="28" fill="{t["violet"]}" fill-opacity=".08"/>')
        b.append(f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="27.5" fill="none" '
                 f'stroke="{aurora(doc, 0, 0, W, 0)}" stroke-width="1.5"/>')
    else:
        b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="28" fill="none" stroke="{t["line2"]}"/>')
    b.append(f'<circle cx="28" cy="28" r="18" fill="{t["raised"]}" stroke="{t["chipBorder"]}"/>')
    b.append(icon(ic, 19, 19, 18, t["accentText"], 1.7))
    s, _ = doc.text("display", title, 15, 56, 25, t["text"])
    b.append(s)
    s, _ = doc.text("mono", sub, 10.5, 56, 42, t["text3"], ls=0.8)
    b.append(s)
    b.append(icon("arrow", W - 38, 19, 18, t["text2"], 1.8))
    doc.body = b
    return doc


def stat(t, idx, eyebrow, num, l1, l2, ic):
    W, H = 256, 148
    doc = Doc(W, H, f"{num} {l1} {l2}", f"{num}: {l1} {l2}", t)
    b = [panel(doc, W, H, 20, glows=[(W, 0, 130, t["glowA"] if idx != 1 else t["glowB"], "drB")], grid=False,
               border_light=False, base=t["panel"])]
    k = doc.id("sw")
    doc.css.append(f"@keyframes {k}{{0%{{transform:translateX(-90px);opacity:0}}8%{{opacity:1}}40%{{transform:translateX({W}px);opacity:1}}"
                   f"41%,100%{{opacity:0}}}}.{k}{{animation:{k} 9s {EASE} infinite;animation-delay:{idx * 3}s;opacity:0}}")
    b.append(f'<g class="{k}"><rect x="0" y="0" width="80" height="2" rx="1" fill="{aurora(doc, 0, 0, 80, 0)}"/></g>')
    s, _ = doc.text("monob", eyebrow, 11, 22, 34, t["accentText"], ls=2.2)
    b.append(s)
    b.append(f'<rect x="{W - 50}" y="16" width="30" height="30" rx="10" fill="{t["raised"]}" stroke="{t["chipBorder"]}"/>')
    b.append(icon(ic, W - 44, 22, 18, t["text2"], 1.6))
    nw = F["bold"].width(num, 44)
    rise(doc)
    s, _ = doc.text("bold", num, 44, 22, 92, "AURORA")
    b.append(f'<g class="r" style="animation-delay:{.15 + idx * .15}s">{s}</g>')
    s, _ = doc.text("body", l1, 12.5, 22, 116, t["text2"])
    b.append(s)
    s, _ = doc.text("body", l2, 12.5, 22, 133, t["text2"])
    b.append(s)
    doc.body = b
    return doc


def divider(t):
    W, H = 840, 28
    doc = Doc(W, H, "", "", t)
    gid = doc.id("dv")
    doc.defs.append(f'<linearGradient id="{gid}" x1="0" x2="1"><stop offset="0" stop-color="{t["line2"]}" stop-opacity="0"/>'
                    f'<stop offset=".5" stop-color="{t["line2"]}"/><stop offset="1" stop-color="{t["line2"]}" stop-opacity="0"/></linearGradient>')
    b = [f'<rect x="0" y="13.5" width="{W}" height="1" fill="url(#{gid})"/>']
    doc.css.append(f"@keyframes run{{0%{{transform:translateX(-120px)}}100%{{transform:translateX({W}px)}}}}"
                   ".run{animation:run 10s linear infinite}"
                   "@keyframes ping{0%,100%{transform:scale(1)}50%{transform:scale(1.6)}}")
    b.append(f'<g class="run"><rect x="0" y="13" width="120" height="2" rx="1" fill="{aurora(doc, 0, 0, 120, 0)}"/></g>')
    for i, x in enumerate((W / 2 - 34, W / 2, W / 2 + 34)):
        big = i == 1
        b.append(f'<g transform="translate({x} 14)"><rect x="-{4 if big else 3}" y="-{4 if big else 3}" width="{8 if big else 6}" '
                 f'height="{8 if big else 6}" transform="rotate(45)" fill="{t["ink"]}" stroke="{aurora(doc, -4, 0, 4, 0) if big else t["line2"]}" '
                 f'stroke-width="1.3" style="transform-box:fill-box;transform-origin:center;animation:ping 10s {EASE} infinite;'
                 f'animation-delay:{(x + 120) / (W + 120) * 10:.2f}s"/></g>')
    doc.body = b
    doc.title = doc.desc = "divider"
    return doc


def heading(t, num, title):
    ts = 19
    tw = F["display"].width(title, ts)
    W = int(tw + 132)
    H = 52
    doc = Doc(W, H, f"{num} {title}", f"Section {num}: {title}", t)
    b = [panel(doc, W, H, 26, glows=False, grid=False, light_dur=14, base=t["panel"])]
    b.append(f'<circle cx="26" cy="26" r="15" fill="{t["raised"]}" stroke="{t["chipBorder"]}"/>')
    doc.css.append("@keyframes tw{0%,100%{transform:rotate(0) scale(1)}50%{transform:rotate(45deg) scale(.85)}}")
    b.append(f'<g transform="translate(26 26)"><g style="animation:tw 6s {EASE} infinite"><g transform="translate(-8 -8) scale(.6667)">'
             f'<path d="{ICON["spark"]}" fill="{aurora(doc, 0, 0, 24, 24)}"/></g></g></g>')
    nw = F["monob"].width(num, 13)
    s, _ = doc.text("monob", num, 13, 54, 31, "AURORA", ls=1)
    b.append(s)
    b.append(f'<rect x="{62 + nw}" y="17" width="1" height="18" fill="{t["line2"]}"/>')
    s, _ = doc.text("display", title, ts, 76 + nw, 33, t["text"])
    b.append(s)
    doc.body = b
    return doc


def wrap_lines(font, text, size, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if F[font].width(nxt, size) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    lines.append(cur)
    return lines


def card(t, title, body, ic, eyebrow=None):
    W, H = 408, 116
    doc = Doc(W, H, title, f"{title}. {body}", t)
    b = [panel(doc, W, H, 18, glows=[(W, 0, 120, t["glowA"], "drB")], grid=False, border_light=False, base=t["panel"])]
    b.append(f'<rect x="22" y="22" width="44" height="44" rx="13" fill="{t["raised"]}" stroke="{t["chipBorder"]}"/>')
    b.append(icon(ic, 32, 32, 24, aurora(doc, 0, 0, 24, 24), 1.8))
    if eyebrow:
        s, _ = doc.text("monob", eyebrow, 10, 84, 32, t["accentText"], ls=1.8)
        b.append(s)
    s, _ = doc.text("display", title, 15.5, 84, 46 if not eyebrow else 52, t["text"])
    b.append(s)
    for i, line in enumerate(wrap_lines("body", body, 12.5, W - 84 - 22)[:3]):
        s, _ = doc.text("body", line, 12.5, 84, (70 if not eyebrow else 74) + i * 18, t["text2"])
        b.append(s)
    doc.body = b
    return doc


def project(t, eyebrow, title, body, tags, metric, ic):
    W, H = 408, 196
    doc = Doc(W, H, title, f"{eyebrow}. {title}. {body} {metric or ''} Tech: {', '.join(tags)}.", t)
    b = [panel(doc, W, H, 20, glows=[(W * 0.9, 0, 170, t["glowB"], "drB"), (0, H, 150, t["glowA"], "drA")],
               grid=True, light_dur=16)]
    b.append(f'<rect x="22" y="22" width="40" height="40" rx="12" fill="{t["raised"]}" stroke="{t["chipBorder"]}"/>')
    b.append(icon(ic, 30, 30, 24, aurora(doc, 0, 0, 24, 24), 1.8))
    s, _ = doc.text("monob", eyebrow, 10, 76, 36, t["accentText"], ls=1.8)
    b.append(s)
    s, _ = doc.text("display", title, 17, 76, 57, t["text"])
    b.append(s)
    # live badge
    doc.css.append("@keyframes halo{0%{transform:scale(1);opacity:.6}100%{transform:scale(3);opacity:0}}")
    lw = F["monob"].width("ACTIVE", 9.5, 1.4)
    bx = W - 22 - lw - 26
    b.append(f'<rect x="{bx}" y="24" width="{lw + 26:.0f}" height="22" rx="11" fill="{t["mint"]}" fill-opacity=".1" stroke="{t["mint"]}" stroke-opacity=".4"/>'
             f'<circle cx="{bx + 11}" cy="35" r="3" fill="{t["mint"]}" style="transform-box:fill-box;transform-origin:center;animation:halo 2.4s ease-out infinite"/>'
             f'<circle cx="{bx + 11}" cy="35" r="3" fill="{t["mint"]}"/>')
    s, _ = doc.text("monob", "ACTIVE", 9.5, bx + 19, 38.5, t["mintText"], ls=1.4)
    b.append(s)
    for i, line in enumerate(wrap_lines("body", body, 12.5, W - 44)[:2]):
        s, _ = doc.text("body", line, 12.5, 22, 90 + i * 18, t["text2"])
        b.append(s)
    if metric:
        mw = F["display"].width(metric, 13)
        s, _ = doc.text("display", metric, 13, 22, 136, "AURORA")
        b.append(s)
    x = 22
    for tag in tags:
        tw = F["mono"].width(tag, 10.5, 0.4)
        b.append(f'<rect x="{x}" y="152" width="{tw + 20:.0f}" height="24" rx="8" fill="{t["raised"]}" stroke="{t["line2"]}"/>')
        s, _ = doc.text("mono", tag, 10.5, x + 10, 168, t["text2"], ls=0.4)
        b.append(s)
        x += tw + 28
    doc.body = b
    return doc


def lum(hexs):
    r, g, bb = (int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bb)


def stack(t, idx, group, items):
    """One stack row: label column + tiles. Icons rest monochrome; a wave of brand colour runs across them."""
    W = 840
    TW, TH, GAP = 88, 100, 8
    H = TH + 16
    names = ", ".join(n for _, n in items)
    doc = Doc(W, H, f"{group}: {names}", f"{group}: {names}", t)
    b = []
    b.append(f'<rect x="0.5" y="8.5" width="150" height="{TH - 1}" rx="18" fill="{t["panel"]}" stroke="{t["line"]}"/>')
    lines = wrap_lines("display", group, 14.5, 120)
    ly = 8 + TH / 2 - (len(lines) - 1) * 10 - 2
    for i, line in enumerate(lines):
        s, _ = doc.text("display", line, 14.5, 20, ly + i * 20, t["text"])
        b.append(s)
    s, _ = doc.text("mono", f"{idx:02d} · {len(items):02d} TOOLS", 9.5, 20, 8 + TH - 18, t["text3"], ls=1)
    b.append(s)
    bar = aurora(doc, 0, 0, 0, TH)
    b.append(f'<rect x="0.5" y="30" width="2.5" height="{TH - 44}" rx="1.25" fill="{bar}"/>')
    doc.css.append("@keyframes wave{0%,100%{opacity:0}6%,18%{opacity:1}30%{opacity:0}}"
                   "@keyframes tin{from{opacity:0;transform:translateY(8px)}}")
    x = 166
    for i, (key, label) in enumerate(items):
        ty = 8
        delay = idx * 0.9 + i * 0.35
        b.append(f'<g style="animation:tin .9s cubic-bezier(.2,.7,.2,1) backwards;animation-delay:{i * .07:.2f}s">')
        b.append(f'<rect x="{x}" y="{ty}" width="{TW}" height="{TH}" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>')
        cx, cy = x + TW / 2, ty + 38
        if key in ICONS:
            ic = ICONS[key]
            brand = "#" + ic["hex"]
            if t is THEMES["dark"] and lum(ic["hex"]) < 0.06:
                brand = "#FFFFFF"
            if t is THEMES["light"] and lum(ic["hex"]) > 0.75:
                brand = "#C9A800" if key == "javascript" else "#444444"
            s = 30 / 24
            g = f'transform="translate({cx - 15} {cy - 15}) scale({s})"'
            b.append(f'<path d="{ic["path"]}" fill="{t["text2"]}" {g}/>')
            b.append(f'<path d="{ic["path"]}" fill="{brand}" {g} style="opacity:0;animation:wave 9s linear infinite;'
                     f'animation-delay:{delay:.2f}s"/>')
        else:
            mono = {"playwright": "Pw", "zustand": "Zu"}[key]
            s, _ = doc.text("bold", mono, 20, cx, cy + 7, t["text2"], anchor="middle")
            b.append(s)
            s, _ = doc.text("bold", mono, 20, cx, cy + 7, "AURORA", anchor="middle",
                            attrs=f'style="opacity:0;animation:wave 9s linear infinite;animation-delay:{delay:.2f}s"')
            b.append(s)
        cap = label.upper()
        cs = fit("mono", cap, 9.5, TW - 10)
        s, _ = doc.text("mono", cap, cs, cx, ty + 82, t["text3"], ls=0.3, anchor="middle")
        b.append(s + "</g>")
        x += TW + GAP
    doc.body = b
    return doc


def roadmap(t):
    W, H = 840, 210
    steps = [
        ("React 19 & Compiler", "ACTIONS · use() · OPTIMISTIC UI"),
        ("Next.js Server Actions", "PARTIAL PRERENDERING"),
        ("AI Engineering", "RAG · TOOL CALLING · AI SDK"),
        ("MCP & AI Agents", "AGENTS FOR DEV WORKFLOWS"),
    ]
    doc = Doc(W, H, "Currently exploring", "Currently exploring: " + "; ".join(f"{a} ({b})" for a, b in steps), t)
    b = [panel(doc, W, H, 22, glows=[(0, 0, 220, t["glowA"], "drA"), (W, H, 220, t["glowC"], "drB")], light_dur=20)]
    s, _ = doc.text("monob", "LEARNING ORBIT · 2026", 10.5, 32, 40, t["accentText"], ls=2.2)
    b.append(s)
    s, _ = doc.text("mono", "always shipping, always learning", 10.5, W - 32, 40, t["text3"], anchor="end")
    b.append(s)
    y = 92
    xs = [W * (i + 0.5) / 4 for i in range(4)]
    b.append(f'<rect x="{xs[0]}" y="{y - .5}" width="{xs[-1] - xs[0]}" height="1" fill="{t["line2"]}"/>')
    D = 10
    span = xs[-1] - xs[0]
    doc.css.append(f"@keyframes trk{{0%{{transform:translateX(-60px);opacity:0}}5%{{opacity:1}}75%{{transform:translateX({span}px);opacity:1}}"
                   f"80%,100%{{transform:translateX({span}px);opacity:0}}}}"
                   "@keyframes np{0%,100%{transform:scale(1);opacity:0}4%{opacity:.8}20%{transform:scale(2.4);opacity:0}}")
    b.append(f'<g transform="translate({xs[0]} 0)"><g style="animation:trk {D}s {EASE} infinite">'
             f'<rect x="0" y="{y - 1.5}" width="60" height="3" rx="1.5" fill="{aurora(doc, 0, 0, 60, 0)}"/></g></g>')
    for i, (x, (title, sub)) in enumerate(zip(xs, steps)):
        delay = D * 0.75 * (i / 3) + 0.6
        b.append(f'<circle cx="{x}" cy="{y}" r="16" fill="none" stroke="{t["violet"]}" stroke-width="1.2" '
                 f'style="transform-box:fill-box;transform-origin:center;opacity:0;animation:np {D}s ease-out infinite;animation-delay:{delay:.2f}s"/>')
        b.append(f'<circle cx="{x}" cy="{y}" r="16" fill="{t["raised"]}" stroke="{aurora(doc, x - 16, y - 16, x + 16, y + 16)}" stroke-width="1.4"/>')
        s, _ = doc.text("monob", f"{i + 1:02d}", 11, x, y + 4, t["text"], anchor="middle")
        b.append(s)
        ts = fit("display", title, 14.5, W / 4 - 24)
        s, _ = doc.text("display", title, ts, x, y + 48, t["text"], anchor="middle")
        b.append(s)
        ss = fit("mono", sub, 9.5, W / 4 - 24)
        s, _ = doc.text("mono", sub, ss, x, y + 70, t["text3"], ls=0.6, anchor="middle")
        b.append(s)
    doc.body = b
    return doc


def footer(t):
    W, H = 840, 230
    doc = Doc(W, H, "Let's build something people love",
              "Open to frontend and AI-focused roles and collaborations. Reach me at neelimaakkiraju2001@gmail.com.", t)
    rise(doc)
    b = [panel(doc, W, H, 28, glows=[(W * .2, H, 260, t["glowA"], "drA"), (W * .8, 0, 260, t["glowB"], "drB"),
                                     (W * .5, H * 1.2, 200, t["glowC"], "drA")])]
    # little orbit accents in the corners
    for (cx, cy, r, d) in ((70, 64, 26, 14), (W - 70, H - 60, 30, 18)):
        b.append(f'<g transform="translate({cx} {cy})"><circle r="{r}" fill="none" stroke="{t["line2"]}" stroke-dasharray="2 5"/>'
                 f'<g style="animation:spin {d}s linear infinite"><circle cx="{r}" r="3.2" fill="{aurora(doc, -r, 0, r, 0)}"/></g></g>')
    doc.css.append("@keyframes spin{to{transform:rotate(360deg)}}")
    s, _ = doc.text("monob", "LET'S BUILD TOGETHER", 11, W / 2, 62, t["accentText"], ls=2.6, anchor="middle")
    b.append(f'<g class="r">{s}</g>')
    title = "Have an idea? Let's make it real."
    tw = F["display"].width(title, 30)
    s, _ = doc.text("display", title, 30, W / 2, 108, "AURORA", anchor="middle")
    b.append(f'<g class="r" style="animation-delay:.15s">{s}</g>')
    s, _ = doc.text("body", "Open to frontend & AI-focused roles, collaborations and open source.", 14, W / 2, 140, t["text2"], anchor="middle")
    b.append(f'<g class="r" style="animation-delay:.3s">{s}</g>')
    mail = "neelimaakkiraju2001@gmail.com"
    mw = F["mono"].width(mail, 12.5)
    pw = mw + 64
    px = W / 2 - pw / 2
    b.append(f'<g class="r" style="animation-delay:.45s"><rect x="{px}" y="162" width="{pw}" height="38" rx="19" fill="{t["raised"]}" stroke="{t["line2"]}"/>')
    b.append(icon("mail", px + 16, 172, 18, t["accentText"], 1.7))
    s, _ = doc.text("mono", mail, 12.5, px + 44, 185.5, t["text"])
    b.append(s + "</g>")
    doc.body = b
    return doc


# ───────────────────────────── build ─────────────────────────────
STACK = [
    ("Frontend Core", [("react", "React"), ("nextjs", "Next.js"), ("typescript", "TypeScript"), ("javascript", "JavaScript"),
                       ("html5", "HTML5"), ("css", "CSS")]),
    ("Styling & UI", [("tailwind", "Tailwind"), ("sass", "Sass"), ("styled", "Styled Comp."), ("shadcn", "shadcn/ui"),
                      ("figma", "Figma"), ("storybook", "Storybook")]),
    ("State & Data", [("redux", "Redux"), ("reactquery", "React Query"), ("zustand", "Zustand"), ("graphql", "GraphQL"),
                      ("apollo", "Apollo")]),
    ("Testing", [("jest", "Jest"), ("vitest", "Vitest"), ("playwright", "Playwright"), ("cypress", "Cypress"),
                 ("testinglib", "Testing Lib")]),
    ("Backend & Cloud", [("node", "Node.js"), ("express", "Express"), ("mongodb", "MongoDB"), ("firebase", "Firebase"),
                         ("vercel", "Vercel"), ("netlify", "Netlify"), ("docker", "Docker")]),
    ("AI & Tooling", [("claude", "Claude"), ("cursor", "Cursor"), ("copilot", "Copilot"), ("mcp", "MCP"), ("git", "Git"),
                      ("ghactions", "GH Actions"), ("vite", "Vite")]),
]


def write(rel, doc):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(doc.render())
    return os.path.getsize(p)


def main():
    load_fonts()
    sizes = {}
    for name, t in THEMES.items():
        def w(rel, d):
            sizes[f"{name}/{rel}"] = write(f"{name}/{rel}", d)
        w("hero.svg", hero(t))
        w("pill-portfolio.svg", pill(t, "portfolio", "Portfolio", "VIEW MY PROJECTS", "globe", primary=True))
        w("pill-email.svg", pill(t, "email", "Email", "SAY HELLO", "mail"))
        w("pill-resume.svg", pill(t, "resume", "Resume", "VIEW MY CV", "doc"))
        w("stat-velocity.svg", stat(t, 0, "VELOCITY", "40%", "faster delivery with", "AI-assisted workflows", "bolt"))
        w("stat-boilerplate.svg", stat(t, 1, "EFFICIENCY", "60%", "less boilerplate through", "custom AI prompts", "code"))
        w("stat-adoption.svg", stat(t, 2, "ADOPTION", "200+", "installs of my AI code-review", "extension · rated 4.8 / 5", "star"))
        w("divider.svg", divider(t))
        for key, num, title in (("about", "01", "About me"), ("bring", "02", "What I bring"), ("building", "03", "Building now"),
                                ("stack", "04", "Tech stack"), ("exploring", "05", "Currently exploring"),
                                ("activity", "06", "GitHub activity")):
            w(f"heading-{key}.svg", heading(t, num, title))
        w("bring-ai.svg", card(t, "AI-native development",
                               "Claude Code, Cursor and Copilot in my daily loop, with custom prompts for tests and reviews.", "spark"))
        w("bring-nextjs.svg", card(t, "Next.js App Router",
                                   "Server Components, SSR / SSG / ISR and typed GraphQL data layers in TypeScript.", "layers"))
        w("bring-performance.svg", card(t, "Performance first",
                                        "Core Web Vitals, INP and bundle budgets treated as features, not afterthoughts.", "gauge"))
        w("bring-a11y.svg", card(t, "Accessible by default",
                                 "WCAG 2.2 AA, semantic HTML, ARIA and screen-reader-tested interfaces for everyone.", "a11y"))
        w("project-crm.svg", project(t, "ENTERPRISE · TECHENHANCE", "CRM Platform",
                                     "An enterprise CRM with fast, data-dense dashboards and a typed GraphQL data layer.",
                                     ["Next.js 14", "TypeScript", "GraphQL"], None, "chart"))
        w("project-reviewer.svg", project(t, "VS CODE EXTENSION", "AI Code Review Assistant",
                                          "Reviews code inside VS Code with the Claude API: explains issues and suggests fixes.",
                                          ["VS Code API", "Claude API", "LLM prompts"], "200+ installs · rated 4.8 / 5", "code"))
        for i, (g, items) in enumerate(STACK):
            w(f"stack-{i + 1}.svg", stack(t, i + 1, g, items))
        w("roadmap.svg", roadmap(t))
        w("footer.svg", footer(t))
    sizes["compact/hero.svg"] = write("compact/hero.svg", hero(THEMES["dark"], compact=True))
    for k, v in sorted(sizes.items()):
        print(f"{v / 1024:6.1f} KB  {k}")


if __name__ == "__main__":
    main()
