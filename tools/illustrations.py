#!/usr/bin/env python3
"""Generates the original product illustrations (SVG) in src/assets/img/.

Every image is drawn here from simple shapes, so the catalogue uses no copied or
supplier photography. Run after changing a drawing:  python tools/illustrations.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "img"

BAMBOO = ("#e3bd7f", "#f0d39f", "#bf9452")   # front, top, side
CORK = "#c89562"
KRAFT = "#c6a06a"


def scene(body, top="#f1efe8", bottom="#e2ddd1", floor=440, w=800, h=600, extra_defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<defs>
<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bottom}"/><stop offset="1" stop-color="{top}"/></linearGradient>
<radialGradient id="light" cx=".5" cy=".42" r=".62"><stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"/></filter>
<filter id="blur-s" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>
{extra_defs}
</defs>
<rect width="{w}" height="{h}" fill="url(#wall)"/>
<rect y="{floor}" width="{w}" height="{h - floor}" fill="url(#floor)"/>
<rect width="{w}" height="{h}" fill="url(#light)"/>
{body}
</svg>
'''


def shadow(cx, cy, rx, ry, o=.22):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#2b2418" opacity="{o}" filter="url(#blur)"/>'


def box(x, y, w, h, d, front, top, side, rx=0, grain=None):
    dx, dy = d * .55, d * .35
    s = [f'<polygon points="{x},{y} {x+dx},{y-dy} {x+w+dx},{y-dy} {x+w},{y}" fill="{top}"/>',
         f'<polygon points="{x+w},{y} {x+w+dx},{y-dy} {x+w+dx},{y+h-dy} {x+w},{y+h}" fill="{side}"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{front}"/>']
    if grain:
        for i in range(1, int(w // 18)):
            s.append(f'<line x1="{x+i*18}" y1="{y+3}" x2="{x+i*18+2}" y2="{y+h-3}" stroke="{grain}" stroke-width="1" opacity=".35"/>')
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#sheen)"/>')
    return "".join(s)


def speckles(x0, y0, x1, y1, n, color, seed=7, r=(1.2, 3)):
    out, v = [], seed
    for _ in range(n):
        v = (v * 1103515245 + 12345) % 2**31
        x = x0 + (v % 1000) / 1000 * (x1 - x0)
        v = (v * 1103515245 + 12345) % 2**31
        y = y0 + (v % 1000) / 1000 * (y1 - y0)
        rr = r[0] + (v % 7) / 7 * (r[1] - r[0])
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rr:.1f}"/>')
    return f'<g fill="{color}">{"".join(out)}</g>'


def keyboard(x, y, w, h, persp=18):
    rows = "".join(
        f'<polygon points="{x+persp*(1-i/4)+14},{y+12+i*(h-20)/4} {x+w-persp*(1-i/4)-14},{y+12+i*(h-20)/4} '
        f'{x+w-persp*(1-(i+.7)/4)-14},{y+12+(i+.7)*(h-20)/4} {x+persp*(1-(i+.7)/4)+14},{y+12+(i+.7)*(h-20)/4}" fill="#4b5551"/>'
        for i in range(4))
    return (f'<polygon points="{x+persp},{y} {x+w-persp},{y} {x+w},{y+h} {x},{y+h}" fill="#2a312e"/>'
            f'<polygon points="{x},{y+h} {x+w},{y+h} {x+w},{y+h+8} {x},{y+h+8}" fill="#1b201e"/>{rows}')


def mouse(cx, cy, s=1):
    return (f'<ellipse cx="{cx}" cy="{cy+6*s}" rx="{36*s}" ry="{20*s}" fill="#2b2418" opacity=".18" filter="url(#blur-s)"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{30*s}" ry="{22*s}" fill="url(#mouse)"/>'
            f'<line x1="{cx}" y1="{cy-21*s}" x2="{cx}" y2="{cy-6*s}" stroke="#c9cfcc" stroke-width="2"/>')


MOUSE_DEF = '<radialGradient id="mouse" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#d5dad7"/></radialGradient>'
CORK_DEF = '<linearGradient id="cork" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d6a774"/><stop offset="1" stop-color="#b9824f"/></linearGradient>'


def pen(x1, y1, x2, y2, color, cap="#7aa36b", w=9):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<circle cx="{x2}" cy="{y2}" r="{w*.62}" fill="{cap}"/>')


def phone(x, y, rot):
    return (f'<g transform="rotate({rot} {x+32} {y+60})"><rect x="{x}" y="{y}" width="64" height="122" rx="11" fill="#1f2724"/>'
            f'<rect x="{x+5}" y="{y+7}" width="54" height="106" rx="7" fill="url(#screen)"/></g>')


SCREEN_DEF = '<linearGradient id="screen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9ccab2"/><stop offset="1" stop-color="#3f6f5a"/></linearGradient>'

S = {}

# 1 Bamboo multi-tier organizer
S["bamboo-desk-organizer.svg"] = scene(
    shadow(410, 492, 260, 24)
    + f'<rect x="262" y="150" width="32" height="90" fill="#f6f2e7" stroke="#d9d2c0"/><rect x="302" y="168" width="28" height="74" fill="{KRAFT}"/>'
    + pen(420, 232, 432, 140, "#2f6b4f") + pen(436, 232, 455, 150, "#c0503a", "#e2b15a") + pen(428, 232, 412, 152, "#365f9a", "#d8c29a")
    + box(240, 228, 210, 108, 60, *BAMBOO, grain="#a37a3e")
    + "".join(f'<line x1="{x}" y1="240" x2="{x}" y2="326" stroke="#b48a4b" stroke-width="3"/>' for x in (292, 344, 396))
    + phone(486, 150, -10)
    + box(470, 272, 84, 62, 70, *BAMBOO, grain="#a37a3e")
    + box(220, 338, 340, 150, 92, *BAMBOO, grain="#a37a3e")
    + "".join(f'<rect x="236" y="{y}" width="308" height="38" rx="4" fill="#ecc98f" stroke="#bf9452" stroke-width="2"/>'
              f'<rect x="368" y="{y+15}" width="44" height="8" rx="4" fill="#8a6532"/>' for y in (350, 396, 442)),
    "#eef1ea", "#dbe2d8", extra_defs=SCREEN_DEF)

# 2 Wheat straw pen stand
straw = ("#ead9b2", "#f4e8cb", "#cfb98a")
S["wheat-straw-pen-stand.svg"] = scene(
    shadow(430, 482, 190, 20)
    + pen(320, 300, 296, 150, "#2f6b4f") + pen(345, 300, 360, 132, "#c0503a", "#e2b15a") + pen(365, 300, 388, 160, "#365f9a", "#d8c29a")
    + pen(430, 340, 452, 214, "#d1a23a", "#2f6b4f") + pen(452, 340, 440, 226, "#5d6b8a", "#d8c29a")
    + '<g stroke="#5a5f5c" stroke-width="7" stroke-linecap="round" fill="none"><path d="M515 380 l26 -110"/><path d="M532 380 l-4 -112"/><circle cx="549" cy="258" r="15"/><circle cx="522" cy="252" r="15"/></g>'
    + box(290, 300, 110, 180, 70, *straw) + speckles(296, 306, 396, 476, 40, "#bfa36c", 3)
    + box(400, 340, 90, 140, 70, *straw) + speckles(404, 346, 486, 476, 30, "#bfa36c", 5)
    + box(490, 380, 80, 100, 70, *straw) + speckles(494, 386, 566, 476, 22, "#bfa36c", 9),
    "#f3efe4", "#e4dccb")

# 3 Natural cork desk mat
S["natural-cork-desk-mat.svg"] = scene(
    shadow(400, 480, 360, 22, .25)
    + '<polygon points="140,320 660,320 740,470 60,470" fill="url(#cork)"/><polygon points="60,470 740,470 740,481 60,481" fill="#9d6c3f"/>'
    + speckles(80, 325, 720, 468, 160, "#a8743f", 11, (1, 2.6))
    + keyboard(200, 340, 330, 92, 16)
    + mouse(612, 398)
    + '<g fill="#fff" opacity=".85"><ellipse cx="300" cy="452" rx="9" ry="5"/><ellipse cx="322" cy="460" rx="6" ry="3.5"/><ellipse cx="284" cy="462" rx="4" ry="2.5"/></g>',
    "#f0e9de", "#ded1bd", 380, extra_defs=MOUSE_DEF + CORK_DEF)

# 4 Recycled felt valet tray
felt = '<linearGradient id="felt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c8481"/><stop offset="1" stop-color="#5d6562"/></linearGradient>'
S["recycled-felt-desk-tray.svg"] = scene(
    shadow(400, 470, 250, 22)
    + '<polygon points="230,300 570,300 600,330 200,330" fill="#8a918e"/>'
    + '<polygon points="200,330 600,330 590,420 210,420" fill="#5a625f"/>'
    + '<polygon points="210,420 590,420 600,462 200,462" fill="url(#felt)"/>'
    + '<polygon points="200,330 210,420 200,462 182,345" fill="#6b7370"/><polygon points="600,330 590,420 600,462 618,345" fill="#4f5654"/>'
    + speckles(205, 335, 595, 460, 80, "#4d5452", 21, (.8, 1.6))
    + '<g fill="#d3d7d5"><circle cx="200" cy="338" r="6"/><circle cx="600" cy="338" r="6"/></g>'
    + '<circle cx="290" cy="372" r="22" fill="none" stroke="#c9a74a" stroke-width="6"/><rect x="306" y="378" width="62" height="16" rx="5" fill="#c9a74a" transform="rotate(22 306 378)"/>'
    + '<rect x="420" y="350" width="64" height="40" rx="18" fill="#f5f5f2"/><rect x="420" y="368" width="64" height="2" fill="#d2d5d3"/>'
    + '<path d="M500 400 c40 -28 82 18 42 28 c-40 10 -62 -38 -10 -48 c40 -6 60 30 30 44" fill="none" stroke="#25302b" stroke-width="5"/>',
    "#eceeeb", "#d8dcd8", extra_defs=felt)

# 5 Recycled A5 notebook
S["recycled-paper-a5-notebook.svg"] = scene(
    shadow(410, 480, 210, 22)
    + box(290, 150, 220, 320, 46, KRAFT, "#f6f1e4", "#ebe2cc")
    + "".join(f'<line x1="{511+i*4}" y1="{147-i*2.5}" x2="{511+i*4}" y2="{467-i*2.5}" stroke="#d9cdb2" stroke-width="1"/>' for i in range(1, 7))
    + '<rect x="290" y="150" width="14" height="320" fill="#b38c55"/>'
    + '<rect x="340" y="210" width="130" height="70" rx="4" fill="#efe4cb"/><g stroke="#b9a37a" stroke-width="3" stroke-linecap="round"><line x1="356" y1="234" x2="440" y2="234"/><line x1="356" y1="254" x2="414" y2="254"/></g>'
    + '<text x="440" y="440" font-family="Georgia,serif" font-size="28" fill="#8c6a3d">A5</text>'
    + '<g transform="rotate(-62 560 450)"><rect x="480" y="440" width="170" height="16" rx="7" fill="#dcc79f"/><circle cx="650" cy="448" r="10" fill="#7aa36b"/></g>',
    "#eef0ea", "#dde2d8")

# 6 Plantable seed pens
caps = ["#7aa36b", "#c0503a", "#d1a23a", "#6b8f4a", "#8a6bb0"]
S["plantable-seed-ink-pens.svg"] = scene(
    shadow(330, 470, 210, 18) + shadow(600, 478, 110, 16)
    + "".join(f'<g transform="rotate({-70 + i*5} {250 + i*26} 430)"><rect x="{180 + i*26}" y="422" width="220" height="18" rx="8" fill="#dcc79f"/>'
              f'<rect x="{180 + i*26}" y="422" width="220" height="6" rx="3" fill="#ead9b8"/><path d="M{180 + i*26} 424 l-16 7 l16 7z" fill="#56605c"/>'
              f'<circle cx="{400 + i*26}" cy="431" r="11" fill="{c}"/></g>' for i, c in enumerate(caps))
    + '<path d="M530 360 h150 l-20 112 h-110z" fill="#b8694a"/><rect x="520" y="344" width="170" height="26" rx="6" fill="#cc7c59"/><ellipse cx="605" cy="356" rx="78" ry="8" fill="#4a3526"/>'
    + '<path d="M605 352 c0 -48 -10 -76 -40 -96 M605 318 c10 -30 30 -48 58 -54" stroke="#4f8a4f" stroke-width="6" fill="none" stroke-linecap="round"/>'
    + '<ellipse cx="562" cy="252" rx="26" ry="12" fill="#6aa35f" transform="rotate(30 562 252)"/><ellipse cx="668" cy="262" rx="26" ry="12" fill="#6aa35f" transform="rotate(-20 668 262)"/>',
    "#f0eee6", "#e1ddd0")

# 7 Bamboo cable box
S["bamboo-cable-management-box.svg"] = scene(
    shadow(410, 478, 270, 22)
    + '<path d="M200 430 c-60 10 -110 20 -160 60" stroke="#24302b" stroke-width="7" fill="none" stroke-linecap="round"/>'
    + '<path d="M640 380 c50 0 90 30 130 80" stroke="#24302b" stroke-width="7" fill="none" stroke-linecap="round"/>'
    + box(200, 330, 380, 140, 110, *BAMBOO, grain="#a37a3e")
    + '<path d="M580 360 q30 -24 60 -38 v40 q-30 14 -60 38z" fill="#5c4528"/>'
    + '<path d="M200 412 v-34 q-14 0 -14 17 t14 17z" fill="#5c4528"/>'
    + '<rect x="200" y="330" width="380" height="10" fill="#c49a5b"/>'
    + phone(380, 218, 72),
    "#edf0ea", "#d9e0d6", extra_defs=SCREEN_DEF)

# 8 Recycled wool felt desk pad
wool = '<linearGradient id="wool" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9da19e"/><stop offset="1" stop-color="#7f8481"/></linearGradient>'
S["recycled-wool-felt-desk-pad.svg"] = scene(
    shadow(400, 480, 360, 22, .25)
    + '<polygon points="140,320 660,320 740,470 60,470" fill="url(#wool)"/><polygon points="60,470 740,470 740,480 60,480" fill="#6d726f"/>'
    + '<polygon points="152,330 648,330 722,460 78,460" fill="none" stroke="#d6d9d7" stroke-width="2" stroke-dasharray="7 6"/>'
    + speckles(80, 325, 720, 468, 140, "#8b908d", 4, (.8, 1.8))
    + '<polygon points="270,404 530,404 560,450 240,450" fill="#c7ccc9"/><polygon points="240,450 560,450 560,457 240,457" fill="#9ea4a1"/>'
    + '<polygon points="290,404 510,404 520,250 280,250" fill="#2f3734"/><polygon points="298,398 502,398 511,258 289,258" fill="url(#screen)"/>',
    "#ecebe6", "#d9d7cf", 380, extra_defs=wool + SCREEN_DEF)

# 9 Cork mouse pad
S["cork-mouse-pad.svg"] = scene(
    shadow(400, 452, 230, 30, .25)
    + '<g transform="translate(400 400) scale(1 .52) rotate(-6)"><rect x="-210" y="-160" width="420" height="320" rx="34" fill="#9d6c3f" transform="translate(0 18)"/>'
    + '<rect x="-210" y="-160" width="420" height="320" rx="34" fill="url(#cork)"/></g>'
    + speckles(230, 335, 570, 465, 90, "#a8743f", 13, (1, 2.4))
    + mouse(430, 372, 1.5),
    "#f0e9de", "#ded1bd", 380, extra_defs=MOUSE_DEF + CORK_DEF)

# 10 Cork wrist rest
S["cork-wrist-rest.svg"] = scene(
    shadow(400, 486, 300, 22)
    + keyboard(150, 270, 500, 120, 24)
    + '<polygon points="150,418 650,418 676,398 176,398" fill="#dcae7c"/>'
    + '<rect x="150" y="418" width="500" height="46" rx="20" fill="url(#cork)"/>'
    + '<polygon points="650,418 676,398 676,446 650,464" fill="#a97444"/>'
    + speckles(160, 402, 668, 460, 110, "#a8743f", 17, (1, 2.2)),
    "#f0e9de", "#ded1bd", 400, extra_defs=CORK_DEF)

# 11 Recycled kraft sticky notes
pad = ("#c8a46f", "#dcbd8d", "#b28d58")
S["recycled-kraft-sticky-notes.svg"] = scene(
    shadow(400, 478, 250, 22)
    + box(210, 420, 170, 48, 150, *pad) + "".join(f'<line x1="210" y1="{424+i*6}" x2="380" y2="{424+i*6}" stroke="#a9874f" stroke-width="1" opacity=".6"/>' for i in range(7))
    + box(210, 372, 170, 48, 150, *pad) + "".join(f'<line x1="210" y1="{376+i*6}" x2="380" y2="{376+i*6}" stroke="#a9874f" stroke-width="1" opacity=".6"/>' for i in range(7))
    + box(430, 420, 170, 48, 150, *pad) + "".join(f'<line x1="430" y1="{424+i*6}" x2="600" y2="{424+i*6}" stroke="#a9874f" stroke-width="1" opacity=".6"/>' for i in range(7))
    + '<g transform="rotate(-8 560 240)"><rect x="500" y="180" width="130" height="130" fill="#d4b383"/><rect x="500" y="180" width="130" height="18" fill="#c4a06c"/>'
    + '<path d="M520 230 h80 M520 252 h60 M520 274 h72" stroke="#3b4a5a" stroke-width="3" stroke-linecap="round"/></g>',
    "#f2efe6", "#e2dccd")

# 12 Coconut shell bowl
coco = ('<linearGradient id="shell" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6e4a2e"/><stop offset="1" stop-color="#3f2a1a"/></linearGradient>'
        '<radialGradient id="inner" cx=".5" cy=".4" r=".6"><stop offset="0" stop-color="#9a6a42"/><stop offset="1" stop-color="#6b4528"/></radialGradient>')
S["coconut-shell-desk-bowl.svg"] = scene(
    shadow(400, 472, 200, 22, .3)
    + '<path d="M210 330 a190 130 0 0 0 380 0 z" fill="url(#shell)"/>'
    + '<clipPath id="bowl"><path d="M210 330 a190 130 0 0 0 380 0 z"/></clipPath><g clip-path="url(#bowl)">'
    + "".join(f'<path d="M{230+i*36} 340 q10 60 {30-i*3} 110" stroke="#2d1d12" stroke-width="1.5" fill="none" opacity=".45"/>' for i in range(10)) + '</g>'
    + '<ellipse cx="400" cy="330" rx="190" ry="44" fill="url(#inner)"/><ellipse cx="400" cy="330" rx="190" ry="44" fill="none" stroke="#7c5233" stroke-width="5"/>'
    + '<g fill="none" stroke="#c5ccd0" stroke-width="4" stroke-linecap="round"><path d="M330 330 h40 a8 8 0 0 0 0 -16 h-34 a6 6 0 0 0 0 12 h28"/>'
    + '<path d="M392 340 h40 a8 8 0 0 0 0 -16 h-34 a6 6 0 0 0 0 12 h28" transform="rotate(14 412 332)"/></g>'
    + '<rect x="440" y="312" width="52" height="24" rx="5" fill="#f1ece4"/><rect x="440" y="312" width="20" height="24" rx="5" fill="#5c8fbf"/>'
    + '<path d="M260 330 q40 -10 60 4" stroke="#fff" stroke-width="3" opacity=".25" fill="none"/>',
    "#eeeae2", "#ddd5c7", extra_defs=coco)

# Material comparison (guide)
tiles = ""
for i, (label, base, side) in enumerate([("Bamboo", "#e3bd7f", "#bf9452"), ("Cork", "#c89562", "#a26f40"), ("Recycled plastic", "#7f9fb4", "#5d7f95")]):
    x = 70 + i * 240
    tiles += shadow(x + 95, 452, 110, 16)
    tiles += box(x, 210, 180, 230, 50, base, base, side)
    if i == 0:
        tiles += "".join(f'<line x1="{x+18*j}" y1="212" x2="{x+18*j+2}" y2="438" stroke="#a37a3e" opacity=".5"/>' for j in range(1, 10))
    elif i == 1:
        tiles += speckles(x + 4, 214, x + 176, 436, 70, "#a26f40", 31 + i, (1, 3))
    else:
        tiles += speckles(x + 4, 214, x + 176, 436, 26, "#b9d4df", 41, (3, 8)) + speckles(x + 4, 214, x + 176, 436, 10, "#e2c46a", 43, (3, 6))
    tiles += f'<text x="{x+90}" y="510" text-anchor="middle" font-family="Georgia,serif" font-size="26" fill="#22302a">{label}</text>'
S["material-comparison.svg"] = scene(tiles, "#f3f2ec", "#e3e0d6", 460)

# Homepage hero scene
hero = (
    '<rect x="780" y="70" width="300" height="250" rx="6" fill="#f7fbf8" opacity=".7"/><line x1="930" y1="70" x2="930" y2="320" stroke="#dfe7e1" stroke-width="6"/>'
    '<line x1="780" y1="195" x2="1080" y2="195" stroke="#dfe7e1" stroke-width="6"/>'
    '<rect y="430" width="1200" height="270" fill="url(#desk)"/><rect y="430" width="1200" height="12" fill="#a27448"/>'
    + shadow(630, 440, 220, 14)
    + '<rect x="430" y="96" width="400" height="238" rx="14" fill="#232b28"/><rect x="444" y="110" width="372" height="210" rx="6" fill="url(#screen)"/>'
    '<rect x="612" y="334" width="36" height="86" fill="#8b918e"/><rect x="560" y="418" width="140" height="14" rx="7" fill="#7d8380"/>'
    + shadow(630, 640, 330, 20, .28)
    + '<polygon points="350,470 910,470 960,640 300,640" fill="url(#cork)"/>'
    + speckles(310, 474, 950, 636, 160, "#a8743f", 2, (1, 2.4))
    + keyboard(420, 500, 360, 100, 14) + mouse(860, 560, 1.2)
    + shadow(200, 440, 140, 12)
    + '<rect x="96" y="250" width="30" height="80" fill="#f6f2e7"/><rect x="132" y="262" width="26" height="70" fill="#c6a06a"/>'
    + pen(250, 330, 262, 250, "#2f6b4f") + pen(268, 330, 286, 258, "#c0503a", "#e2b15a")
    + box(80, 322, 250, 112, 60, *BAMBOO, grain="#a37a3e")
    + "".join(f'<rect x="94" y="{y}" width="222" height="28" rx="4" fill="#ecc98f" stroke="#bf9452" stroke-width="2"/><rect x="186" y="{y+10}" width="38" height="7" rx="3" fill="#8a6532"/>' for y in (332, 366, 400))
    + '<g transform="rotate(-8 1040 560)">' + box(960, 500, 160, 210, 20, "#c6a06a", "#f6f1e4", "#ebe2cc") + '<rect x="985" y="540" width="100" height="44" rx="4" fill="#efe4cb"/></g>'
    + shadow(1100, 440, 60, 10)
    + '<path d="M1060 330 h84 l-12 104 h-60z" fill="#b8694a"/><rect x="1052" y="320" width="100" height="18" rx="5" fill="#cc7c59"/>'
    '<path d="M1102 322 c0 -60 -16 -90 -50 -110 M1102 290 c10 -36 34 -56 70 -62 M1100 300 c-20 -20 -40 -24 -64 -18" stroke="#4f8a4f" stroke-width="6" fill="none" stroke-linecap="round"/>'
    '<ellipse cx="1052" cy="210" rx="30" ry="13" fill="#6aa35f" transform="rotate(30 1052 210)"/><ellipse cx="1176" cy="226" rx="30" ry="13" fill="#5d9a55" transform="rotate(-20 1176 226)"/>'
    '<ellipse cx="1032" cy="282" rx="26" ry="11" fill="#78ad6a" transform="rotate(-24 1032 282)"/>'
)
desk = '<linearGradient id="desk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c39467"/><stop offset="1" stop-color="#a87b51"/></linearGradient>'
S["home-workspace.svg"] = scene(hero, "#e9f0eb", "#d6e2da", 430, 1200, 700, extra_defs=desk + SCREEN_DEF + MOUSE_DEF + CORK_DEF)

S["favicon.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#1f5c45"/>'
                    '<path d="M17 45c0-17 13-28 31-28-1 19-12 29-27 29" fill="#e9f1ec"/><path d="M17 47c7-9 13-15 23-21" stroke="#1f5c45" stroke-width="3.2" fill="none" stroke-linecap="round"/></svg>\n')

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in S.items():
        (OUT / name).write_text(svg, encoding="utf-8")
    print(f"Wrote {len(S)} illustrations to {OUT}")
