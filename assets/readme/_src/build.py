#!/usr/bin/env python3
"""Generate the "Live Canvas" README artwork.

The profile is styled as a living user interface: a browser window that renders itself
from code, design-tool overlays, a dock, a to-do list and a chat window. Every asset is a
self-contained SVG: text is converted to outlines (no web fonts, no <text>), motion is
CSS keyframes only, and every animated file turns its motion off under
prefers-reduced-motion. With animation unsupported, each file shows its finished state.

    FONT_DIR=/path/to/fonts python3 assets/readme/_src/build.py

FONT_DIR must hold the fontsource WOFF2 files named in FONTS
(npm i @fontsource/plus-jakarta-sans @fontsource/fira-code; use their files/ folders).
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
ASSET_V = "v2"  # bump when images change so GitHub and browsers drop their cached copies
OUT = os.path.join(os.path.dirname(HERE), ASSET_V)
GRID = 856  # every full-width image shares this width; cards sit 8px inside it
FONT_DIR = os.environ.get("FONT_DIR", "")
ICONS = json.load(open(os.path.join(HERE, "icons.json")))

FONTS = {
    "body": "plus-jakarta-sans-latin-400-normal.woff2",
    "medium": "plus-jakarta-sans-latin-500-normal.woff2",
    "semi": "plus-jakarta-sans-latin-600-normal.woff2",
    "bold": "plus-jakarta-sans-latin-700-normal.woff2",
    "heavy": "plus-jakarta-sans-latin-800-normal.woff2",
    "code": "fira-code-latin-400-normal.woff2",
    "codem": "fira-code-latin-500-normal.woff2",
    "codeb": "fira-code-latin-600-normal.woff2",
}

# ───────────────────────────── palette: coral · rose · lilac ─────────────────────────────
THEMES = {
    "light": dict(
        canvas="#FAF8FF", panel="#FFFFFF", chrome="#F7F5FD", raised="#F4F1FC", line="#EAE5F5", line2="#D9D1EC",
        text="#1A1530", text2="#48425E", text3="#686180",
        coral="#7C3AED", rose="#7C3AED", lilac="#7C3AED", mint="#059669", mintText="#047857", accent="#8B5CF6",
        onAccent="#FFFFFF", fill="#F1ECFF", fillLine="#DED4FC", onFill="#5B21B6",
        blobA="#EDE9FE", blobB="#F3E8FF", blobC="#EDE9FE", blobOp="0.9", shadow="#2A1B55", shadowOp=0.05,
        tint="#F3EEFF", tooltip="#1A1530", tooltipText="#FFFFFF", track="#EEEAF7",
    ),
    "dark": dict(
        canvas="#0B0914", panel="#141122", chrome="#18142A", raised="#1C1730", line="#2A2440", line2="#3A3356",
        text="#F5F3FF", text2="#C4BEDB", text3="#948DB0",
        coral="#B4A0F8", rose="#B4A0F8", lilac="#B4A0F8", mint="#34D399", mintText="#34D399", accent="#9F86F5",
        onAccent="#FFFFFF", fill="#211A3B", fillLine="#3A3063", onFill="#DCD3FE",
        blobA="#2A1B55", blobB="#2E1850", blobC="#2A1B55", blobOp="0.6", shadow="#000000", shadowOp=0.25,
        tint="#1E1838", tooltip="#F5F3FF", tooltipText="#141122", track="#2A2440",
    ),
}
# The code editor is dark in both themes.
ED = dict(bg="#13111F", tab="#1A1729", gutter="#5F5880", kw="#C4B5FD", fn="#FDBA74", str="#86EFAC",
          tag="#C4B5FD", attr="#FCD34D", punct="#9B94B5", plain="#ECE9F7", caret="#A78BFA")

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
EASE = "cubic-bezier(.45,0,.2,1)"
SOFT = "cubic-bezier(.2,.8,.2,1)"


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
        hb.shape(self.hb, buf, {"kern": True, "liga": False, "calt": False})
        out = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if info.codepoint == 0:
                sys.exit(f"missing glyph in {self.key}: {text!r}")
            out.append((info.codepoint, pos.x_advance, pos.x_offset))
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
        return sum(a for _, a, _ in g) * s + ls * (len(g) - 1)


F = {}


def load_fonts():
    if not FONT_DIR:
        sys.exit("set FONT_DIR to the folder with the WOFF2 files")
    for k, name in FONTS.items():
        F[k] = Font(k, os.path.join(FONT_DIR, name))


def W_(font, text, size, ls=0.0):
    return F[font].width(text, size, ls)


def fit(font, text, size, maxw, ls=0.0):
    return size * min(1.0, maxw / W_(font, text, size, ls))


def wrap(font, text, size, maxw):
    lines, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if W_(font, nxt, size) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + [cur]


# ───────────────────────────── document ─────────────────────────────
class Doc:
    def __init__(self, w, h, title, desc, t):
        self.w, self.h, self.title, self.desc, self.t = w, h, title, desc, t
        self.defs, self.css, self.body = [], [], []
        self.glyphs = {}
        self.uid = 0
        self.kf = set()
        self.padl = self.padr = 0

    def pad(self, l, r):
        self.padl, self.padr = l, r
        return self

    def id(self, p="i"):
        self.uid += 1
        return f"{p}{self.uid}"

    def style(self, css):
        if css not in self.kf:
            self.kf.add(css)
            self.css.append(css)

    def text(self, font, text, size, x, y, fill, ls=0.0, anchor="start", attrs=""):
        f = F[font]
        s = size / f.upem
        w = f.width(text, size, ls)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        uses, cx = [], 0.0
        for gid, adv, xo in f.shape(text):
            gk = f"{font}{gid}"
            d = f.path(gid)
            if d:
                self.glyphs.setdefault(gk, d)
                uses.append(f'<use href="#{gk}" x="{round(cx + xo, 1)}"/>')
            cx += adv + ls / s
        tr = f'translate({round(x, 2)} {round(y, 2)}) scale({round(s, 6)} {round(-s, 6)})'
        if fill == "GRAD":
            cid = self.id("tc")
            self.defs.append(f'<clipPath id="{cid}">' + "".join(u.replace("<use ", f'<use transform="{tr}" ') for u in uses) + "</clipPath>")
            g = grad(self, x, 0, x + w, 0)
            return (f'<g {attrs}><g clip-path="url(#{cid})"><rect x="{x - 2:.1f}" y="{y - size * 1.1:.1f}" '
                    f'width="{w + 4:.1f}" height="{size * 1.5:.1f}" fill="{g}"/></g></g>'), w
        return f'<g fill="{fill}" {attrs}><g transform="{tr}">{"".join(uses)}</g></g>', w

    def t_(self, *a, **k):
        return self.text(*a, **k)[0]

    def render(self):
        g = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        css = "".join(self.css)
        style = f"<style>{css}{REDUCED}</style>" if css else ""
        w = self.w + self.padl + self.padr
        body = "".join(self.body)
        if self.padl:
            body = f'<g transform="translate({self.padl} 0)">{body}</g>'
        # Gentle entrance: fades and rises in once when the image loads (base state stays visible).
        css += f"@keyframes enter{{from{{opacity:0;transform:translateY(14px)}}}}.enter{{animation:enter 1s {SOFT} backwards}}"
        style = f"<style>{css}{REDUCED}</style>"
        body = f'<g class="enter">{body}</g>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{self.h}" '
                f'viewBox="0 0 {w:g} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
                f'<defs>{g}{"".join(self.defs)}</defs>{style}{body}</svg>')


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def grad(doc, x1, y1, x2, y2, stops=None):
    t = doc.t
    gid = doc.id("g")
    stops = stops or [t["coral"], t["rose"], t["lilac"]]
    st = "".join(f'<stop offset="{i / (len(stops) - 1):.2f}" stop-color="{c}"/>' for i, c in enumerate(stops))
    doc.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
    return f"url(#{gid})"


def radial(doc, color, op):
    gid = doc.id("r")
    doc.defs.append(f'<radialGradient id="{gid}"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/>'
                    f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    return f"url(#{gid})"


def shadow(doc, x, y, w, h, r):
    """Soft layered shadow, no filters."""
    t = doc.t
    out = []
    for k, dy, op in ((1, 2, 1.0), (4, 5, 0.8), (9, 9, 0.5), (14, 12, 0.25)):
        out.append(f'<rect x="{x - k / 2}" y="{y + dy - k / 2}" width="{w + k}" height="{h + k}" rx="{r + k / 2}" '
                   f'fill="{t["shadow"]}" fill-opacity="{t["shadowOp"] * op:.3f}"/>')
    return "".join(out)


def canvas(doc, w, h, r=28, blobs=None):
    """Soft mesh background: pastel blobs drifting under a hairline frame."""
    t = doc.t
    doc.style(f"@keyframes bA{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(40px,26px)}}}}"
              f"@keyframes bB{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-46px,-20px)}}}}"
              f".bA{{animation:bA 22s {EASE} infinite}}.bB{{animation:bB 27s {EASE} infinite}}")
    cp = doc.id("cv")
    doc.defs.append(f'<clipPath id="{cp}"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>')
    blobs = blobs or [(0.08, 0.1, 0.55, "blobA", "bA"), (0.92, 0.25, 0.6, "blobB", "bB"), (0.55, 1.05, 0.5, "blobC", "bA")]
    bl = "".join(f'<g class="{c}"><circle cx="{w * x:.0f}" cy="{h * y:.0f}" r="{max(w, h) * s / 1.6:.0f}" '
                 f'fill="{radial(doc, t[k], t["blobOp"])}"/></g>' for x, y, s, k, c in blobs)
    return (f'<g clip-path="url(#{cp})"><rect width="{w}" height="{h}" fill="{t["canvas"]}"/>{bl}</g>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="{t["line"]}"/>')


# ───────────────────────────── small UI pieces ─────────────────────────────
IC = {
    "spark": "M12 2.5l2.2 6.6 6.6 2.4-6.6 2.4L12 20.5l-2.2-6.6-6.6-2.4 6.6-2.4z",
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z",
    "mail": "M3.5 6.5h17v11h-17zM3.8 7l8.2 6.2L20.2 7",
    "doc": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "layers": "M12 3l9 5-9 5-9-5zM3 12.5l9 5 9-5M3 16.5l9 5 9-5",
    "gauge": "M4.5 17.5a8.5 8.5 0 1 1 15 0M12 13l4.2-4.2M12 13m-1.6 0a1.6 1.6 0 1 0 3.2 0 1.6 1.6 0 1 0-3.2 0",
    "a11y": "M12 4.2m-1.7 0a1.7 1.7 0 1 0 3.4 0 1.7 1.7 0 1 0-3.4 0M5 8.5l7 1.5 7-1.5M12 10v4.5M12 14.5l-3.5 6M12 14.5l3.5 6",
    "arrow": "M5 12h14M13 6l6 6-6 6",
    "lock": "M7 11V8a5 5 0 0 1 10 0v3M5.5 11h13v9.5h-13z",
    "frame": "M8 3v18M16 3v18M3 8h18M3 16h18",
    "send": "M4 12l16-8-6 16-2.5-6.5z",
    "check": "M5 12.5l4.5 4.5L19 7.5",
}


def icon(name, x, y, size, stroke, width=1.8, fill="none"):
    s = size / 24
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="{IC[name]}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></g>')


def brand(key, x, y, size, color=None):
    ic = ICONS[key]
    s = size / 24
    return f'<path d="{ic["path"]}" fill="{color or "#" + ic["hex"]}" transform="translate({x} {y}) scale({s})"/>'


def brand_color(t, key):
    h = ICONS[key]["hex"]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if t is THEMES["dark"] and lum < 0.18:
        return "#F6F3FF"
    if t is THEMES["light"] and lum > 0.82:
        return "#B8960C" if key == "javascript" else "#3A3550"
    return "#" + h


def cursor(doc, label, color):
    """Multiplayer design cursor: arrow + name tag, drawn at origin (tip at 0,0)."""
    tw = W_("semi", label, 11)
    return (f'<path d="M0 0L0 17.5L4.6 13.4L7.6 20.2L10.4 19L7.5 12.4L13.4 12.2Z" fill="{color}" stroke="#fff" '
            f'stroke-width="1.4" stroke-linejoin="round"/>'
            f'<rect x="12" y="18" width="{tw + 16:.0f}" height="20" rx="10" fill="{color}"/>'
            + doc.t_("semi", label, 11, 20, 31.8, doc.t["onAccent"]))


def dot_pulse(doc, cx, cy, r, color):
    doc.style("@keyframes halo{0%{transform:scale(1);opacity:.55}100%{transform:scale(2.8);opacity:0}}")
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" style="transform-box:fill-box;transform-origin:center;'
            f'animation:halo 2.2s ease-out infinite"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>')


def window_chrome(doc, x, y, w, h, r, url=None, chrome_h=38, lights=True):
    t = doc.t
    cp = doc.id("wc")
    doc.defs.append(f'<clipPath id="{cp}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
    out = [shadow(doc, x, y, w, h, r),
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{t["panel"]}"/>',
           f'<g clip-path="url(#{cp})"><rect x="{x}" y="{y}" width="{w}" height="{chrome_h}" fill="{t["chrome"]}"/>'
           f'<rect x="{x}" y="{y + chrome_h - .5}" width="{w}" height="1" fill="{t["line"]}"/></g>']
    if lights:
        for i, c in enumerate(("#FF6B6B", "#FFC24B", "#3DD68C")):
            out.append(f'<circle cx="{x + 20 + i * 17}" cy="{y + chrome_h / 2}" r="5.5" fill="{c}"/>')
    if url:
        uw = max(200, W_("code", url, 11) + 54)
        ux = x + w / 2 - uw / 2
        out.append(f'<rect x="{ux}" y="{y + chrome_h / 2 - 12}" width="{uw}" height="24" rx="12" fill="{t["panel"]}" stroke="{t["line"]}"/>')
        out.append(icon("lock", ux + 12, y + chrome_h / 2 - 6, 12, t["text3"], 1.6))
        out.append(doc.t_("code", url, 11, ux + 32, y + chrome_h / 2 + 4, t["text2"]))
    out.append(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="{t["line"]}"/>')
    return "".join(out), cp


def btn(doc, x, y, w, h, label, primary, cls=""):
    t = doc.t
    if primary:
        b = f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{h / 2}" fill="{t["fill"]}" stroke="{t["fillLine"]}"/>'
        col = t["onFill"]
    else:
        b = f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{h / 2}" fill="{t["panel"]}" stroke="{t["line2"]}"/>'
        col = t["text"]
    lw = W_("bold", label, 13)
    aw = 14 if primary else 0
    lx = x + w / 2 - (lw + aw + (6 if primary else 0)) / 2
    s = doc.t_("bold", label, 13, lx, y + h / 2 + 4.6, col)
    a = icon("arrow", lx + lw + 6, y + h / 2 - 7, 14, col, 2) if primary else ""
    return f'<g class="{cls}">{b}{s}{a}</g>'


# ───────────────────────────── hero ─────────────────────────────
NAME = "Neelima Akkiraju"
ROLE = "Frontend Engineer · UI Craft · AI-native"
STATUS = "Available for Frontend & AI roles"
TAG1 = "I design and build fast, accessible interfaces"
TAG2 = "with React, Next.js and a little help from AI."

CODE = [
    [("import", "kw"), (" { ", "punct"), ("Dev", "plain"), (" } ", "punct"), ("from", "kw"), (" '@neelima/ui'", "str")],
    [],
    [("export default function", "kw"), (" Hero", "fn"), ("() {", "punct")],
    [("  return", "kw"), (" (", "punct")],
    [("    <", "punct"), ("Dev", "tag")],
    [("      name", "attr"), ("=", "punct"), ('"Neelima"', "str")],
    [("      role", "attr"), ("=", "punct"), ('"Frontend"', "str")],
    [("      stack", "attr"), ("={", "punct"), ("['React', 'Next']", "str"), ("}", "punct")],
    [("      ai", "attr"), ("=", "punct"), ('"native"', "str")],
    [("    />", "punct")],
    [("  )", "punct")],
    [("}", "punct")],
]


def hero(t, compact=False):
    T = 18.0  # one full loop: type → render → design pass → reset
    if compact:
        Wd, Hd = 400, 470
    else:
        Wd, Hd = 840, 470
    doc = Doc(Wd, Hd, f"{NAME}: {ROLE}",
              f"{NAME}. {ROLE}. {TAG1} {TAG2} {STATUS}.", t)
    b = [canvas(doc, Wd, Hd)]

    def pct(sec):
        return f"{min(100, max(0, sec / T * 100)):.2f}%"

    def appear(at, dy=8):
        """Fade/raise in at `at` seconds, hold, hide just before the loop restarts. Base state: visible."""
        k = f"ap{int(at * 100)}"
        doc.style(f"@keyframes {k}{{0%,{pct(at)}{{opacity:0;transform:translateY({dy}px)}}"
                  f"{pct(at + .5)},{pct(T - .9)}{{opacity:1;transform:translateY(0)}}{pct(T - .4)},100%{{opacity:0;transform:translateY(0)}}}}"
                  f".{k}{{animation:{k} {T}s {SOFT} infinite}}")
        return k

    if not compact:
        wx, wy, ww, wh = 36, 34, 768, 402
        ex, ew = wx, 300
        px0, pmax = wx + ew + 34, ww - ew - 64
    else:
        wx, wy, ww, wh = 18, 22, 364, 418
        px0, pmax = wx + 26, ww - 52
    ch, cp = window_chrome(doc, wx, wy, ww, wh, 16, url="neelima.dev")
    b.append(ch)

    # ── editor pane (wide layout only)
    if not compact:
        ey = wy + 38
        b.append(f'<g clip-path="url(#{cp})"><rect x="{ex}" y="{ey}" width="{ew}" height="{wh - 38}" fill="{ED["bg"]}"/>'
                 f'<rect x="{ex}" y="{ey}" width="{ew}" height="30" fill="{ED["tab"]}"/>'
                 f'<rect x="{ex + 12}" y="{ey + 6}" width="94" height="24" rx="7" fill="{ED["bg"]}"/>'
                 + brand("react", ex + 20, ey + 12, 12, "#61DAFB")
                 + doc.t_("code", "Hero.tsx", 11, ex + 38, ey + 22, ED["plain"]) + "</g>")
        ecp = doc.id("ec")
        doc.defs.append(f'<clipPath id="{ecp}"><rect x="{ex}" y="{ey + 30}" width="{ew}" height="{wh - 68}"/></clipPath>')
        code = [f'<g clip-path="url(#{ecp})">']
        ly0, lh = ey + 60, 21
        tcur = 0.4
        for i, toks in enumerate(CODE):
            y = ly0 + i * lh
            code.append(doc.t_("code", f"{i + 1:>2}", 11, ex + 30, y, ED["gutter"], anchor="end"))
            x = ex + 44
            for txt, kind in toks:
                s, w = doc.text("code", txt, 11, x, y, ED[kind])
                code.append(s)
                x += w
            lw = x - (ex + 44)
            if lw <= 0:
                tcur += 0.1
                continue
            n = max(1, round(lw / 6.6))
            dur = min(0.6, n * 0.024)
            k = doc.id("ty")
            doc.style(f"@keyframes {k}{{0%,{pct(tcur)}{{transform:translateX(0);animation-timing-function:steps({n})}}"
                      f"{pct(tcur + dur)},{pct(T - .9)}{{transform:translateX({lw + 4:.0f}px)}}{pct(T - .4)},100%{{transform:translateX(0)}}}}"
                      f".{k}{{animation:{k} {T}s linear infinite;transform:translateX({lw + 4:.0f}px)}}")
            doc.style(f"@keyframes {k}c{{0%,{pct(tcur - .05)}{{opacity:0}}{pct(tcur)},{pct(tcur + dur + .1)}{{opacity:1}}"
                      f"{pct(tcur + dur + .15)},100%{{opacity:0}}}}")
            code.append(f'<g class="{k}"><rect x="{ex + 44}" y="{y - 14}" width="{lw + 6:.0f}" height="{lh}" fill="{ED["bg"]}"/>'
                        f'<rect x="{ex + 44}" y="{y - 12}" width="1.6" height="15" fill="{ED["caret"]}" '
                        f'style="opacity:0;animation:{k}c {T}s linear infinite"/></g>')
            tcur += dur + 0.07
        code.append("</g>")
        b += code
        typed_end = tcur
        b.append(f'<g clip-path="url(#{cp})"><rect x="{ex}" y="{wy + wh - 26}" width="{ew}" height="26" fill="{ED["tab"]}"/></g>')
        b.append(doc.t_("code", "TSX  ·  UTF-8  ·  Prettier", 9.5, ex + 14, wy + wh - 9, ED["gutter"]))
        b.append(f'<circle cx="{ex + ew - 18}" cy="{wy + wh - 13}" r="3.5" fill="#3DD68C"/>')
        b.append(f'<rect x="{ex + ew - .5}" y="{wy + 38}" width="1" height="{wh - 38}" fill="{t["line"]}"/>')
    else:
        typed_end = 0.6

    # ── rendered preview
    y = wy + 38 + (54 if not compact else 40)
    r0 = typed_end + 0.2
    sw = W_("semi", STATUS, 11.5) + 40
    k = appear(r0)
    b.append(f'<g class="{k}"><rect x="{px0}" y="{y}" width="{sw:.0f}" height="26" rx="13" fill="{t["mint"]}" fill-opacity=".1" '
             f'stroke="{t["mint"]}" stroke-opacity=".35"/>{dot_pulse(doc, px0 + 15, y + 13, 3.6, t["mint"])}'
             + doc.t_("semi", STATUS, 11.5, px0 + 27, y + 17.2, t["mintText"]) + "</g>")
    ns = fit("heavy", NAME, 40 if not compact else 34, pmax)
    ny = y + 34 + ns
    s, nw = doc.text("heavy", NAME, ns, px0, ny, t["text"])
    k = appear(r0 + .35)
    b.append(f'<g class="{k}">{s}</g>')
    rs = fit("bold", ROLE, 17 if not compact else 15.5, pmax)
    k = appear(r0 + .6)
    b.append(f'<g class="{k}">' + doc.t_("bold", ROLE, rs, px0, ny + 32, "GRAD") + "</g>")
    ts = 13.5
    lines = [TAG1, TAG2] if W_("body", TAG1, ts) <= pmax else wrap("body", TAG1 + " " + TAG2, ts, pmax)
    k = appear(r0 + .85)
    b.append(f'<g class="{k}">' + "".join(doc.t_("body", l, ts, px0, ny + 62 + i * 21, t["text2"]) for i, l in enumerate(lines)) + "</g>")
    by = ny + 62 + len(lines) * 21 + 14
    k = appear(r0 + 1.1)
    doc.style(f"@keyframes press{{0%,{pct(13.0)}{{transform:scale(1)}}{pct(13.15)}{{transform:scale(.94)}}{pct(13.4)},100%{{transform:scale(1)}}}}"
              f".press{{transform-box:fill-box;transform-origin:center;animation:press {T}s {EASE} infinite}}")
    b.append(f'<g class="{k}">' + btn(doc, px0, by, 150, 40, "View my work", True, "press")
             + btn(doc, px0 + 162, by, 120, 40, "Say hello", False) + "</g>")
    cy = by + 62
    k = appear(r0 + 1.35)
    chips, cx, row = [], px0, 0
    for key, lab in (("react", "React"), ("nextjs", "Next.js"), ("typescript", "TypeScript"), ("claude", "Claude")):
        cw = W_("semi", lab, 11) + 38
        if cx + cw > px0 + pmax:
            cx, row = px0, row + 1
        yy = cy + row * 36
        chips.append(f'<rect x="{cx}" y="{yy}" width="{cw:.0f}" height="28" rx="14" fill="{t["raised"]}" stroke="{t["line"]}"/>'
                     + brand(key, cx + 10, yy + 7, 14, brand_color(t, key))
                     + doc.t_("semi", lab, 11, cx + 29, yy + 18, t["text2"]))
        cx += cw + 8
    b.append(f'<g class="{k}">{"".join(chips)}</g>')

    # ── design pass: selection around the name + multiplayer cursor
    sx, sy, sw2, sh = px0 - 6, ny - ns * 0.86, nw + 12, ns * 1.12
    doc.style(f"@keyframes sel{{0%,{pct(10.2)}{{opacity:0}}{pct(10.45)},{pct(12.2)}{{opacity:1}}{pct(12.5)},100%{{opacity:0}}}}"
              f".sel{{animation:sel {T}s linear infinite;opacity:0}}")
    hs = "".join(f'<rect x="{hx - 3.5:.1f}" y="{hy - 3.5:.1f}" width="7" height="7" rx="1.5" fill="#fff" stroke="{t["lilac"]}" stroke-width="1.4"/>'
                 for hx, hy in ((sx, sy), (sx + sw2, sy), (sx, sy + sh), (sx + sw2, sy + sh)))
    dim = f"{round(sw2)} × {round(sh)}"
    dw = W_("codem", dim, 9.5) + 14
    b.append(f'<g class="sel"><rect x="{sx:.1f}" y="{sy:.1f}" width="{sw2:.1f}" height="{sh:.1f}" fill="{t["lilac"]}" fill-opacity=".06" '
             f'stroke="{t["lilac"]}" stroke-width="1.4"/>{hs}'
             f'<rect x="{sx + sw2 / 2 - dw / 2:.1f}" y="{sy + sh + 8:.1f}" width="{dw:.0f}" height="18" rx="5" fill="{t["lilac"]}"/>'
             + doc.t_("codem", dim, 9.5, sx + sw2 / 2, sy + sh + 20.5, t["onAccent"], anchor="middle") + "</g>")
    rest = (wx + ww - 110, wy + wh - 64)
    at_name = (sx + sw2 * 0.62, sy + sh * 0.55)
    at_btn = (px0 + 96, by + 24)
    doc.style(f"@keyframes cur{{0%,{pct(r0 + 1.4)}{{transform:translate({rest[0]}px,{rest[1]}px);opacity:0}}"
              f"{pct(r0 + 1.8)}{{transform:translate({rest[0]}px,{rest[1]}px);opacity:1}}"
              f"{pct(10.1)},{pct(12.1)}{{transform:translate({at_name[0]:.0f}px,{at_name[1]:.0f}px);opacity:1}}"
              f"{pct(12.95)},{pct(13.6)}{{transform:translate({at_btn[0]:.0f}px,{at_btn[1]:.0f}px);opacity:1}}"
              f"{pct(15.4)},{pct(T - .9)}{{transform:translate({rest[0]}px,{rest[1]}px);opacity:1}}"
              f"{pct(T - .4)},100%{{transform:translate({rest[0]}px,{rest[1]}px);opacity:0}}}}"
              f".cur{{animation:cur {T}s {EASE} infinite;transform:translate({rest[0]}px,{rest[1]}px)}}")
    doc.style(f"@keyframes rip{{0%,{pct(13.0)}{{transform:scale(.2);opacity:0}}{pct(13.1)}{{opacity:.5}}{pct(13.9)},100%{{transform:scale(1.8);opacity:0}}}}")
    b.append(f'<circle cx="{at_btn[0]}" cy="{at_btn[1]}" r="16" fill="{t["lilac"]}" style="opacity:0;transform-box:fill-box;'
             f'transform-origin:center;animation:rip {T}s ease-out infinite"/>')
    b.append(f'<g class="cur">{cursor(doc, "neelima", t["accent"])}</g>')
    doc.body = b
    return doc


# ───────────────────────────── link buttons ─────────────────────────────
def link(t, label, sub, ic, primary):
    Wd, Hd = round(GRID / 3, 2), 72
    doc = Doc(Wd, Hd, f"{label}: {sub}", f"{label}. {sub}.", t)
    b = [f'<g transform="translate(4 0)">{shadow(doc, 4, 6, Wd - 16, Hd - 16, 24)}']
    if primary:
        b.append(f'<rect x="4.5" y="4.5" width="{Wd - 17}" height="{Hd - 15}" rx="24.5" fill="{t["fill"]}" stroke="{t["fillLine"]}"/>')
        doc.style(f"@keyframes shine{{0%,55%{{transform:translateX(-80px)}}85%,100%{{transform:translateX({Wd + 40}px)}}}}")
        sg = doc.id("sh")
        doc.defs.append(f'<linearGradient id="{sg}" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                        f'<stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        cp = doc.id("lc")
        doc.defs.append(f'<clipPath id="{cp}"><rect x="4" y="4" width="{Wd - 16}" height="{Hd - 14}" rx="25"/></clipPath>')
        b.append(f'<g clip-path="url(#{cp})"><g style="animation:shine 6s {EASE} infinite"><rect x="0" y="0" width="60" height="{Hd}" '
                 f'fill="url(#{sg})" fill-opacity="{.35 if t is THEMES["dark"] else 1}" transform="skewX(-20)"/></g></g>')
        fg, fg2 = t["onFill"], t["onFill"]
        b.append(f'<circle cx="30" cy="29" r="15" fill="{t["accent"]}" fill-opacity=".14"/>')
    else:
        b.append(f'<rect x="4.5" y="4.5" width="{Wd - 17}" height="{Hd - 15}" rx="24.5" fill="{t["panel"]}" stroke="{t["line2"]}"/>')
        fg, fg2 = t["text"], t["text3"]
        b.append(f'<circle cx="30" cy="29" r="15" fill="{t["raised"]}"/>')
    b.append(icon(ic, 22, 21, 16, fg if primary else t["rose"], 1.8))
    b.append(doc.t_("bold", label, 14, 54, 26, fg))
    b.append(doc.t_("medium", sub, 11, 54, 41, fg2, attrs='opacity=".85"' if primary else ""))
    doc.style(f"@keyframes nud{{0%,70%,100%{{transform:translateX(0)}}80%{{transform:translateX(4px)}}}}")
    b.append(f'<g style="animation:nud 3.2s {EASE} infinite">{icon("arrow", Wd - 50, 21, 16, fg, 2)}</g></g>')
    doc.body = b
    return doc


# ───────────────────────────── metric rings ─────────────────────────────
def metrics(t):
    Wd, Hd = GRID, 214
    items = [("40%", 0.40, "Faster page loads", "rendering & asset tuning", "coral"),
             ("20%", 0.20, "Better Core Web Vitals", "lazy loading & code splitting", "rose"),
             ("50%", 0.50, "Fewer release errors", "Git workflows & CI/CD", "lilac"),
             ("99.9%", 0.999, "Production uptime", "on Vercel & Netlify", "mint")]
    doc = Doc(Wd, Hd, "Impact in numbers", "; ".join(f"{n} {a} {b}" for n, _, a, b, _ in items), t)
    b = [shadow(doc, 8, 6, Wd - 16, Hd - 22, 24),
         f'<rect x="8.5" y="6.5" width="{Wd - 17}" height="{Hd - 23}" rx="24" fill="{t["panel"]}" stroke="{t["line"]}"/>']
    R = 36
    C = 2 * math.pi * R
    doc.style("@keyframes spin{to{transform:rotate(360deg)}}")
    for i, (num, v, l1, l2, col) in enumerate(items):
        cx = 8 + (Wd - 16) * (i + .5) / 4
        cy = 76
        if i:
            b.append(f'<rect x="{8 + (Wd - 16) * i / 4:.0f}" y="40" width="1" height="{Hd - 90}" fill="{t["line"]}"/>')
        k = doc.id("rg")
        doc.style(f"@keyframes {k}{{from{{stroke-dashoffset:{C:.1f}}}}}")
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t["track"]}" stroke-width="7"/>')
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t[col]}" stroke-width="7" stroke-linecap="round" '
                 f'stroke-dasharray="{C:.1f}" stroke-dashoffset="{C * (1 - v):.1f}" transform="rotate(-90 {cx} {cy})" '
                 f'style="animation:{k} 1.8s {SOFT} backwards;animation-delay:{.2 + i * .18:.2f}s"/>')
        b.append(f'<g transform="translate({cx} {cy})"><g style="animation:spin {9 + i * 2}s linear infinite">'
                 f'<circle cx="{R}" cy="0" r="2.2" fill="{t["panel"]}" opacity=".9"/></g></g>')
        b.append(doc.t_("heavy", num, fit("heavy", num, 22, 56), cx, cy + 8, t["text"], anchor="middle"))
        b.append(doc.t_("bold", l1, 13.5, cx, cy + 70, t["text"], anchor="middle"))
        b.append(doc.t_("body", l2, 11.5, cx, cy + 89, t["text3"], anchor="middle"))
    doc.body = b
    return doc


# ───────────────────────────── section titles ─────────────────────────────
def title(t, comp, comment):
    Wd, Hd = GRID, 46
    doc = Doc(Wd, Hd, comp, f"Section: {comp}. {comment}", t)
    b = []
    x = 8
    s, w = doc.text("codeb", "<", 21, x, 30, t["text3"])
    b.append(s)
    x += w + 1
    s, w = doc.text("codeb", comp, 21, x, 30, t["coral"])
    b.append(s)
    x += w + 7
    s, w = doc.text("codeb", "/>", 21, x, 30, t["text3"])
    b.append(s)
    x += w + 6
    doc.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}")
    b.append(f'<rect x="{x:.1f}" y="12" width="2.2" height="23" rx="1" fill="{t["rose"]}" style="animation:blink 1.1s steps(1) infinite"/>')
    cw = W_("code", comment, 11.5)
    lx0, lx1 = x + 22, Wd - cw - 22
    doc.style("@keyframes draw{from{transform:scaleX(0)}}")
    b.append(f'<rect x="{lx0:.0f}" y="23.5" width="{lx1 - lx0:.0f}" height="1.2" fill="{t["line2"]}" '
             f'style="transform-box:fill-box;transform-origin:left;animation:draw 1.4s {SOFT} backwards"/>')
    b.append(doc.t_("code", comment, 11.5, Wd - 8, 28, t["text3"], anchor="end"))
    doc.body = b
    return doc


# ───────────────────────────── project mockups ─────────────────────────────
def project(t, kind, eyebrow, head, body, tags, metric):
    Wd, Hd = GRID // 2, 322
    doc = Doc(Wd, Hd, head, f"{eyebrow}. {head}. {body} {metric or ''} Built with {', '.join(tags)}.", t)
    b = [shadow(doc, 8, 6, Wd - 16, Hd - 21, 22),
         f'<rect x="8.5" y="6.5" width="{Wd - 17}" height="{Hd - 21}" rx="22" fill="{t["panel"]}" stroke="{t["line"]}"/>']
    mx, my, mw, mh = 22, 20, Wd - 44, 146
    cp = doc.id("pm")
    doc.defs.append(f'<clipPath id="{cp}"><rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="12"/></clipPath>')
    b.append(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="12" fill="{t["canvas"]}"/>')
    b.append(f'<g clip-path="url(#{cp})"><rect x="{mx}" y="{my}" width="{mw}" height="24" fill="{t["chrome"]}"/></g>')
    for i, c in enumerate(("#FF6B6B", "#FFC24B", "#3DD68C")):
        b.append(f'<circle cx="{mx + 14 + i * 11}" cy="{my + 12}" r="3.4" fill="{c}"/>')
    D = 7
    if kind == "crm":
        b.append(doc.t_("codem", "crm / pipeline", 8.5, mx + mw / 2, my + 15, t["text3"], anchor="middle"))
        sx, sy = mx, my + 24
        b.append(f'<g clip-path="url(#{cp})"><rect x="{sx}" y="{sy}" width="74" height="{mh - 24}" fill="{t["panel"]}"/>'
                 f'<rect x="{sx + 73.5}" y="{sy}" width="1" height="{mh - 24}" fill="{t["line"]}"/></g>')
        for i, lab in enumerate(("Pipeline", "Contacts", "Deals", "Reports")):
            yy = sy + 14 + i * 26
            if i == 0:
                b.append(f'<rect x="{sx + 8}" y="{yy - 4}" width="58" height="20" rx="6" fill="{t["fill"]}"/>')
            b.append(doc.t_("semi", lab, 9, sx + 16, yy + 9.5, t["onFill"] if i == 0 else t["text2"]))
        kx = sx + 86
        for i, l in enumerate(("Pipeline", "Contacts", "Win rate")):
            bx = kx + i * 96
            b.append(f'<rect x="{bx}" y="{sy + 10}" width="84" height="40" rx="8" fill="{t["panel"]}" stroke="{t["line"]}"/>')
            b.append(f'<rect x="{bx + 10}" y="{sy + 19}" width="{38 + i * 6}" height="9" rx="4.5" fill="{t["line2"]}"/>')
            b.append(doc.t_("medium", l, 8.5, bx + 10, sy + 42, t["text3"]))
        doc.style("@keyframes grow{0%,8%{transform:scaleY(.08)}30%,86%{transform:scaleY(1)}96%,100%{transform:scaleY(.08)}}")
        base = my + mh - 12
        vals = [.35, .55, .42, .7, .62, .88, .76, .95]
        for i, v in enumerate(vals):
            bx = kx + 6 + i * 35
            h = 48 * v
            b.append(f'<rect x="{bx}" y="{base - h:.1f}" width="20" height="{h:.1f}" rx="5" '
                     f'fill="{t["accent"]}" fill-opacity="{.55 + v * .45:.2f}" '
                     f'style="transform-box:fill-box;transform-origin:bottom;animation:grow {D}s {SOFT} infinite;animation-delay:{i * .12:.2f}s"/>')
        b.append(f'<rect x="{kx}" y="{base + .5}" width="{mw - 98}" height="1" fill="{t["line2"]}"/>')
    elif kind == "live":
        b.append(doc.t_("codem", "app / live chat · checkout", 8.5, mx + mw / 2, my + 15, t["text3"], anchor="middle"))
        sy, sh = my + 24, mh - 24
        cw = 210
        b.append(f'<g clip-path="url(#{cp})"><rect x="{mx}" y="{sy}" width="{cw}" height="{sh}" fill="{t["panel"]}"/>'
                 f'<rect x="{mx + cw - .5}" y="{sy}" width="1" height="{sh}" fill="{t["line"]}"/></g>')
        b.append(f'<circle cx="{mx + 14}" cy="{sy + 14}" r="3.2" fill="{t["mint"]}"/>'
                 + doc.t_("bold", "Live chat", 9.5, mx + 23, sy + 17.5, t["text"])
                 + doc.t_("medium", "WebSocket", 8, mx + cw - 12, sy + 17, t["text3"], anchor="end"))
        doc.style("@keyframes m1{0%,6%{opacity:0;transform:translateY(6px)}12%,90%{opacity:1;transform:none}97%,100%{opacity:0}}"
                  "@keyframes m2{0%,26%{opacity:0;transform:translateY(6px)}32%,90%{opacity:1;transform:none}97%,100%{opacity:0}}"
                  "@keyframes m3{0%,46%{opacity:0;transform:translateY(6px)}52%,90%{opacity:1;transform:none}97%,100%{opacity:0}}")
        msgs = [("in", "Hi! Can I upgrade my plan?", "m1"), ("out", "Sure! Here's a secure link.", "m2"),
                ("in", "Paid. That was quick!", "m3")]
        for i, (who, txt, k) in enumerate(msgs):
            tw = W_("medium", txt, 8.5) + 18
            yy = sy + 30 + i * 28
            bx = mx + 10 if who == "in" else mx + cw - 10 - tw
            fill = t["raised"] if who == "in" else t["fill"]
            col = t["text2"] if who == "in" else t["onFill"]
            b.append(f'<g style="animation:{k} {D}s {SOFT} infinite"><rect x="{bx:.1f}" y="{yy}" width="{tw:.1f}" height="21" rx="10.5" fill="{fill}"/>'
                     + doc.t_("medium", txt, 8.5, bx + 9, yy + 13.8, col) + "</g>")
        px = mx + cw + 14
        pw = mw - cw - 28
        b.append(doc.t_("bold", "Checkout", 9.5, px, sy + 17.5, t["text"])
                 + doc.t_("heavy", "$49.00", 17, px, sy + 42, t["text"])
                 + f'<rect x="{px}" y="{sy + 52}" width="{pw}" height="22" rx="6" fill="{t["panel"]}" stroke="{t["line"]}"/>'
                 + doc.t_("code", "•••• 4242", 8.5, px + 8, sy + 66.5, t["text2"])
                 + doc.t_("medium", "12/28", 8, px + pw - 8, sy + 66, t["text3"], anchor="end"))
        doc.style("@keyframes payA{0%,40%{opacity:1}46%,100%{opacity:0}}@keyframes payB{0%,40%{opacity:0}46%,92%{opacity:1}98%,100%{opacity:0}}")
        by = sy + 82
        b.append(f'<g style="animation:payA {D}s {EASE} infinite"><rect x="{px}" y="{by}" width="{pw}" height="24" rx="12" fill="{t["accent"]}"/>'
                 + doc.t_("bold", "Pay $49", 9.5, px + pw / 2, by + 15.5, t["onAccent"], anchor="middle") + "</g>"
                 + f'<g style="opacity:0;animation:payB {D}s {EASE} infinite"><rect x="{px}" y="{by}" width="{pw}" height="24" rx="12" fill="{t["mint"]}" fill-opacity=".16"/>'
                 + icon("check", px + pw / 2 - 26, by + 5, 14, t["mintText"], 2.2)
                 + doc.t_("bold", "Paid", 9.5, px + pw / 2 - 8, by + 15.5, t["mintText"]) + "</g>")
    else:
        b.append(doc.t_("codem", "cart.tsx · AI review", 8.5, mx + mw / 2, my + 15, t["text3"], anchor="middle"))
        ex, ey = mx, my + 24
        b.append(f'<g clip-path="url(#{cp})"><rect x="{ex}" y="{ey}" width="{mw}" height="{mh - 24}" fill="{ED["bg"]}"/></g>')
        rows = [("const", "kw", "items = useSelector(s => s.cart)", "plain", None),
                ("const", "kw", "total = items.reduce(sum, 0)", "plain", "del"),
                ("const", "kw", "total = useMemo(() => ..., [items])", "plain", "add"),
                ("return", "kw", "<Cart total={total} />", "tag", None)]
        for i, (k1, c1, rest, c2, mark) in enumerate(rows):
            yy = ey + 20 + i * 18
            if mark:
                col = "#F87171" if mark == "del" else "#34D399"
                b.append(f'<rect x="{ex}" y="{yy - 13}" width="{mw}" height="19" fill="{col}" fill-opacity=".14"/>'
                         f'<rect x="{ex}" y="{yy - 13}" width="2.5" height="19" fill="{col}"/>')
                b.append(doc.t_("codeb", "-" if mark == "del" else "+", 10, ex + 8, yy, col))
            b.append(doc.t_("code", f"{i + 12}", 9, ex + 30, yy, ED["gutter"], anchor="end"))
            s, w = doc.text("code", k1, 10, ex + 38, yy, ED[c1])
            b.append(s)
            b.append(doc.t_("code", " " + rest, 10, ex + 38 + w, yy, ED[c2]))
        doc.style("@keyframes pop{0%,25%{opacity:0;transform:translateY(8px) scale(.96)}32%,88%{opacity:1;transform:none}95%,100%{opacity:0}}")
        bx, byy, bw = ex + 70, ey + 78, mw - 82
        msg = "Memoize this: it re-runs on every render."
        b.append(f'<g style="animation:pop {D}s {SOFT} infinite"><rect x="{bx}" y="{byy}" width="{bw}" height="40" rx="10" fill="{t["panel"]}" stroke="{t["line2"]}"/>'
                 f'<rect x="{bx + 8}" y="{byy + 8}" width="24" height="24" rx="7" fill="{grad(doc, bx + 8, 0, bx + 32, 0)}"/>'
                 + brand("claude", bx + 13, byy + 13, 14, t["onAccent"])
                 + doc.t_("bold", "AI review", 9.5, bx + 40, byy + 18, t["text"])
                 + doc.t_("body", msg, fit("body", msg, 9.5, bw - 50), bx + 40, byy + 31, t["text2"]) + "</g>")
    b.append(f'<rect x="{mx + .5}" y="{my + .5}" width="{mw - 1}" height="{mh - 1}" rx="12" fill="none" stroke="{t["line"]}"/>')
    ty = my + mh + 30
    b.append(doc.t_("codeb", eyebrow, 9.5, 24, ty, t["rose"], ls=1.2))
    b.append(doc.t_("heavy", head, 17, 24, ty + 25, t["text"]))
    if metric:
        mw2 = W_("bold", metric, 11) + 22
        b.append(f'<rect x="{Wd - 24 - mw2:.0f}" y="{ty - 13}" width="{mw2:.0f}" height="22" rx="11" fill="{t["tint"]}"/>'
                 + doc.t_("bold", metric, 11, Wd - 24 - mw2 / 2, ty + 2, t["lilac"], anchor="middle"))
    for i, l in enumerate(wrap("body", body, 12, Wd - 48)[:2]):
        b.append(doc.t_("body", l, 12, 24, ty + 47 + i * 18, t["text2"]))
    x = 24
    for tag in tags:
        tw = W_("semi", tag, 10.5) + 20
        b.append(f'<rect x="{x}" y="{Hd - 50}" width="{tw:.0f}" height="22" rx="11" fill="{t["raised"]}"/>'
                 + doc.t_("semi", tag, 10.5, x + 10, Hd - 35, t["text2"]))
        x += tw + 6
    doc.body = b
    return doc


def stack_all(t):
    """All six tool groups in one panel: 2 columns x 3 docks, icons magnify with a tooltip in turn."""
    Wd = GRID
    S, GAP, RH = 34, 6, 72
    groups = [g for pair in DOCKS for g in pair]
    Hd = 34 + 3 * RH + 6
    names = " | ".join(f"{g}: " + ", ".join(n for _, n in items) for g, items in groups)
    doc = Doc(Wd, Hd, "Tech stack", names, t)
    b = []
    for gi, (g, items) in enumerate(groups):
        col, row = gi % 2, gi // 2
        ox, sw = 8 + col * 428, 412
        sy = 34 + row * RH
        b.append(shadow(doc, ox, sy, sw, 50, 16))
        b.append(f'<rect x="{ox}" y="{sy}" width="{sw}" height="50" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>')
        b.append(f'<rect x="{ox + 14}" y="{sy + 17}" width="3" height="16" rx="1.5" fill="{t["accent"]}"/>')
        b.append(doc.t_("bold", g, 11.5, ox + 24, sy + 29.5, t["text"]))
        n = len(items)
        x0 = ox + sw - 10 - n * S - (n - 1) * GAP
        D = n * 0.7 + 2.0
        span = 0.7 / D * 100
        k = f"mg{n}"
        doc.style(f"@keyframes {k}{{0%{{transform:translateY(0) scale(1)}}{span * .5:.2f}%{{transform:translateY(-6px) scale(1.18)}}"
                  f"{span:.2f}%,100%{{transform:translateY(0) scale(1)}}}}"
                  f"@keyframes {k}t{{0%{{opacity:0;transform:translateY(4px)}}{span * .25:.2f}%,{span * .8:.2f}%{{opacity:1;transform:none}}"
                  f"{span * 1.05:.2f}%,100%{{opacity:0}}}}")
        for i, (key, label) in enumerate(items):
            x = x0 + i * (S + GAP)
            y = sy + 8
            delay = i * 0.7 + gi * 0.45
            tile = f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="11" fill="{t["raised"]}" stroke="{t["line"]}"/>'
            if key in ICONS:
                tile += brand(key, x + 8, y + 8, 18, brand_color(t, key))
            else:
                mono = {"playwright": "Pw", "zustand": "Zu", "s3": "S3"}[key]
                tile += doc.t_("heavy", mono, 12.5, x + S / 2, y + S / 2 + 4.5, t["text2"], anchor="middle")
            b.append(f'<g style="transform-box:fill-box;transform-origin:bottom;animation:{k} {D:.1f}s {EASE} infinite;'
                     f'animation-delay:{delay:.2f}s">{tile}</g>')
            tw = W_("semi", label, 10) + 14
            tx = min(max(x + S / 2 - tw / 2, 2), Wd - tw - 2)
            b.append(f'<g style="opacity:0;animation:{k}t {D:.1f}s {EASE} infinite;animation-delay:{delay:.2f}s">'
                     f'<rect x="{tx:.1f}" y="{sy - 30}" width="{tw:.0f}" height="20" rx="6" fill="{t["tooltip"]}"/>'
                     f'<path d="M{x + S / 2 - 4} {sy - 10.5}l4 4 4-4z" fill="{t["tooltip"]}"/>'
                     + doc.t_("semi", label, 10, tx + tw / 2, sy - 16.5, t["tooltipText"], anchor="middle") + "</g>")
    doc.body = b
    return doc


def experience(t):
    """Career timeline: the line draws in, each role rises in turn, the current role pulses."""
    Wd, Hd = GRID, 240
    roles = [("Evtaar", "Frontend Developer", "Feb 2026 – Present", "Current role",
              "React dashboards and CRMs with live chat, Stripe payments and PDF documents."),
             ("Techenhance", "Frontend Developer", "Apr 2025 – Jun 2025", "40% less manual tracking",
              "A Next.js and TypeScript CRM with GraphQL reporting and 20+ components."),
             ("Remote Contracting", "Frontend Developer", "Jul 2024 – Mar 2025", "40% faster page loads",
              "Responsive interfaces and 99.9% uptime on Vercel and Netlify."),
             ("AGM Global Solutions", "Frontend Developer", "May 2023 – Jun 2024", "35% more engagement",
              "React and Next.js apps tuned with lazy loading and code splitting.")]
    doc = Doc(Wd, Hd, "Experience", " ".join(f"{c}, {r}, {d}: {m}. {b}" for c, r, d, m, b in roles), t)
    b = [shadow(doc, 8, 6, Wd - 16, Hd - 22, 24),
         f'<rect x="8.5" y="6.5" width="{Wd - 17}" height="{Hd - 23}" rx="24" fill="{t["panel"]}" stroke="{t["line"]}"/>']
    x0, cw, ly = 34, (Wd - 16 - 52) / 4, 62
    doc.style("@keyframes draw{from{transform:scaleX(0)}}"
              "@keyframes rise{from{opacity:0;transform:translateY(10px)}}"
              "@keyframes dot{from{opacity:0;transform:scale(.2)}}")
    b.append(f'<rect x="{x0}" y="{ly - .75}" width="{Wd - 2 * x0}" height="1.5" rx=".75" fill="{t["line2"]}" '
             f'style="transform-box:fill-box;transform-origin:left;animation:draw 1.6s {SOFT} .3s backwards"/>')
    for i, (co, role, dates, chip, body) in enumerate(roles):
        x = x0 + i * cw
        dl = .45 + i * .22
        dot = (dot_pulse(doc, x + 6, ly, 6, t["accent"]) if i == 0 else
               f'<circle cx="{x + 6}" cy="{ly}" r="6" fill="{t["panel"]}" stroke="{t["accent"]}" stroke-width="2"/>')
        b.append(f'<g style="transform-box:fill-box;transform-origin:center;animation:dot .6s {SOFT} {dl:.2f}s backwards">{dot}</g>')
        g = [doc.t_("codem", dates, 10, x, 38, t["text3"]),
             doc.t_("heavy", co, fit("heavy", co, 15.5, cw - 18), x, 98, t["text"]),
             doc.t_("medium", role, 11.5, x, 116, t["text3"])]
        tw = W_("bold", chip, 10.5) + 20
        g.append(f'<rect x="{x}" y="128" width="{tw:.0f}" height="22" rx="11" fill="{t["fill"]}"/>'
                 + doc.t_("bold", chip, 10.5, x + 10, 143, t["onFill"]))
        for j, l in enumerate(wrap("body", body, 11.5, cw - 22)[:3]):
            g.append(doc.t_("body", l, 11.5, x, 172 + j * 17, t["text2"]))
        b.append(f'<g style="animation:rise .8s {SOFT} {dl + .1:.2f}s backwards">{"".join(g)}</g>')
    doc.body = b
    return doc


def chat(t):
    Wd, Hd = 840, 306
    doc = Doc(Wd, Hd, "Let's build something beautiful",
              "A chat from Neelima: Looking for a frontend engineer who sweats every pixel and every millisecond? "
              "Let's build something beautiful together. Email neelimaakkiraju2001@gmail.com", t)
    b = [canvas(doc, Wd, Hd, blobs=[(0.1, 0.9, 0.5, "blobB", "bA"), (0.9, 0.1, 0.5, "blobA", "bB"), (0.5, 0.5, 0.35, "blobC", "bA")])]
    cw, chh = 520, 258
    cx, cy = Wd / 2 - cw / 2, 22
    ch, cp = window_chrome(doc, cx, cy, cw, chh, 20, chrome_h=58, lights=False)
    b.append(ch)
    ax, ay = cx + 34, cy + 29
    b.append(f'<circle cx="{ax}" cy="{ay}" r="17" fill="{t["fill"]}" stroke="{t["fillLine"]}"/>'
             + doc.t_("heavy", "N", 15, ax, ay + 5.5, t["onFill"], anchor="middle"))
    b.append(f'<circle cx="{ax + 12}" cy="{ay + 12}" r="5" fill="{t["mint"]}" stroke="{t["chrome"]}" stroke-width="2"/>')
    b.append(doc.t_("bold", "Neelima Akkiraju", 14, ax + 28, ay - 2, t["text"]))
    b.append(doc.t_("medium", "Online · usually replies within a day", 11, ax + 28, ay + 14, t["text3"]))
    T = 14.0

    def pct(s):
        return f"{s / T * 100:.2f}%"

    def show(at, cls):
        doc.style(f"@keyframes {cls}{{0%,{pct(at)}{{opacity:0;transform:translateY(10px)}}{pct(at + .45)},{pct(T - .8)}{{opacity:1;transform:none}}"
                  f"{pct(T - .3)},100%{{opacity:0;transform:none}}}}.{cls}{{animation:{cls} {T}s {SOFT} infinite}}")
        return cls

    def typing(at, until, x, y):
        k = f"ty{int(at * 10)}"
        doc.style(f"@keyframes {k}{{0%,{pct(at)}{{opacity:0}}{pct(at + .2)},{pct(until)}{{opacity:1}}{pct(until + .15)},100%{{opacity:0}}}}"
                  "@keyframes bob{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-4px)}}")
        dots = "".join(f'<circle cx="{x + 18 + i * 11}" cy="{y + 17}" r="3.2" fill="{t["text3"]}" style="animation:bob 1s {EASE} infinite;'
                       f'animation-delay:{i * .15}s"/>' for i in range(3))
        return (f'<g style="opacity:0;animation:{k} {T}s linear infinite"><rect x="{x}" y="{y}" width="58" height="34" rx="17" '
                f'fill="{t["raised"]}"/>{dots}</g>')

    def bubble(x, y, lines, cls):
        lw = max(W_("medium", l, 13) for l in lines) + 32
        h = 22 + len(lines) * 19
        r = (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{lw:.0f}" height="{h}" rx="16" fill="{t["raised"]}"/>'
             + "".join(doc.t_("medium", l, 13, x + 16, y + 25 + i * 19, t["text"]) for i, l in enumerate(lines)) + "</g>")
        return r, h

    bx = cx + 24
    y = cy + 74
    b.append(typing(0.4, 1.6, bx, y))
    s, h = bubble(bx, y, ["Hi there! Looking for a frontend engineer", "who sweats every pixel and every millisecond?"], show(1.6, "m1"))
    b.append(s)
    y += h + 10
    b.append(typing(3.0, 4.2, bx, y))
    s, h = bubble(bx, y, ["Let's build something beautiful together."], show(4.2, "m2"))
    b.append(s)
    y += h + 14
    mail = "neelimaakkiraju2001@gmail.com"
    mw = W_("semi", mail, 12.5) + 60
    k = show(5.6, "m3")
    b.append(f'<g class="{k}"><rect x="{bx}" y="{y}" width="{mw:.0f}" height="38" rx="19" fill="{t["fill"]}" stroke="{t["fillLine"]}"/>'
             + icon("mail", bx + 16, y + 10, 18, t["onFill"], 1.8)
             + doc.t_("semi", mail, 12.5, bx + 42, y + 24, t["onFill"]) + "</g>")
    doc.body = b
    return doc


# ───────────────────────────── build ─────────────────────────────
DOCKS = [
    [("Frontend core", [("react", "React"), ("nextjs", "Next.js"), ("typescript", "TypeScript"), ("javascript", "JavaScript"),
                        ("html5", "HTML5"), ("css", "CSS3")]),
     ("Styling & UI", [("tailwind", "Tailwind CSS"), ("bootstrap", "Bootstrap"), ("figma", "Figma")])],
    [("State & APIs", [("redux", "Redux"), ("reactquery", "TanStack Query"), ("graphql", "GraphQL"), ("socketio", "WebSockets")]),
     ("Integrations", [("stripe", "Stripe"), ("google", "Google Auth & gtag"), ("s3", "AWS S3")])],
    [("Build & testing", [("vite", "Vite"), ("webpack", "Webpack"), ("jest", "Jest"), ("vitest", "Vitest")]),
     ("DevOps & delivery", [("git", "Git"), ("github", "GitHub"), ("ghactions", "GitHub Actions"), ("vercel", "Vercel"),
                            ("netlify", "Netlify")])],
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
        w("hero.svg", hero(t).pad(8, 8))
        w("link-portfolio.svg", link(t, "View portfolio", "Projects & case studies", "globe", True))
        w("link-email.svg", link(t, "Email me", "Let's talk", "mail", False))
        w("link-resume.svg", link(t, "Resume", "View my CV", "doc", False))
        w("metrics.svg", metrics(t))
        w("experience.svg", experience(t))
        for key, comp, comment in (("about", "AboutMe", "// who I am"), ("experience", "Experience", "// where I've shipped"),
                                   ("projects", "Work", "// shipped to production"), ("stack", "Stack", "// tools I use")):
            w(f"title-{key}.svg", title(t, comp, comment))
        w("project-live.svg", project(t, "live", "EVTAAR · 2026 – NOW", "Real-time CRM & Payments",
                                      "Production dashboards with a WebSocket live chat, Stripe checkout, Google sign-in "
                                      "and PDF documents stored on AWS S3.",
                                      ["React", "WebSockets", "Stripe", "AWS S3"], None))
        w("project-crm.svg", project(t, "crm", "TECHENHANCE · 2025", "CRM Platform",
                                     "A Next.js CRM with automated workflows, plus GraphQL and REST reporting and "
                                     "filtering modules.",
                                     ["Next.js", "TypeScript", "GraphQL", "Tailwind CSS"], "40% less manual tracking"))
        w("stack.svg", stack_all(t))
        w("chat.svg", chat(t).pad(8, 8))
    from coder import coder
    for name, t in THEMES.items():
        sizes[f"{name}/coder.svg"] = write(f"{name}/coder.svg", coder(Doc, t, IC, dark=name == "dark").pad(0, 8))
    sizes["compact/hero.svg"] = write("compact/hero.svg", hero(THEMES["light"], compact=True))
    sizes["compact/hero-dark.svg"] = write("compact/hero-dark.svg", hero(THEMES["dark"], compact=True))
    print(f"{len(sizes)} files, {sum(sizes.values()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
