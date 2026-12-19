"""Animated illustration: a girl coding at her laptop (original artwork, cool palette).

Imported by build.py, which writes assets/readme/coder.svg. One self-contained file that sits on
its own soft card, so it reads well on both light and dark GitHub themes.
"""

PAL = {
    "light": dict(bg1="#F5F1FF", bg2="#F8F3FF", bg3="#F1ECFE", b1="#DDD6FE", b2="#EDE9FE", b3="#E9D5FF", bo=0.9,
                  edge="#E6DFF7", card="#FFFFFF", cardTop="#F7F4FF", ink="#2A1F4D", desk="#CDBDF7", desk2="#BBA7F2", steam="#C4B5FD", lap1="#EFEAFF", lap2="#DCD1FC", lapE="#BCA9F7", base="#A893F0"),
    "dark": dict(bg1="#120E20", bg2="#151026", bg3="#110D1E", b1="#3B2380", b2="#2E1A5E", b3="#3A1E6B", bo=0.55,
                 edge="#2A2440", card="#1A1530", cardTop="#211B3A", ink="#ECE9F7", desk="#3A2C6B", desk2="#2E2358", steam="#8B7CC9", lap1="#3D3080", lap2="#2C2360", lapE="#5A47A3", base="#46378F"),
}


def coder(Doc, t, IC, dark=False):
    P = PAL["dark" if dark else "light"]
    W, H = 400, 320
    d = Doc(W, H, "Neelima coding",
            "Illustration of a girl with headphones and glasses happily coding on her laptop, "
            "with a coffee mug, a plant and floating code snippets.", t)
    ease = "cubic-bezier(.45,0,.55,1)"
    d.style(
        f"@keyframes bob{{0%,100%{{transform:translateY(0) rotate(0)}}50%{{transform:translateY(1.6px) rotate(-1.2deg)}}}}"
        "@keyframes blink{0%,44%,48%,100%{transform:scaleY(1)}46%{transform:scaleY(.1)}}"
        "@keyframes glow{0%,100%{opacity:.05}50%{opacity:.16}}"
        "@keyframes tapL{0%,100%{transform:translateY(0)}25%{transform:translateY(-2.5px)}50%{transform:translateY(0)}}"
        "@keyframes tapR{0%,100%{transform:translateY(0)}60%{transform:translateY(-2.5px)}80%{transform:translateY(0)}}"
        "@keyframes steam{0%{opacity:0;transform:translateY(6px)}30%{opacity:.8}100%{opacity:0;transform:translateY(-18px)}}"
        f"@keyframes sway{{0%,100%{{transform:rotate(-3deg)}}50%{{transform:rotate(3deg)}}}}"
        f"@keyframes float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-6px)}}}}"
        "@keyframes twk{0%,100%{transform:scale(.6);opacity:.35}50%{transform:scale(1);opacity:1}}"
        "@keyframes type{0%,8%{transform:scaleX(0)}28%,82%{transform:scaleX(1)}92%,100%{transform:scaleX(0)}}"
        "@keyframes logo{0%,100%{opacity:.75}50%{opacity:1}}"
        "@keyframes hair{0%,100%{transform:skewX(0)}50%{transform:skewX(1.5deg)}}"
        f".fb{{transform-box:fill-box}}"
    )

    def lg(id_, x1, y1, x2, y2, stops):
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        d.defs.append(f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')

    def rg(id_, c, op):
        d.defs.append(f'<radialGradient id="{id_}"><stop offset="0" stop-color="{c}" stop-opacity="{op}"/>'
                      f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')

    lg("cbg", 0, 0, 1, 1, [(0, P["bg1"]), (.55, P["bg2"]), (1, P["bg3"])])
    lg("csw", 0, 0, 0, 1, [(0, "#A78BFA"), (1, "#7C3AED")])
    lg("clp", 0, 0, 1, 1, [(0, P["lap1"]), (1, P["lap2"])])
    lg("clg", 0, 0, 1, 1, [(0, "#C084FC"), (1, "#7C3AED")])
    lg("chr", 0, 0, 0, 1, [(0, "#3A2E5E"), (1, "#251C40")])
    rg("cb1", P["b1"], P["bo"])
    rg("cb2", P["b2"], P["bo"])
    rg("cb3", P["b3"], P["bo"])
    d.defs.append(f'<clipPath id="ccl"><rect width="{W}" height="{H}" rx="26"/></clipPath>')

    b = [f'<g clip-path="url(#ccl)"><rect width="{W}" height="{H}" fill="url(#cbg)"/>'
         '<g class="bA"><circle cx="60" cy="50" r="130" fill="url(#cb1)"/></g>'
         '<g class="bB"><circle cx="370" cy="110" r="120" fill="url(#cb2)"/></g>'
         '<g class="bA"><circle cx="280" cy="340" r="150" fill="url(#cb3)"/></g></g>',
         f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="26" fill="none" stroke="{P["edge"]}"/>']
    d.style("@keyframes bA{0%,100%{transform:translate(0,0)}50%{transform:translate(24px,16px)}}"
            "@keyframes bB{0%,100%{transform:translate(0,0)}50%{transform:translate(-26px,-12px)}}"
            f".bA{{animation:bA 18s {ease} infinite}}.bB{{animation:bB 22s {ease} infinite}}")

    # floating code card
    bars = [(70, "#A78BFA"), (50, "#C084FC"), (84, "#C4B5FD"), (40, "#A78BFA")]
    card = [f'<rect x="26" y="34" width="120" height="88" rx="12" fill="{P["card"]}" fill-opacity=".92" stroke="{P["edge"]}"/>',
            f'<rect x="26" y="34" width="120" height="20" rx="12" fill="{P["cardTop"]}"/><rect x="26" y="46" width="120" height="8" fill="{P["cardTop"]}"/>']
    for i, c in enumerate(("#FF8FA3", "#FFD166", "#D8B4FE")):
        card.append(f'<circle cx="{38 + i * 9}" cy="44" r="2.8" fill="{c}"/>')
    for i, (w, c) in enumerate(bars):
        card.append(f'<rect class="fb" x="{38 + (i % 2) * 8}" y="{64 + i * 13}" width="{w}" height="6" rx="3" fill="{c}" '
                    f'style="transform-origin:left;animation:type 6s {ease} infinite;animation-delay:{i * .35}s"/>')
    b.append(f'<g style="animation:float 6s {ease} infinite">{"".join(card)}</g>')

    # "</>" chip and build toast
    chip = (f'<rect x="286" y="30" width="76" height="32" rx="16" fill="{P["card"]}" fill-opacity=".95" stroke="{P["edge"]}"/>'
            + d.t_("codeb", "</>", 14, 324, 51.5, "#7C3AED", anchor="middle"))
    b.append(f'<g style="animation:float 5s {ease} infinite;animation-delay:-1.5s">{chip}</g>')
    toast = (f'<rect x="20" y="146" width="118" height="30" rx="15" fill="{P["card"]}" fill-opacity=".95" stroke="{P["edge"]}"/>'
             '<circle cx="37" cy="161" r="8" fill="#A855F7"/>'
             '<path d="M33.5 161l2.4 2.4 4.6-4.8" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
             + d.t_("semi", "Build passed", 10.5, 51, 164.8, P["ink"]))
    b.append(f'<g style="animation:float 7s {ease} infinite;animation-delay:-3s">{toast}</g>')
    # sparkles
    for i, (x, y, s) in enumerate(((176, 40, 12), (252, 76, 9), (346, 150, 11), (120, 200, 8))):
        b.append(f'<g transform="translate({x - s / 2} {y - s / 2}) scale({s / 24})"><path class="fb" d="{IC["spark"]}" '
                 f'fill="{["#A78BFA", "#C084FC", "#A78BFA", "#C4B5FD"][i]}" style="transform-origin:center;'
                 f'animation:twk {2.4 + i * .5}s {ease} infinite;animation-delay:{i * .6}s"/></g>')

    # desk
    b.append(f'<rect x="16" y="262" width="368" height="12" rx="6" fill="{P["desk"]}"/>'
             f'<rect x="16" y="268" width="368" height="6" rx="3" fill="{P["desk2"]}"/>')

    # plant
    leaves = ''.join(f'<ellipse cx="{77 + dx}" cy="{214 + dy}" rx="7" ry="17" fill="{c}" transform="rotate({r} {77 + dx} {230})"/>'
                     for dx, dy, r, c in ((-9, 4, -28, "#4ADE80"), (0, -2, 0, "#22C55E"), (9, 4, 28, "#86EFAC"), (-4, 8, -55, "#34D399"), (5, 8, 52, "#4ADE80")))
    b.append(f'<g class="fb" style="transform-origin:50% 100%;animation:sway 5s {ease} infinite">{leaves}</g>'
             '<path d="M62 232h30l-4 30H66z" fill="#A78BFA"/><rect x="60" y="228" width="34" height="7" rx="3.5" fill="#8B5CF6"/>')

    # mug + steam
    for i, x in enumerate((306, 315, 324)):
        b.append(f'<path d="M{x} 222c-4-5 4-8 0-14" fill="none" stroke="{P["steam"]}" stroke-width="2.2" stroke-linecap="round" '
                 f'style="opacity:0;animation:steam 2.8s ease-out infinite;animation-delay:{i * .9}s"/>')
    b.append('<path d="M331 234h5a7 7 0 0 1 0 14h-5" fill="none" stroke="#D8B4FE" stroke-width="3.5"/>'
             '<rect x="300" y="226" width="32" height="36" rx="7" fill="#E9D5FF"/>'
             '<rect x="300" y="226" width="32" height="7" rx="3.5" fill="#D8B4FE"/>')

    # ── girl
    girl = []
    girl.append('<g class="fb" style="transform-origin:50% 0;animation:hair 4s ease-in-out infinite">'
                '<path d="M148 122C146 70 254 70 252 122L262 214C238 226 162 226 138 214Z" fill="url(#chr)"/></g>')
    girl.append('<path d="M126 266C126 218 150 198 200 198C250 198 274 218 274 266Z" fill="url(#csw)"/>')
    girl.append('<rect x="188" y="160" width="24" height="44" rx="11" fill="#E9B79C"/>')
    girl.append('<path d="M182 199Q200 212 218 199" fill="none" stroke="#6D28D9" stroke-width="5" stroke-linecap="round"/>')
    head = [
        '<circle cx="169" cy="134" r="6.5" fill="#F3C3A7"/><circle cx="231" cy="134" r="6.5" fill="#F3C3A7"/>',
        '<ellipse cx="200" cy="128" rx="31" ry="35" fill="#F7CDB2"/>',
        '<ellipse cx="200" cy="130" rx="31" ry="35" fill="#C4B5FD" style="animation:glow 3.2s ease-in-out infinite;opacity:.08"/>',
        '<path d="M166 126C163 84 199 74 220 86C234 94 239 112 234 128C228 114 216 104 202 104C194 112 180 118 166 126Z" fill="url(#chr)"/>',
        '<path d="M169 112C162 132 162 154 167 172L173 171C170 152 171 132 176 116Z" fill="url(#chr)"/>',
        '<path d="M231 112C238 132 238 154 233 172L227 171C230 152 229 132 224 116Z" fill="url(#chr)"/>',
        '<path d="M164 120C164 72 236 72 236 120" fill="none" stroke="#C084FC" stroke-width="6" stroke-linecap="round"/>',
        '<rect x="156" y="118" width="15" height="27" rx="7" fill="#A855F7"/><rect x="229" y="118" width="15" height="27" rx="7" fill="#A855F7"/>',
        '<g class="fb" style="transform-origin:center;animation:blink 4.2s linear infinite">'
        '<ellipse cx="188" cy="136" rx="2.8" ry="3.4" fill="#2A1F4D"/><ellipse cx="212" cy="136" rx="2.8" ry="3.4" fill="#2A1F4D"/></g>',
        '<circle cx="188" cy="135" r="10.5" fill="#FFFFFF" fill-opacity=".18" stroke="#3B2A6B" stroke-width="2"/>'
        '<circle cx="212" cy="135" r="10.5" fill="#FFFFFF" fill-opacity=".18" stroke="#3B2A6B" stroke-width="2"/>'
        '<path d="M198.5 134q1.5-2 3 0" fill="none" stroke="#3B2A6B" stroke-width="2"/>',
        '<circle cx="180" cy="151" r="5.5" fill="#FBA4C8" fill-opacity=".55"/><circle cx="220" cy="151" r="5.5" fill="#FBA4C8" fill-opacity=".55"/>',
        '<path d="M194 153Q200 159 206 153" fill="none" stroke="#B4536B" stroke-width="2.2" stroke-linecap="round"/>',
    ]
    girl.append(f'<g class="fb" style="transform-origin:50% 100%;animation:bob 2.6s {ease} infinite">{"".join(head)}</g>')
    b.append("".join(girl))
    # hands on the keyboard edges
    b.append('<g style="animation:tapL .9s ease-in-out infinite"><ellipse cx="126" cy="255" rx="11" ry="7" fill="#F3C3A7"/>'
             '<path d="M118 244C126 238 140 238 146 246L138 256C134 250 126 249 120 252Z" fill="#7C3AED"/></g>')
    b.append('<g style="animation:tapR .9s ease-in-out infinite"><ellipse cx="274" cy="255" rx="11" ry="7" fill="#F3C3A7"/>'
             '<path d="M282 244C274 238 260 238 254 246L262 256C266 250 274 249 280 252Z" fill="#7C3AED"/></g>')
    # laptop (seen from behind)
    b.append(f'<rect x="132" y="176" width="136" height="82" rx="9" fill="url(#clp)" stroke="{P["lapE"]}"/>'
             f'<g transform="translate(188 205) scale(1)"><path d="{IC["spark"]}" fill="url(#clg)" '
             'style="animation:logo 2.4s ease-in-out infinite"/></g>'
             f'<rect x="114" y="255" width="172" height="9" rx="4.5" fill="{P["base"]}"/>')
    d.body = b
    return d
