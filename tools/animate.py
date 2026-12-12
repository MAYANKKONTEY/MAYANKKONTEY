"""Adds motion to the original terminal block and its 01 header.  Run: python3 animate.py <assets-in> <assets-out>"""
import re, sys, os
src, out = sys.argv[1], sys.argv[2]
MARK = 'data-motion="2"'

def rect(x, y, fill, w=16, h=16, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'

def terminal(s):
    css = ("@keyframes down{0%,58%{opacity:1}59%,97%{opacity:0}98%,100%{opacity:1}}"
           "@keyframes wa{0%,58%{opacity:0}59%,68%{opacity:1}69%,78%{opacity:0}79%,88%{opacity:1}89%,100%{opacity:0}}"
           "@keyframes wb{0%,68%{opacity:0}69%,78%{opacity:1}79%,88%{opacity:0}89%,97%{opacity:1}98%,100%{opacity:0}}"
           ".down{animation:down 6s steps(1) infinite}.wa{animation:wa 6s steps(1) infinite}.wb{animation:wb 6s steps(1) infinite}"
           "@keyframes look{0%,40%{transform:none}45%,60%{transform:translateX(-16px)}65%,80%{transform:translateX(16px)}85%,100%{transform:none}}"
           ".look{animation:look 7s steps(1,end) infinite}"
           "@keyframes talk{0%,100%{opacity:0}25%,75%{opacity:1}50%{opacity:0}}.talk{animation:talk .9s steps(1) infinite}"
           "@keyframes tap{50%{transform:translateY(-8px)}}.tapl{animation:tap .8s steps(1) infinite}.tapr{animation:tap .8s steps(1) .4s infinite}"
           "@keyframes sig{from{transform:scale(.3);opacity:.9}to{transform:scale(2.4);opacity:0}}"
           ".sig{transform-box:fill-box;transform-origin:center;animation:sig 2s ease-out infinite}"
           "@keyframes scan{from{transform:translateY(0)}to{transform:translateY(452px)}}.scan{animation:scan 4s linear infinite}"
           "@keyframes rise{from{transform:translateY(0);opacity:0}20%{opacity:.9}to{transform:translateY(-190px);opacity:0}}"
           ".rise{animation:rise 5s linear infinite}"
           "@keyframes hl{to{transform:translateY(300px)}}.hl{animation:hl 10s steps(10) 2.4s infinite}"
           "@keyframes ty{from{transform:translateX(-152px)}}.type{animation:ty 1.3s steps(13) .25s both}"
           "@keyframes sw{0%,30%,100%{transform:none}15%{transform:translateY(-9px)}}.sw{animation:sw 2.4s ease-in-out infinite}"
           "@media (prefers-reduced-motion:reduce){.ln{opacity:1!important}}")   # text stays visible with motion off
    s = s.replace("</style>", css + "</style>", 1)

    # pixel bot: split into parts so each can move
    m = re.search(r'<g class="bob" transform="(translate\([^)]*\))">(.*?)</g>', s, re.S)
    place, body = m[1], m[2]
    rects = re.findall(r"<rect [^>]*/>", body)
    xy = lambda r: (int(re.search(r' x="(\d+)"', r)[1]), int(re.search(r' y="(\d+)"', r)[1]))
    arm = [r for r in rects if xy(r)[0] >= 176 and xy(r)[1] in (192, 208)]
    pupils = [r for r in rects if "blink-eye" in r]
    lf = [r for r in rects if xy(r)[0] in (64, 80) and xy(r)[1] >= 224]
    rf = [r for r in rects if xy(r)[0] in (128, 144) and xy(r)[1] >= 224]
    rest = [r for r in rects if r not in arm + pupils + lf + rf]
    whites = "".join(rect(x, 80, "#F2EFE9") for x in (64, 144))
    raised = lambda pts: "".join(rect(x, y, "#4B3F99") for x, y in pts)
    bot = ("".join(rest) + whites + f'<g class="look">{"".join(pupils)}</g>'
           + rect(80, 128, "#0D0B1E", 48, 8, 'class="talk" opacity="0"')
           + f'<g class="down">{"".join(arm)}</g>'
           + f'<g class="wa" opacity="0">{raised([(192,160),(208,160),(208,144),(208,128),(208,112),(224,112)])}</g>'
           + f'<g class="wb" opacity="0">{raised([(192,160),(208,160),(208,144),(208,128),(192,112),(208,112)])}</g>'
           + f'<g class="tapl">{"".join(lf)}</g><g class="tapr">{"".join(rf)}</g>')
    extras = "".join(f'<circle class="sig" cx="222" cy="187" r="14" fill="none" stroke="#FFB700" stroke-width="2" style="animation-delay:{d}s" opacity="0"/>' for d in (0, 1))
    for i, (x, y, c) in enumerate([(70, 470, "#7C5CFF"), (385, 430, "#FF7B00"), (100, 340, "#FFB700"), (360, 290, "#B4A2FF"), (80, 230, "#2B9348"), (390, 190, "#7C5CFF")]):
        extras += f'<g class="rise" style="animation-delay:{i*.8}s" opacity="0">{rect(x, y, c, 8, 8)}{rect(x+8, y-8, c, 8, 8)}</g>'
    extras += rect(40, 90, "#B4A2FF", 380, 3, 'class="scan" opacity=".22"')
    # outer <g> positions, inner <g> bobs (one element cannot do both: CSS would overwrite the position)
    s = s[:m.start()] + f'<g transform="{place}"><g class="bob">{bot}</g></g>' + extras + s[m.end():]

    # moving highlight behind the info rows
    first = s.index('<g class="ln"')
    s = s[:first] + rect(458, 154, "#B4A2FF", 780, 24, 'class="hl" rx="6" opacity=".10"') + s[first:]
    # typed name with cursor
    cover = f'<g class="type">{rect(622, 92, "#11141B", 160, 26)}{rect(624, 94, "#FF7B00", 10, 20, chr(99)+"lass=" + chr(34) + "cur" + chr(34))}</g>'
    s = re.sub(r'(>mayank@kontey</text></g>)', lambda g: g[1] + cover, s, count=1)
    # colour swatches ripple
    n = iter(range(8))
    s = re.sub(r'<rect x="(\d+)" y="554" width="30" height="18" fill="(#\w+)"/>',
               lambda g: f'<rect class="sw" style="animation-delay:{next(n)*.12:.2f}s" x="{g[1]}" y="554" width="30" height="18" fill="{g[2]}"/>', s)
    return s.replace("<svg ", f"<svg {MARK} ", 1)

def heading(s):
    css = ("@keyframes pop{50%{opacity:.15}}.pop{animation:pop 1.2s steps(1) infinite}"
           "@keyframes run{from{transform:translateX(0);opacity:0}10%,90%{opacity:1}to{transform:translateX(780px);opacity:0}}"
           ".run{animation:run 3.2s ease-in-out infinite}@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    line = re.search(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)"', s)
    extra = ""
    if line:
        x1, y, x2 = float(line[1]), float(line[2]), float(line[3])
        css = css.replace("780px", f"{x2 - x1 - 24:.0f}px")
        extra = rect(x1, y - 2, "#FF7B00", 24, 4, 'class="run" opacity="0"')
    s = re.sub(r'(<rect [^>]*fill="#FF7B00")', r'\1 class="pop"', s, count=1)
    return s.replace("</svg>", f"<style>{css}</style>{extra}</svg>").replace("<svg ", f"<svg {MARK} ", 1)

os.makedirs(out, exist_ok=True)
for name, fn in (("neofetch-v2.svg", terminal), ("h1.svg", heading)):
    s = open(os.path.join(src, name)).read()
    if MARK not in s:
        s = fn(s)
    open(os.path.join(out, name), "w").write(s)
