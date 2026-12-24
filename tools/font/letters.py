"""Our own letters. Every one is a few strokes of a single round pen, as if laid with a strand of wool.
Writes the font for running text (public/font/frost.woff2, two weights) and the strokes themselves (src/draw/letters.json),
from which the game lays woollen headings, paints the numbers on the board and presses the title into the snow.
    python tools/font/letters.py [picture.png]"""
import json, math, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely.geometry import LineString, Point
from shapely.ops import unary_union


def L(*p): return [tuple(map(float, q)) for q in p]
def A(cx, cy, rx, ry, a, b, n=None):
    n = n or max(3, int(abs(b - a) / 7.5))
    return [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
def Q(a, b, c, n=14): return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]) for t in [i / n for i in range(n + 1)]]
def O(cx, cy, rx, ry, a=90): return A(cx, cy, rx, ry, a, a + 360, 44)
def dot(x, y): return [(x, y), (x, y + 1)]


X = 480
G = {
    'A': (540, L((0, 0), (270, 700), (540, 0)), L((92, 235), (448, 235))),
    'B': (450, L((0, 0), (0, 700), (230, 700)) + A(230, 533, 170, 167, 85, -90) + L((0, 366)), L((230, 366)) + A(255, 183, 195, 183, 85, -90) + L((0, 0))),
    'C': (560, A(330, 350, 330, 350, 47, 313)),
    'D': (540, L((0, 0), (0, 700), (190, 700)) + A(190, 350, 350, 350, 85, -90) + L((0, 0))),
    'E': (400, L((400, 700), (0, 700), (0, 0), (400, 0)), L((0, 362), (340, 362))),
    'F': (390, L((390, 700), (0, 700), (0, 0)), L((0, 350), (325, 350))),
    'G': (650, A(330, 350, 330, 350, 47, 354) + L((650, 325), (390, 325))),
    'H': (500, L((0, 0), (0, 700)), L((500, 0), (500, 700)), L((0, 360), (500, 360))),
    'I': (0, L((0, 0), (0, 700))),
    'J': (300, L((300, 700), (300, 180)) + A(150, 180, 150, 180, -6, -165)),
    'K': (450, L((0, 0), (0, 700)), L((430, 700), (0, 262)), L((158, 423), (450, 0))),
    'L': (380, L((0, 700), (0, 0), (380, 0))),
    'M': (660, L((0, 0), (50, 700), (330, 190), (610, 700), (660, 0))),
    'N': (510, L((0, 0), (0, 700), (510, 0), (510, 700))),
    'O': (700, O(350, 350, 350, 350)),
    'P': (440, L((0, 0), (0, 700), (240, 700)) + A(240, 505, 200, 195, 85, -90) + L((0, 310))),
    'Q': (700, O(350, 350, 350, 350), L((430, 185), (640, -30))),
    'R': (450, L((0, 0), (0, 700), (240, 700)) + A(240, 510, 195, 190, 85, -90) + L((0, 320)), L((215, 320), (450, 0))),
    'S': (420, A(212, 527, 190, 173, 32, 262) + A(212, 177, 208, 177, 82, -148)),
    'T': (500, L((0, 700), (500, 700)), L((250, 700), (250, 0))),
    'U': (490, L((0, 700), (0, 245)) + A(245, 245, 245, 245, 185, 355) + L((490, 245), (490, 700))),
    'V': (530, L((0, 700), (265, 0), (530, 700))),
    'W': (820, L((0, 700), (195, 0), (410, 610), (625, 0), (820, 700))),
    'X': (480, L((0, 700), (480, 0)), L((480, 700), (0, 0))),
    'Y': (500, L((0, 700), (250, 330), (500, 700)), L((250, 330), (250, 0))),
    'Z': (470, L((15, 700), (460, 700), (0, 0), (470, 0))),
    'a': (430, O(215, 240, 215, 240, 0), L((430, X), (430, 0))), 'b': (430, L((0, 740), (0, 0)), O(215, 240, 215, 240, 180)),
    'c': (380, A(220, 240, 220, 240, 45, 315)), 'd': (430, O(215, 240, 215, 240, 0), L((430, 740), (430, 0))),
    'e': (428, L((5, 250), (426, 250)) + A(215, 240, 213, 240, 6, 318)), 'f': (255, L((110, 0), (110, 580)) + A(235, 580, 125, 160, 175, 72), L((0, 465), (240, 465))),
    'g': (430, O(215, 240, 215, 240, 0), L((430, X), (430, -20)) + A(215, -20, 215, 190, -6, -150)), 'h': (380, L((0, 740), (0, 0)), L((0, 270)) + A(190, 270, 190, 210, 175, 5) + L((380, 270), (380, 0))),
    'i': (0, L((0, X), (0, 0)), dot(0, 675)), 'j': (100, L((100, X), (100, -60)) + A(-20, -60, 120, 150, -6, -85), dot(100, 675)),
    'k': (350, L((0, 740), (0, 0)), L((335, X), (0, 175)), L((118, 283), (350, 0))), 'l': (105, L((0, 740), (0, 105)) + A(105, 105, 105, 105, 185, 268)),
    'm': (640, L((0, X), (0, 0)), L((0, 295)) + A(160, 295, 160, 185, 175, 5) + L((320, 295), (320, 0)), L((320, 295)) + A(480, 295, 160, 185, 175, 5) + L((640, 295), (640, 0))),
    'n': (380, L((0, X), (0, 0)), L((0, 270)) + A(190, 270, 190, 210, 175, 5) + L((380, 270), (380, 0))), 'o': (440, O(220, 240, 220, 240)),
    'p': (430, L((0, X), (0, -205)), O(215, 240, 215, 240, 180)), 'q': (430, O(215, 240, 215, 240, 0), L((430, X), (430, -205))),
    'r': (265, L((0, X), (0, 0)), L((0, 260)) + A(185, 260, 185, 220, 175, 62)), 's': (315, A(160, 361, 140, 119, 38, 260) + A(160, 121, 153, 121, 80, -145)),
    't': (265, L((110, 640), (110, 130)) + A(230, 130, 120, 130, 185, 290), L((0, X - 10), (250, X - 10))), 'u': (380, L((0, X), (0, 205)) + A(190, 205, 190, 205, 185, 355) + L((380, 205)), L((380, X), (380, 0))),
    'v': (400, L((0, X), (200, 0), (400, X))), 'w': (620, L((0, X), (150, 0), (310, 415), (470, 0), (620, X))), 'x': (360, L((0, X), (360, 0)), L((360, X), (0, 0))),
    'y': (410, L((0, X), (205, 15)), L((410, X), (130, -205))), 'z': (360, L((10, X), (350, X), (0, 0), (360, 0))),
    '0': (430, O(215, 350, 205, 350)), '1': (430, L((90, 545), (265, 700), (265, 0))), '2': (430, A(212, 497, 198, 203, 165, -28) + L((8, 0), (430, 0))),
    '3': (430, A(205, 530, 180, 170, 150, -80) + L((190, 360)), L((190, 360)) + A(205, 180, 212, 180, 85, -150)), '4': (430, L((325, 0), (325, 700), (0, 205), (430, 205))),
    '5': (430, L((385, 700), (85, 700), (52, 395)) + A(205, 225, 215, 225, 128, -148)), '6': (430, O(215, 213, 206, 213, 180), Q((365, 700), (55, 520), (9, 213))), '7': (430, L((5, 700), (425, 700), (150, 0))),
    '8': (430, O(215, 533, 168, 167, 270), O(215, 183, 207, 183)), '9': (430, O(215, 487, 206, 213, 0), Q((65, 0), (375, 180), (421, 487))),
    '.': (0, dot(0, 0)), ',': (30, L((25, 15), (-20, -125))), ':': (0, dot(0, 0), dot(0, 400)), ';': (30, L((25, 15), (-20, -125)), dot(25, 400)), '!': (0, L((0, 700), (0, 215)), dot(0, 0)),
    '?': (350, A(175, 527, 172, 173, 160, -55) + Q((274, 385), (175, 320), (175, 205)), dot(175, 0)), "'": (0, L((0, 700), (0, 555))), '"': (130, L((0, 700), (0, 555)), L((130, 700), (130, 555))),
    '-': (210, L((0, 250), (210, 250))), '\u2013': (400, L((0, 250), (400, 250))), '+': (380, L((0, 290), (380, 290)), L((190, 100), (190, 480))), '\u00d7': (300, L((0, 140), (300, 440)), L((300, 140), (0, 440))),
    '/': (300, L((0, -60), (300, 760))), '(': (140, A(330, 320, 330, 520, 128, 232)), ')': (140, A(-190, 320, 330, 520, 52, -52)), '=': (360, L((0, 200), (360, 200)), L((0, 380), (360, 380))),
    '\u2026': (400, dot(0, 0), dot(200, 0), dot(400, 0)), '\u2192': (520, L((0, 270), (520, 270)), L((330, 460), (520, 270), (330, 80))), '\u2190': (520, L((520, 270), (0, 270)), L((190, 460), (0, 270), (190, 80))),
    '\u2022': (0, dot(0, 260), dot(0, 261)), '%': (560, O(110, 580, 110, 120), O(450, 120, 110, 120), L((480, 700), (80, 0))), '&': (560, Q((560, 0), (110, 420), (110, 560)) + A(225, 565, 115, 135, 180, -10) + Q((338, 540), (330, 420), (150, 330)) + A(190, 170, 190, 170, 105, 300) + Q((285, 23), (440, 80), (480, 330))),
}
G['\u2019'] = G["'"]; G['\u201c'] = G['\u201d'] = G['"']; G['\u2014'] = G['\u2013']
KERN = {'A': 'TVWYvwy', 'T': 'Aaceodgqsurmnpzvwyx.,-', 'V': 'Aaeo.,', 'W': 'Aaeo.,', 'Y': 'Aaeogqdsu.,-', 'L': 'TVWYvy', 'P': 'A.,', 'F': 'Aaeo.,', 'r': '.,a', 'v': '.,aeo', 'w': '.,aeo', 'y': '.,aeo', 'K': 'OCGovy', 'R': 'TVY'}


def shape(strokes, w):
    r = []
    for s in strokes:
        r.append(Point(s[0]).buffer(w * 0.60, quad_segs=9) if len(s) == 2 and abs(s[0][1] - s[1][1]) <= 1 and s[0][0] == s[1][0] else LineString(s).buffer(w / 2, cap_style='round', join_style='round', quad_segs=7))
    return unary_union(r)


def build(path, w, weight, name):
    up = w / 2
    order, cmap, glyphs, metrics = ['.notdef', 'space'], {32: 'space', 160: 'space'}, {'.notdef': TTGlyphPen(None).glyph(), 'space': TTGlyphPen(None).glyph()}, {'.notdef': (400, 0), 'space': (270, 0)}
    for ch, (adv, *st) in G.items():
        n = f'u{ord(ch):04x}'; order.append(n); cmap[ord(ch)] = n; pen = TTGlyphPen(None); side = 62 + w / 2 - (16 if ch in 'AVWYvwyOCGQoce' else 0)
        g = shape(st, w).simplify(0.7)
        for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
            for k, ring in enumerate([p.exterior, *p.interiors]):
                c = list(ring.coords)[:-1]
                if (ring.is_ccw) == (k == 0): c.reverse()
                pen.moveTo((round(c[0][0] + side), round(c[0][1] + up)))
                for q in c[1:]: pen.lineTo((round(q[0] + side), round(q[1] + up)))
                pen.closePath()
        glyphs[n] = pen.glyph(); metrics[n] = (round(adv + side * 2), 0)
    f = FontBuilder(1000, isTTF=True); f.setupGlyphOrder(order); f.setupCharacterMap(cmap); f.setupGlyf(glyphs)
    f.setupHorizontalMetrics({k: (a, f.font['glyf'][k].xMin if getattr(f.font['glyf'][k], 'numberOfContours', 0) else 0) for k, (a, _) in metrics.items()})
    f.setupHorizontalHeader(ascent=960, descent=-290); f.setupNameTable(dict(familyName='Frost', styleName=name)); f.setupOS2(sTypoAscender=960, sTypoDescender=-290, usWinAscent=960, usWinDescent=290, usWeightClass=weight); f.setupPost()
    rules = '\n'.join(f'pos u{ord(a):04x} u{ord(b):04x} {-70 if a in "TVYL" and b not in "TVWY" else -52};' for a, bs in KERN.items() for b in bs if b in G)
    f.addOpenTypeFeatures('languagesystem DFLT dflt; languagesystem latn dflt; feature kern {\n' + rules + '\n} kern;')
    f.font.flavor = 'woff2'; f.save(path)


build('public/font/frost.woff2', 88, 400, 'Regular'); build('public/font/frost_bold.woff2', 132, 700, 'Bold')
keep = {ch: [adv, [[round(v) for p in s for v in p] for s in st]] for ch, (adv, *st) in G.items() if ch.isupper() or ch.isdigit() or ch in "+-!?'.,:&/"}
json.dump(keep, open('src/draw/letters.json', 'w', encoding='utf-8', newline='\n'), separators=(',', ':'))
import os
print({p: os.path.getsize(p) for p in ('public/font/frost.woff2', 'public/font/frost_bold.woff2', 'src/draw/letters.json')})
