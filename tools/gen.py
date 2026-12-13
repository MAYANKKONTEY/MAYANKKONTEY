"""Builds every SVG for the profile README.  Run: python3 gen.py <google-fonts-dir> <output-dir> <folder-with-Konteycodey-ReNWire-and-reelverse-clones>
Text is converted to vector paths (GitHub blocks web fonts); textures are generated, then embedded."""
import base64, io, json, math, random, sys, os
from functools import lru_cache
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen

GF, OUT, SHOTS = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- palettes (from the references)
DESERT = "#FFEDD8 #F3D5B5 #E7BC91 #D4A276 #BC8A5F #A47148 #8B5E34 #6F4518 #603808 #583101".split()
SPRING = "#007F5F #2B9348 #55A630 #80B918 #AACC00 #BFD200 #D4D700 #DDDF00 #EEEF20 #FFFF3F".split()
NEON   = "#F72585 #B5179E #7209B7 #560BAD #480CA8 #3A0CA3 #3F37C9 #4361EE #4895EF #4CC9F0".split()
OCEAN  = "#03045E #023E8A #0077B6 #0096C7 #00B4D8 #48CAE4 #90E0EF #ADE8F4 #CAF0F8 #E7FBFF".split()
CREAM = "#FFF8E7"

# ---------------------------------------------------------------- fonts -> paths
FONTS = {
    "groovy": ("ofl/bagelfatone/BagelFatOne-Regular.ttf", None),
    "orbit":  ("ofl/anybody/Anybody[wdth,wght].ttf", {"wdth": 150, "wght": 500}),
    "boho":   ("apache/justanotherhand/JustAnotherHand-Regular.ttf", None),
    "pixel":  ("ofl/jersey10/Jersey10-Regular.ttf", None),
    "serif":  ("ofl/instrumentserif/InstrumentSerif-Regular.ttf", None),
    "italic": ("ofl/instrumentserif/InstrumentSerif-Italic.ttf", None),
    "mono":   ("ofl/spacemono/SpaceMono-Regular.ttf", None),
    "monob":  ("ofl/spacemono/SpaceMono-Bold.ttf", None),
}

@lru_cache(None)
def font(key):
    path, loc = FONTS[key]
    f = TTFont(os.path.join(GF, path))
    if loc:
        f = instancer.instantiateVariableFont(f, loc)
    return f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm

def width(s, key, size, ls=0):
    f, gs, cmap, upm = font(key)
    return sum(gs[cmap.get(ord(c), ".notdef")].width * size / upm + ls for c in s) - ls

def T(s, key, size, x, y, fill=CREAM, anchor="start", ls=0, extra=""):
    if key == "pixel": size *= 1.22
    f, gs, cmap, upm = font(key)
    w = width(s, key, size, ls)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    k, out, pen_x = size / upm, [], 0.0
    for c in s:
        name = cmap.get(ord(c), ".notdef")
        pen = SVGPathPen(gs)
        gs[name].draw(pen)
        d = pen.getCommands()
        if d:
            out.append(f'<path transform="translate({x+pen_x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" d="{d}"/>')
        pen_x += gs[name].width * k + ls
    return f'<g fill="{fill}" {extra}>{"".join(out)}</g>'

def fit(s, key, size, maxw, ls=0):
    return min(size, size * maxw / max(width(s, key, size, ls), 1))

# ---------------------------------------------------------------- procedural textures
def rgb(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], np.float32)

def noise(w, h, cell, seed):
    r = np.random.default_rng(seed)
    small = r.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray(small, "F").resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im)[:h, :w]

def base(w, h, c1, c2):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None] * .6 + np.linspace(0, 1, w, dtype=np.float32)[None, :] * .4
    return rgb(c1) + (rgb(c2) - rgb(c1)) * t[..., None]

def shade(kind, w, h, seed):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32)
    if kind == "paper":            # crumpled paper: facets from nearest random points, lit per facet
        r = np.random.default_rng(seed)
        n = max(12, w * h // 9000)
        px, py = r.random(n) * w, r.random(n) * h
        sx, sy = r.normal(0, 1, n), r.normal(0, 1, n)
        wx = x + (noise(w, h, 40, seed + 1) - .5) * 45
        wy = y + (noise(w, h, 40, seed + 2) - .5) * 45
        best, val = np.full((h, w), 1e12, np.float32), np.zeros((h, w), np.float32)
        for i in range(n):
            d = (wx - px[i]) ** 2 + (wy - py[i]) ** 2
            m = d < best
            best[m] = d[m]
            val[m] = (((wx[m] - px[i]) * sx[i] + (wy[m] - py[i]) * sy[i]) / 130 + sx[i] * .8)
        return np.clip(val * .1, -.22, .22) + grain * .035
    if kind == "satin":            # folded silk
        u = x * .012 + y * .006 + (noise(w, h, 190, seed) - .5) * 9
        s = np.sin(u) * .7 + np.sin(u * 2.1 + 1.3) * .3
        return s * .2 + np.clip(s, 0, 1) ** 6 * .28 + grain * .012
    if kind == "knit":             # ribbed knit
        rib = np.abs(np.sin(x * math.pi / 22))
        stitch = np.sin((y + np.abs((x % 22) - 11) * 1.1) * math.pi / 5)
        return (rib ** .5 - .75) * .35 + stitch * .045 * rib + grain * .025
    if kind == "quilt":            # embossed trellis
        def hgt(dx, dy):
            a = (x + dx) * math.pi / 90; b = (y + dy) * math.pi / 90
            return np.minimum(np.abs(np.sin(a + b)), np.abs(np.sin(a - b))) ** .35
        return (hgt(0, 0) - hgt(3, 3)) * .5 + grain * .03
    if kind == "houndstooth":
        c = 7
        ix, iy = (x // c).astype(int), (y // c).astype(int)
        warp, weft = (ix % 8) < 4, (iy % 8) < 4
        over = ((ix + iy) % 4) < 2
        dark = np.where(over, warp, weft)
        return dark * -.16 + .06 + grain * .035
    weave = np.sin(x * 1.9) * np.sin(y * .23) + np.sin(y * 1.9) * np.sin(x * .19)   # linen
    return weave * .045 + grain * .035 + (noise(w, h, 3, seed) - .5) * .09

def texture(kind, w, h, c1, c2, seed=1, strength=1.0):
    a = base(w, h, c1, c2)
    s = (shade(kind, w, h, seed) * strength)[..., None]
    a = np.where(s > 0, a + (255 - a) * s * .75, a * (1 + s))
    buf = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

# ---------------------------------------------------------------- shapes
CSS = """<style>
.spin{animation:spin 8s linear infinite;transform-box:fill-box;transform-origin:center}
.float{animation:float 5s ease-in-out infinite}
.tw{animation:tw 2.4s ease-in-out infinite}
.blink{animation:blink 4.5s infinite;transform-box:fill-box;transform-origin:center}
.mq{animation:mq 30s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes float{50%{transform:translateY(-12px)}}
@keyframes tw{50%{opacity:.15}}
@keyframes blink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
@keyframes mq{to{transform:translateX(-640px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

def save(name, w, h, body, label, radius=36):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
           f'<title>{label}</title>{CSS}<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath></defs>'
           f'<g clip-path="url(#c)">{body}</g></svg>')
    open(os.path.join(OUT, name), "w").write(svg)

def bg(w, h, href): return f'<image href="{href}" width="{w}" height="{h}" preserveAspectRatio="none"/>'
def R(x, y, w, h, fill, rx=0, extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def C(x, y, r, fill, extra=""): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'
def P(d, fill="none", extra=""): return f'<path d="{d}" fill="{fill}" {extra}/>'

def cat(x, y, s, head=CREAM, ink="#12261E", lens1="#F72585", lens2="#4CC9F0", uid="k"):
    """The logo: a geometric cat in square retro shades. Drawn on a 200x180 grid."""
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<linearGradient id="{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{lens1}"/><stop offset="1" stop-color="{lens2}"/></linearGradient>'
            + P("M18 82 L26 10 Q29 2 36 8 L76 42 Q100 36 124 42 L164 8 Q171 2 174 10 L182 82 Q194 108 182 134 Q160 174 100 174 Q40 174 18 134 Q6 108 18 82Z", head)
            + P("M34 30 L37 62 L60 46Z M166 30 L163 62 L140 46Z", lens1)
            + f'<g class="blink"><rect x="34" y="80" width="56" height="40" rx="13" fill="url(#{uid})" stroke="{ink}" stroke-width="8"/>'
              f'<rect x="110" y="80" width="56" height="40" rx="13" fill="url(#{uid})" stroke="{ink}" stroke-width="8"/></g>'
            + P("M90 93 Q100 85 110 93 M34 92 L20 86 M166 92 L180 86", extra=f'stroke="{ink}" stroke-width="7" stroke-linecap="round"')
            + P("M91 133 L109 133 L100 144Z", ink)
            + P("M100 144 Q92 157 82 149 M100 144 Q108 157 118 149 M46 136 L6 130 M46 148 L10 158 M154 136 L194 130 M154 148 L190 158",
                extra=f'stroke="{ink}" stroke-width="4" stroke-linecap="round"')
            + '</g>')

def star(x, y, r, fill=CREAM, delay=0.0):
    d = f"M{x} {y-r} Q{x+r*.18} {y-r*.18} {x+r} {y} Q{x+r*.18} {y+r*.18} {x} {y+r} Q{x-r*.18} {y+r*.18} {x-r} {y} Q{x-r*.18} {y-r*.18} {x} {y-r}Z"
    return P(d, fill, f'class="tw" style="animation-delay:{delay}s"')

def disco(cx, cy, r):
    random.seed(7)
    tiles, n = [], 11
    for i in range(n):
        lat0, lat1 = -math.pi/2 + i*math.pi/n, -math.pi/2 + (i+1)*math.pi/n
        m = max(5, int(20 * math.cos((lat0+lat1)/2)))
        for j in range(m):
            a0, a1 = -math.pi/2 + j*math.pi/m, -math.pi/2 + (j+1)*math.pi/m
            pts = [(cx + r*math.cos(la)*math.sin(lo), cy + r*math.sin(la)) for la, lo in ((lat0,a0),(lat0,a1),(lat1,a1),(lat1,a0))]
            col = random.choice(["#E8F5E9", "#A5D6A7", "#FFF59D", "#4E8F74", "#CFD8DC", "#2E6B52"])
            tw = f' class="tw" style="animation-delay:{random.random()*2:.1f}s"' if random.random() < .15 else ""
            tiles.append(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in pts)}" fill="{col}" stroke="#0B3B2A" stroke-width="1"{tw}/>')
    return f'<line x1="{cx}" y1="0" x2="{cx}" y2="{cy-r}" stroke="{CREAM}" stroke-width="3"/>' + "".join(tiles)

# ---------------------------------------------------------------- hero: fully animated
HERO_CSS = """<style>
.drop{animation:drop .8s cubic-bezier(.2,1.6,.4,1) both}
.wave{animation:wave 3.6s ease-in-out infinite}
.swing{animation:swing 4s ease-in-out infinite}
.nod{animation:nod .9s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
.disc{animation:spin 2.4s linear infinite}
.note{animation:note 3s ease-out infinite}
.eq{animation:eq .9s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom}
.say{animation:say 9s infinite}
.tide{animation:tide 6s linear infinite}
.glint{animation:glint 3s ease-in-out infinite}
.beam{animation:beam 6s ease-in-out infinite}
.pulse{animation:pulse 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes drop{from{transform:translateY(-260px);opacity:0}}
@keyframes wave{0%,40%,100%{transform:none}20%{transform:translateY(-16px)}}
@keyframes swing{0%,100%{transform:rotate(-7deg)}50%{transform:rotate(7deg)}}
@keyframes nod{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg) translateY(-10px)}}
@keyframes note{0%{transform:translate(0,0);opacity:0}15%{opacity:1}100%{transform:translate(70px,-210px) rotate(20deg);opacity:0}}
@keyframes eq{50%{transform:scaleY(.2)}}
@keyframes say{0%,30%{opacity:1;transform:none}33%,97%{opacity:0;transform:translateY(12px)}100%{opacity:1}}
@keyframes tide{to{transform:translateX(-320px)}}
@keyframes glint{0%,55%{transform:translateX(0)}80%,100%{transform:translateX(150px)}}
@keyframes beam{0%,100%{transform:rotate(-12deg);opacity:.05}50%{transform:rotate(12deg);opacity:.16}}
@keyframes pulse{50%{transform:scale(1.5);opacity:.3}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""

def note(x, y, fill, delay):
    return (f'<g class="note" opacity="0" style="animation-delay:{delay}s"><ellipse cx="{x}" cy="{y}" rx="11" ry="8" fill="{fill}"/>'
            f'<path d="M{x+9} {y} v-36 q18 4 16 22 q-4 -10 -16 -10" fill="{fill}" stroke="{fill}" stroke-width="3"/></g>')

def hero():
    W, H = 1280, 640
    b = HERO_CSS + bg(W, H, texture("satin", W, H, "#00664C", "#12543A", 3, .85))
    for i, (deg, col) in enumerate([(34, SPRING[9]), (58, "#FFFFFF"), (12, SPRING[6])]):   # light beams from the ball
        b += (f'<g transform="translate(1150 135)"><g class="beam" opacity=".06" style="animation-delay:{i*1.7}s">'
              f'<g transform="rotate({deg})"><path d="M0 0 L-90 760 L40 760Z" fill="{col}"/></g></g></g>')
    for i, col in enumerate([SPRING[9], SPRING[6], SPRING[4], SPRING[2], SPRING[1]]):        # rolling stripes
        y = 548 + i*22
        wave = f"M-320 {y} " + "q80 -22 160 0 t160 0 " * 7 + f"V{H+40} H-320Z"
        b += f'<g class="tide" style="animation-duration:{9-i}s">{P(wave, col)}</g>'
    b += f'<g transform="translate(1150 0)"><g class="swing"><g transform="translate(-1150 0)">{disco(1150, 135, 82)}</g></g></g>'
    random.seed(3)
    for i in range(26):                                                                     # disco light dots
        b += C(random.randint(30, 1250), random.randint(25, 520), random.choice([3, 4, 6]), random.choice([SPRING[9], "#FFFFFF", SPRING[6]]),
               f'class="pulse" opacity=".55" style="animation-delay:{random.random()*1.6:.2f}s"')
    # record
    b += C(940, 470, 160, "#111A16") + "".join(C(940, 470, r, "none", 'stroke="#2C3B34" stroke-width="2"') for r in (140, 118, 96))
    b += ('<g transform="translate(940 470)"><g class="disc">'
          + "".join(f'<path d="M0 0 L{150*math.cos(t-.16):.1f} {150*math.sin(t-.16):.1f} A150 150 0 0 1 {150*math.cos(t+.16):.1f} {150*math.sin(t+.16):.1f}Z" fill="#FFFFFF" opacity=".09"/>' for t in (0.3, 3.44))
          + C(0, 0, 62, SPRING[8]) + C(0, 0, 44, "none", 'stroke="#007F5F" stroke-width="9" stroke-dasharray="70 30"') + C(0, -30, 8, "#F72585") + '</g></g>'
          + C(940, 470, 8, "#111A16"))
    for i, (x, col) in enumerate([(1085, SPRING[9]), (1140, CREAM), (1105, "#F72585"), (1165, SPRING[6])]):
        b += note(x, 500, col, i*.75)
    # cat: nods to the beat, with a glint crossing the glasses
    lens = '<clipPath id="lens"><rect x="863" y="286" width="67" height="48" rx="15"/><rect x="954" y="286" width="67" height="48" rx="15"/></clipPath>'
    shine = f'<g clip-path="url(#lens)"><g class="glint"><path d="M835 340 L872 280 L892 280 L855 340Z" fill="#FFFFFF" opacity=".75"/></g></g>'
    b += lens + f'<g class="nod">{cat(822, 190, 1.2, lens1="#BFD200", lens2="#007F5F", uid="h")}{shine}</g>'
    # name: letters drop in, then ripple
    b += T("hi, I'm", "italic", 52, 76, 110, SPRING[9])
    n = 0
    for row, word in enumerate(["MAYANK", "KONTEY"]):
        size = fit(word, "groovy", 190, 700)
        x, y = 70.0, 270 + row*165
        for ch in word:
            letter = T(ch, "groovy", size, x, y, "#0B3B2A", extra='transform="translate(7 8)" opacity=".55"') + T(ch, "groovy", size, x, y, CREAM)
            b += f'<g class="drop" style="animation-delay:{n*.08:.2f}s"><g class="wave" style="animation-delay:{1.6 + n*.1:.2f}s">{letter}</g></g>'
            x += width(ch, "groovy", size)
            n += 1
    b += R(76, 466, 670, 46, "#0B3B2A", 23)
    for i, line in enumerate(["PROGRAMMER", "BUILDING IN PUBLIC", "SHIPPING SINCE FEB 2026"]):
        hidden = ' opacity="0"' if i else ""
        b += f'<g class="say"{hidden} style="animation-delay:{i*3 - (9 if i else 0)}s">{T(line, "monob", 20, 411, 496, SPRING[9], "middle")}</g>'
    for i in range(5):
        for x0 in (104, 678):
            b += R(x0 + i*10, 476, 6, 26, SPRING[6], 3, f'class="eq" style="animation-delay:{(i*.17) % .9:.2f}s"')
    b += star(770, 92, 26, SPRING[9]) + star(806, 140, 12, CREAM, .8) + star(1220, 330, 20, SPRING[8], 1.4)
    save("hero-v3.svg", W, H, b, "Hi, I'm Mayank Kontey. Programmer, building in public, shipping since Feb 2026. An animated cat in retro glasses with a spinning record and a disco ball.")

# ---------------------------------------------------------------- section labels (serif on paper)
def header(n, em, rest, c1, c2, ink, accent):
    W, H = 1280, 140
    b = bg(W, H, texture("paper", W, H, c1, c2, 10+n, .9))
    size = 92
    w1, w2 = width(em, "italic", size), width(rest, "serif", size)
    x = (W - w1 - w2 - 22) / 2
    b += T(em, "italic", size, x, 98, ink) + T(rest, "serif", size, x + w1 + 22, 98, ink)
    b += C(76, 70, 34, accent) + T(f"0{n}", "monob", 24, 76, 79, CREAM, "middle")
    b += cat(1166, 38, .36, head=accent, ink=c1, lens1=ink, lens2=ink, uid=f"s{n}")
    save(f"h{n}.svg", W, H, b, f"0{n} {em} {rest}", 70)

# ---------------------------------------------------------------- project cards (one theme each)
def card(file, title, lines, tag, theme, logo=None):
    W, H = 620, 340
    live = tag.endswith("*")
    tag = tag.rstrip("*").strip()
    if theme == "orbit":
        tex, key, ts, fg, acc = texture("quilt", W, H, OCEAN[2], OCEAN[0], 21, .5), "orbit", 54, OCEAN[9], OCEAN[6]
        art = C(540, 78, 44, OCEAN[6]) + '<ellipse cx="540" cy="80" rx="68" ry="16" fill="none" stroke="#E7FBFF" stroke-width="5" transform="rotate(-18 540 80)"/>'
    elif theme == "boho":
        tex, key, ts, fg, acc = texture("linen", W, H, DESERT[1], DESERT[3], 22, 1.0), "boho", 92, DESERT[9], DESERT[6]
        art = "".join(P(f"M560 130 Q{540+i*9} {80-abs(i)*3} {548+i*17} {36+abs(i)*7}", extra=f'stroke="{DESERT[5]}" stroke-width="{9-abs(i)}" stroke-linecap="round"') for i in range(-4, 4))
    elif theme == "pixel":
        tex, key, ts, fg, acc = texture("linen", W, H, NEON[5], NEON[1], 23, .5), "pixel", 66, "#FFFFFF", NEON[9]
        heart = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
        art = '<g class="float">' + "".join(R(505+c*11, 38+r*11, 11, 11, NEON[0]) for r, row in enumerate(heart) for c, v in enumerate(row) if v == "1") + '</g>'
    else:
        tex, key, ts, fg, acc = texture("knit", W, H, SPRING[0], "#064733", 24, .7), "groovy", 66, CREAM, SPRING[8]
        art = f'<g class="spin">{C(542, 78, 46, "#111A16")}{C(542, 78, 30, "none", "stroke=\'#2C3B34\' stroke-width=\'3\' stroke-dasharray=\'40 14\'")}{C(542, 78, 17, SPRING[8])}{C(542, 66, 4, SPRING[0])}</g>'
    if logo:
        data = base64.b64encode(open(logo, "rb").read()).decode()
        art = f'<g class="float"><image href="data:image/svg+xml;base64,{data}" x="482" y="30" width="100" height="100"/></g>'
    b = bg(W, H, tex) + art
    b += T(title, key, fit(title, key, ts, 420), 38, 112, fg)
    for i, ln in enumerate(lines):
        b += T(ln, "mono", fit(ln, "mono", 21, 544), 38, 176 + i*34, fg)
    tw = width(tag, "monob", 17) + 40
    b += R(38, 268, tw, 40, acc, 20) + T(tag, "monob", 17, 38 + tw/2, 294, DESERT[0] if theme == "boho" else "#10102A", "middle")
    if live:
        b += C(514, 288, 8, fg, 'class="tw"') + T("LIVE", "monob", 18, 532, 295, fg)
    save(file, W, H, b, f"{title}. {' '.join(lines)}. {tag}." + (" Live." if live else ""))

# ---------------------------------------------------------------- featured projects, with their own screenshots
def shot(path, w, crop=False, fmt="WEBP"):
    im = Image.open(path).convert("RGBA")
    if crop:                                   # trim the empty space under a popup screenshot
        a = np.asarray(im.convert("RGB"), np.int16)
        rows = np.where((np.abs(a - a[-1, 0]).sum(axis=2) > 12).any(axis=1))[0]
        im = im.crop((0, 0, im.width, min(im.height, rows[-1] + 30)))
    h = round(im.height * w / im.width)
    buf = io.BytesIO()
    im.resize((round(w * 1.5), round(h * 1.5)), Image.LANCZOS).save(buf, fmt, quality=86)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), w, h

def pic(src, x, y, delay, r=18):
    href, w, h = src
    cid = f"r{int(x)}"
    return (f'<g class="float" style="animation-delay:{delay}s"><clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<rect x="{x+8}" y="{y+12}" width="{w}" height="{h}" rx="{r}" fill="#000" opacity=".3"/>'
            f'<image href="{href}" x="{x}" y="{y}" width="{w}" height="{h}" clip-path="url(#{cid})"/></g>')

def featured():
    W, H = 1280, 460
    def words(title, key, size, fg, accent, slogan, lines, tags):
        o = R(56, 42, 190, 36, accent, 18) + T("NEW / FEATURED", "monob", 16, 151, 66, "#0B1020", "middle")
        o += T(title, key, size, 54, 176, fg) + T(slogan, "italic", 36, 56, 226, accent)
        o += "".join(T(l, "mono", 20, 56, 280 + i*32, fg) for i, l in enumerate(lines))
        w = width(tags, "monob", 16) + 40
        return o + R(56, 384, w, 40, "none", 20, f'stroke="{accent}" stroke-width="2"') + T(tags, "monob", 16, 56 + w/2, 410, accent, "middle")

    d = os.path.join(SHOTS, "Konteycodey/docs/screenshots")
    b = bg(W, H, texture("linen", W, H, NEON[5], NEON[3], 71, .45))
    b += words("konteyCodey", "pixel", 92, "#FFFFFF", NEON[9], "Solve. Track. Learn. Prove.",
               ["A Chrome extension that records your coding", "practice on NextWave, LeetCode, HackerRank,",
                "CodeChef and Codeforces, synced to GitHub."], "TYPESCRIPT / REACT 19 / MANIFEST V3")
    b += pic(shot(os.path.join(d, "06-popup.png"), 265, True), 680, 40, 0)
    b += pic(shot(os.path.join(d, "16-popup-goal.png"), 265, True), 965, 64, 1.6)
    b += star(640, 70, 18, NEON[9]) + star(1246, 36, 12, "#FFFFFF", .7) + star(636, 420, 10, NEON[0], 1.3)
    save("f-konteycodey.svg", W, H, b, "konteyCodey. A Chrome extension that records your coding practice on NextWave, LeetCode, HackerRank, CodeChef and Codeforces, synced to GitHub.")

    b = bg(W, H, texture("knit", W, H, "#0B5A45", "#063024", 72, .6))
    b += words("ReNWire", "groovy", 108, CREAM, "#7BE3C3", "Quit one habit at a time.",
               ["A private coach with no shame and", "no streak that resets to zero.",
                "iPhone, Android and web."], "EXPO / SUPABASE / TYPESCRIPT")
    b += pic(shot(os.path.join(SHOTS, "ReNWire/assets/readme/hero.png"), 640), 600, 17, .8, 30)
    save("f-renwire.svg", W, H, b, "ReNWire. A private habit-quitting coach with no shame and no streak that resets to zero, for iPhone, Android and web.")

# ---------------------------------------------------------------- featured: KONTEYcaty (repo "reelverse")
def konteycaty():
    W, H = 1280, 460
    repo = os.path.join(SHOTS, "reelverse/assets")
    fg, accent = "#FFFFFF", "#7CC0FF"
    b = bg(W, H, texture("linen", W, H, "#023E7D", "#001233", 73, .5))
    b += R(56, 42, 190, 36, accent, 18) + T("NEW / FEATURED", "monob", 16, 151, 66, "#001233", "middle")
    logo = base64.b64encode(open(os.path.join(repo, "logo.svg"), "rb").read()).decode()
    b += f'<g class="float"><image href="data:image/svg+xml;base64,{logo}" x="508" y="28" width="88" height="88"/></g>'
    b += T("KONTEYcaty", "groovy", fit("KONTEYcaty", "groovy", 100, 540), 54, 176, fg)
    b += T("Watch anywhere. Know what\u2019s next.", "italic", 36, 56, 226, accent)
    for i, line in enumerate(["A Chrome extension tracks the movies,", "series and anime you watch. A web app",
                              "learns your taste and picks what\u2019s next."]):
        b += T(line, "mono", fit(line, "mono", 20, 540), 56, 280 + i*32, fg)
    tags = "NEXT.JS / SUPABASE / MANIFEST V3"
    w = width(tags, "monob", 16) + 40
    b += R(56, 384, w, 40, "none", 20, f'stroke="{accent}" stroke-width="2"') + T(tags, "monob", 16, 56 + w/2, 410, accent, "middle")

    def crop(name, box, w):                    # poster-free parts of the demo screenshots
        im = Image.open(os.path.join(repo, name)).convert("RGB").crop(box)
        h = round(im.height * w / im.width)
        buf = io.BytesIO()
        im.resize((round(w * 1.5), round(h * 1.5)), Image.LANCZOS).save(buf, "WEBP", quality=88)
        return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode(), w, h

    b += pic(crop("screenshot-taste.jpg", (130, 1243, 1453, 1800), 540), 640, 34, 0)
    b += pic(crop("screenshot-popup.png", (29, 1338, 691, 1710), 390), 844, 228, 1.6)
    b += star(628, 420, 14, accent) + star(1240, 36, 12, fg, .7) + star(780, 330, 18, accent, 1.3)
    save("f-konteycaty.svg", W, H, b, "KONTEYcaty. A Chrome extension tracks the movies, series and anime you watch, and a web app learns your taste and picks what is next.")

# ---------------------------------------------------------------- telemetry (Pixel + Neon)
def telemetry():
    s = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json")))
    W, H = 1280, 560
    b = bg(W, H, texture("linen", W, H, NEON[6], NEON[5], 31, .35))
    b += T("Pixel Stats", "pixel", 68, 60, 96, "#FFFFFF") + T("snapshot: " + s["date"], "pixel", 24, 1220, 90, NEON[9], "end")
    b += T("LANGUAGE MIX / BY FILE SIZE", "pixel", 22, 60, 155, NEON[9])
    for i, ((lang, pct), col) in enumerate(zip(s["languages"], [NEON[0], NEON[9], SPRING[9], DESERT[2], SPRING[4]])):
        y = 180 + i*68
        b += T(lang, "pixel", 25, 60, y + 14, "#FFFFFF") + T(f"{pct}%", "pixel", 25, 420, y + 14, col, "end")
        for c in range(20):                       # 20 blocks of 5%
            b += R(60 + c*18, y + 24, 15, 20, col if c < max(1, round(pct / 5)) else "#1C0A5E", 2)
    b += T("COMMITS / MONTH / 2026", "pixel", 22, 480, 155, NEON[9])
    b += T(f"includes {s['by_claude']} authored by Claude", "pixel", 18, 480, 182, "#FFFFFF")
    top = max(s["months"])
    for i, (m, v) in enumerate(zip("F M A M J J A S O N D".split(), s["months"])):
        x = 484 + i*38
        for k in range(max(1, round(v / top * 21)) if v else 0):
            b += R(x, 466 - k*12, 30, 10, NEON[0] if v == top else NEON[8], 1)
        b += T(m, "pixel", 20, x + 15, 508, "#FFFFFF", "middle") + T(str(v), "pixel", 18, x + 15, 530, NEON[9], "middle")
    tiles = [(s["public_repos"], "PUBLIC REPOS"), (s["own_repos"], "OWN REPOS"), (s["commits"], "COMMITS IN 2026"), (s["live_demos"], "LIVE DEMOS")]
    for i, (num, lab) in enumerate(tiles):
        y = 150 + i*98
        b += R(946, y, 280, 84, "#1C0A5E", 6) + R(946, y, 8, 84, NEON[0])
        b += T(str(num), "pixel", fit(str(num), "pixel", 56, 76), 970, y + 60, SPRING[9]) + T(lab, "pixel", 19, 1064, y + 51, "#FFFFFF")
    save("telemetry.svg", W, H, b, alt_text(s))

def alt_text(s):
    langs = ", ".join(f"{n} {p}%" for n, p in s["languages"])
    months = ", ".join(map(str, s["months"]))
    return (f"Snapshot, {s['date']}. Languages by file size in own public repos: {langs}. Commits per month, February to December 2026: {months}. "
            f"{s['commits']} commits, {s['by_claude']} of them authored by Claude. {s['public_repos']} public repos, {s['own_repos']} not forks, {s['live_demos']} live demos.")

# ---------------------------------------------------------------- route (Boho + Desert + paper)
def pampas(x, y, s, seed):
    random.seed(seed)
    out = f'<g transform="translate({x} {y}) scale({s})">'
    for _ in range(7):
        tx, ty = random.uniform(-90, 90), random.uniform(-300, -200)
        out += P(f"M0 0 Q{tx*.2:.0f} {ty*.5:.0f} {tx:.0f} {ty:.0f}", extra=f'stroke="{DESERT[6]}" stroke-width="3"')
        for j in range(46):
            t = j / 46
            px, py = tx + random.uniform(-4, 4), ty - 45 + t*105
            out += P(f"M{px:.0f} {py:.0f} q{random.uniform(-26,26):.0f} {random.uniform(-4,14):.0f} {random.uniform(-34,34):.0f} {random.uniform(8,30):.0f}",
                     extra=f'stroke="{random.choice(DESERT[:3])}" stroke-width="2.4" stroke-linecap="round" opacity=".85"')
    return out + "</g>"

def route():
    W, H = 1280, 760
    b = bg(W, H, texture("paper", W, H, "#D4A276", "#A47148", 41, .55))
    b += C(1080, 160, 92, DESERT[0], 'opacity=".9"')
    b += T("The Road So Far", "boho", 112, 70, 125, DESERT[0])
    stops = [("FEB 2026", "First commits", "JavaScript, C and Python practice repos"),
             ("MAR 2026", "C and DSA practice", "the 365-day log starts in June"),
             ("SEP 2026", "Ganesha: The Divine Quest", "browser runner; art, sound and levels made in code"),
             ("OCT 2026", "IssueLens", "GitHub issue guide on Gemma 4, built for a hackathon demo"),
             ("NOV 2026", "CHOUDHARY OS and repo-launcher", "a campaign site and a Claude skill"),
             ("NOW", "Building in public", "konteyCodey, ReNWire, KonteySocial and more"),
             ("2027", "Goal: Google Summer of Code", "next stop")]
    b += P("M110 190 V700", extra=f'stroke="{DESERT[0]}" stroke-width="5" stroke-dasharray="2 14" stroke-linecap="round"')
    for i, (when, what, note) in enumerate(stops):
        y = 200 + i*80
        b += R(150, y - 26, 800, 70, DESERT[9] if when == "NOW" else DESERT[8], 35, f'fill-opacity="{.95 if when == "NOW" else .72}"')
        b += C(110, y + 8, 15, SPRING[9] if when == "2027" else DESERT[0])
        b += T(when, "boho", 40, 184, y + 22, DESERT[2])
        b += T(what, "boho", fit(what, "boho", 42, 600), 320, y + 13, DESERT[0])
        b += T(note, "mono", fit(note, "mono", 17, 600), 320, y + 34, DESERT[1])
    b += P("M960 760 Q1100 670 1280 700 V760Z", DESERT[6]) + pampas(1120, 710, 1.15, 4) + pampas(1210, 730, .8, 9)
    b += P("M1040 640 q-42 40 -30 90 q6 30 62 30 q56 0 62 -30 q12 -50 -30 -90 q-6 -18 4 -30 h-72 q10 12 4 30Z", DESERT[1])
    b += f'<g class="float">{cat(952, 300, .8, head=DESERT[0], ink=DESERT[9], lens1=DESERT[5], lens2=DESERT[8], uid="r")}</g>'
    save("route-v4.svg", W, H, b, "The road so far. " + " ".join(f"{a}: {c}." for a, c, _ in stops))

# ---------------------------------------------------------------- footer (houndstooth + marquee)
def footer():
    W, H = 1280, 400
    b = bg(W, H, texture("houndstooth", W, H, DESERT[0], DESERT[1], 51, 1.0))
    for i, col in enumerate([SPRING[9], SPRING[3], SPRING[0]]):
        b += R(-60, 248 + i*28, W+120, 200, col, 70)
    b += T("SHIP IT", "groovy", 150, 640, 160, "#0B3B2A", "middle") + T("every single day", "boho", 72, 640, 228, DESERT[7], "middle")
    b += cat(150, 62, .9, head="#0B3B2A", ink=CREAM, lens1="#F72585", lens2="#4CC9F0", uid="f")
    b += cat(950, 62, .9, head="#0B3B2A", ink=CREAM, lens1="#F72585", lens2="#4CC9F0", uid="g")
    unit = "PROGRAMMER * BUILD IN PUBLIC * TYPESCRIPT * PYTHON * "
    s = 18 * 640 / width(unit, "monob", 18)
    one = "".join(T(unit, "monob", s, i*640, 360, CREAM) for i in range(3))
    b += f'<g class="mq">{one}</g>'
    save("footer-v2.svg", W, H, b, "Ship it, every single day. Programmer, build in public, TypeScript, Python.")

# ---------------------------------------------------------------- link pills
def pill(slug, label, fill, ink):
    w = int(width(label, "groovy", 30) + 76); h = 64
    b = R(0, 0, w, h, fill) + R(8, 6, w-16, 18, "#FFFFFF", 9, 'opacity=".18"') + T(label, "groovy", 30, w/2, 43, ink, "middle")
    save(f"p-{slug}.svg", w, h, b, label, 32)

hero()
header(2, "selected", "work", "#F6EEDD", "#E9DBC0", "#111111", "#8B1E1E")
header(3, "the", "numbers", "#8B1E1E", "#661010", CREAM, NEON[0])
header(4, "my", "route", "#F3D5B5", "#E7BC91", DESERT[9], DESERT[6])
header(5, "live", "stats", "#BFD6F6", "#9DBDEB", OCEAN[0], NEON[6])
header(6, "say", "hello", "#1D6B4A", "#0F4A33", CREAM, "#55A630")
card("c-issuelens.svg", "IssueLens", ["Paste a GitHub issue, get a beginner", "contribution guide from the real code"], "PYTHON / GEMMA 4 *", "orbit")
card("c-konteysocial.svg", "KonteySocial", ["Post, schedule and grow on Instagram", "from your computer. Free, open source"], "CHROME EXTENSION / MIT", "boho",
     logo=os.path.join(os.path.dirname(os.path.abspath(__file__)), "konteysocial-logo.svg"))
featured()
konteycaty()
telemetry(); route(); footer()
for args in [("linkedin", "LinkedIn", OCEAN[2], CREAM), ("youtube", "YouTube", NEON[0], CREAM), ("instagram", "Instagram", NEON[2], CREAM),
             ("x", "X", "#111A16", CREAM), ("email", "Email", SPRING[3], "#10240A"), ("discord", "Discord", NEON[7], CREAM),
             ("reddit", "Reddit", DESERT[5], CREAM), ("bluesky", "Bluesky", OCEAN[5], OCEAN[0]), ("mastodon", "Mastodon", NEON[4], CREAM),
             ("pinterest", "Pinterest", "#8B1E1E", CREAM), ("quora", "Quora", DESERT[2], DESERT[9])]:
    pill(*args)
save("logo.svg", 400, 400, bg(400, 400, texture("knit", 400, 400, SPRING[0], "#064733", 61, .7)) + cat(40, 62, 1.6, lens1="#BFD200", lens2="#007F5F", uid="l"), "Cat logo with retro glasses", 90)
