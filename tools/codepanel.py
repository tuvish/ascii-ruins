"""Render the left "code" panel for the 16:9 cut: real snippets from rain-gate.html,
typed in sync with what the scene shows. Writes raw RGB frames to stdout (pipe to ffmpeg).

  python tools/codepanel.py --w 920 --h 1080 --fps 30 --seconds 22 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 920x1080 -r 30 -i - ...
"""
import argparse, re, sys
from PIL import Image, ImageDraw, ImageFont
from pygments.lexers import JavascriptLexer, GLShaderLexer as GLSLLexer
from pygments.token import Token

ap = argparse.ArgumentParser()
ap.add_argument("--w", type=int, default=920); ap.add_argument("--h", type=int, default=1080)
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--seconds", type=float, default=22)
ap.add_argument("--src", default="rain-gate.html"); ap.add_argument("--still", type=float)
A = ap.parse_args()

SRC = open(A.src, encoding="utf8").read().split("\n")
def find(s):                                  # 1-based line of the first line containing s
    for i, l in enumerate(SRC):
        if s in l: return i + 1
    raise SystemExit("snippet anchor not found: " + s)

# (start, end, title, note, anchor_first, anchor_last, lexer)
SEG = [
    (0.0, 4.4, "01  wind", "Layered sine gusts drive everything: grass, rain, fire, mist.",
     "// wind: layered gusts", "wind.off.addScaledVector", JavascriptLexer),
    (4.4, 8.8, "02  grass", "130k blades drawn as screen-space strokes. Bent by gusts, pushed aside by the hero.",
     "float wave  = sin(dot(B.xz, wd)", "vC = aCol * moonlit", GLSLLexer),
    (8.8, 13.2, "03  torch", "Every frame the torch spawns flame, ember and smoke particles.",
     "function burn(src, dt, power, acc)", "smokePool.emit(src.x", JavascriptLexer),
    (13.2, 17.6, "04  ascii pass", "Each surface gets its own glyph family: letters for stone, dashes for water.",
     "if (kind > .9) {", "g = glyph(${S('gr')}", GLSLLexer),
    (17.6, 99, "05  rain", "Rain slants with the wind and loops forever above the camera.",
     "float H = 16., V = 26.;", "vA = .13 + .22 * aSeed.y;", GLSLLexer),
]

BG = (9, 10, 18); PANEL = (13, 14, 24); GUT = (70, 76, 98); TXT = (200, 204, 220)
COL = {Token.Keyword: (150, 140, 255), Token.Keyword.Type: (150, 140, 255), Token.Name.Builtin: (130, 190, 255),
       Token.Literal.Number: (232, 162, 92), Token.Literal.String: (143, 201, 168), Token.Comment: (92, 99, 120),
       Token.Name.Function: (201, 209, 255), Token.Operator: (170, 176, 200), Token.Punctuation: (130, 136, 160)}
def color(tt):
    while tt is not None:
        if tt in COL: return COL[tt]
        tt = tt.parent
    return TXT

F = "C:/Windows/Fonts/"
S = A.h / 1080                                   # supersample: layout in 1080p units, drawn at S x
PW, PH = A.w, A.h; A.w, A.h = round(A.w / S), 1080
def fnt(name, size): return ImageFont.truetype(F + name, round(size * S))
mono = fnt("consola.ttf", 21); uiS = fnt("segoeui.ttf", 19); uiB = fnt("segoeuib.ttf", 34)
CWID = mono.getlength("M") / S; LH = 31
class SD:                                        # ImageDraw that takes 1080p-unit coordinates
    def __init__(s, im): s.d = ImageDraw.Draw(im)
    def text(s, xy, t, **k): s.d.text((xy[0] * S, xy[1] * S), t, **k)
    def rectangle(s, b, **k): s.d.rectangle([v * S for v in b], **k)
    def line(s, b, **k): s.d.line([v * S for v in b], width=max(1, round(S)), **k)
X0, GUTW = 40, 58
MAXC = int((A.w - X0 - GUTW - 30) // CWID)

def build(seg):
    a, b = find(seg[4]), find(seg[5])
    lines = SRC[a - 1:b]
    ind = min(len(l) - len(l.lstrip()) for l in lines if l.strip())
    rows = []                                    # (lineno or None, [(text, color)])
    for n, l in enumerate(lines, a):
        l = l[ind:]
        runs = [(v, color(t)) for t, v in seg[6]().get_tokens(l) if v != "\n"]
        # soft-wrap long lines at MAXC, continuation rows indented 4
        cur, width, first = [], 0, True
        lim = MAXC
        for text, c in runs:
            while text:
                room = lim - width
                if len(text) > room and len(text) <= 24 and width > 8:      # short token: move it whole to the next row
                    rows.append((n if first else None, cur)); first = False
                    cur, width, lim = [("    ", TXT)], 4, MAXC; continue
                if len(text) <= room: cur.append((text, c)); width += len(text); text = ""
                else:
                    cut = text[:room]; sp = cut.rfind(" ")
                    if sp > 8 and len(text) > room: cut = cut[:sp + 1]
                    cur.append((cut, c)); text = text[len(cut):]
                    rows.append((n if first else None, cur)); first = False
                    cur, width, lim = [("    ", TXT)], 4, MAXC
        rows.append((n if first else None, cur))
    return rows

ROWS = [build(s) for s in SEG]
TOTALS = [sum(len(t) for _, r in rows for t, _ in r) for rows in ROWS]

def frame(t):
    im = Image.new("RGB", (PW, PH), BG); d = SD(im)
    si = max(i for i, s in enumerate(SEG) if t >= s[0]); s = SEG[si]
    k = (t - s[0]) / (min(s[1], A.seconds) - s[0])
    # header: file tab + section title + note
    d.rectangle([0, 0, A.w, 54], fill=PANEL)
    d.rectangle([X0 - 16, 12, X0 + 210, 54], fill=BG)
    d.text((X0, 20), "rain-gate.html", font=uiS, fill=(205, 210, 230))
    d.text((X0 + 240, 20), "three.js  ·  GLSL", font=uiS, fill=GUT)
    fade = min(1, (t - s[0]) / .35)
    tc = tuple(int(BG[i] + (c - BG[i]) * fade) for i, c in enumerate((235, 238, 250)))
    nc = tuple(int(BG[i] + (c - BG[i]) * fade) for i, c in enumerate((140, 146, 170)))
    d.text((X0, 92), s[2], font=uiB, fill=tc)
    d.text((X0, 142), s[3], font=uiS, fill=nc)
    # progress pips
    for i in range(len(SEG)):
        x = X0 + i * 34
        d.rectangle([x, 76, x + 26, 79], fill=(150, 140, 255) if i == si else (40, 44, 62))
    # code, typed: whole snippet lands by 70% of the segment
    shown = int(TOTALS[si] * min(1, k / .7))
    y = 204; left = shown; cur_xy = None
    for ln, runs in ROWS[si]:
        if y > A.h - 70: break
        if ln is not None: d.text((X0, y), f"{ln:>4}", font=mono, fill=GUT)
        x = X0 + GUTW
        for text, c in runs:
            if left <= 0: break
            part = text[:left]; left -= len(part)
            d.text((x, y), part, font=mono, fill=c); x += CWID * len(part)
        if left <= 0 and cur_xy is None: cur_xy = (x, y)
        y += LH
        if left <= 0: break
    if cur_xy and (k < .7 or int(t * 2) % 2 == 0):
        d.rectangle([cur_xy[0] + 1, cur_xy[1] + 2, cur_xy[0] + CWID - 1, cur_xy[1] + LH - 5], fill=(150, 140, 255))
    # footer
    d.line([X0, A.h - 52, A.w - 30, A.h - 52], fill=(30, 33, 48))
    d.text((X0, A.h - 40), "tuvish.github.io/ascii-ruins", font=uiS, fill=(120, 126, 150))
    return im

if A.still is not None:
    frame(A.still).save("out/codepanel.png"); sys.exit()
out = sys.stdout.buffer
for f in range(int(A.seconds * A.fps)):
    out.write(frame(f / A.fps).tobytes())
