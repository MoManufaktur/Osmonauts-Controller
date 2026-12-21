#!/usr/bin/env python3
"""Osmonauts – builds the logo files (line drawing) in the Wasserveredelung corporate design.

usage: python3 tools/logo/build_logo.py <fonts folder> <output folder>

<fonts folder> needs cormorant-garamond-latin-600-normal.woff2, lato-latin-400-normal.woff2 and lato-latin-700-normal.woff2
(npm: @fontsource/cormorant-garamond, @fontsource/lato - both SIL Open Font License).
All text is converted to paths, so the SVG files need no fonts.

Mark: astronaut helmet ("-nauts") with a water drop in the visor, an orbit around it and
a wave line under the collar - drop and wave are the two picture motifs of the Wasserveredelung brand.
Colours (Wasserveredelung corporate design):
  flat light  tiefblau  #0B6FA8 on white / gletscherweiss
  flat dark   aqua-hell #2CCFEF on nachtblau #0B1C2A
  gradient    wasserblau #0095E3 -> aqua #00D8F1 (bottom to top), subline flat wasserblau
"""
import io, math, os, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONTS, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SERIF = os.path.join(FONTS, 'cormorant-garamond-latin-600-normal.woff2')
SANS = os.path.join(FONTS, 'lato-latin-700-normal.woff2')
SANS_REGULAR = os.path.join(FONTS, 'lato-latin-400-normal.woff2')

TIEFBLAU, AQUA_HELL, WASSERBLAU, AQUA, NACHTBLAU, GLETSCHER = '#0B6FA8', '#2CCFEF', '#0095E3', '#00D8F1', '#0B1C2A', '#F3F8FA'


def text_path(font_file, text, size, x, y, tracking=0.0):
    """text -> SVG path data (shaped with HarfBuzz, so kerning is kept); returns (d, width)"""
    tt = TTFont(font_file)
    tt.flavor = None                                   # HarfBuzz cannot read WOFF2 -> hand it plain TrueType bytes
    raw = io.BytesIO(); tt.save(raw)
    font = hb.Font(hb.Face(raw.getvalue()))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': True, 'liga': True})
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    upm = tt['head'].unitsPerEm
    s = size / upm
    pen = SVGPathPen(gs, lambda v: f'{v:.2f}'.rstrip('0').rstrip('.'))
    cx = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        tp = TransformPen(pen, (s, 0, 0, -s, x + (cx + pos.x_offset) * s, y - pos.y_offset * s))
        gs[name].draw(tp)
        cx += pos.x_advance + tracking * upm
    return pen.getCommands(), (cx - tracking * upm) * s


# ---------- mark (line drawing, 120 x 120 grid) ----------
HC, HR = (60, 50), 33          # helmet circle
SW = 4.2                       # stroke width
ORBIT = dict(cx=60, cy=66, rx=55, ry=11.5, rot=math.radians(-12))


def orbit_point(t):
    o = ORBIT
    ex, ey = o['rx'] * math.cos(t), o['ry'] * math.sin(t)
    return (o['cx'] + ex * math.cos(o['rot']) - ey * math.sin(o['rot']),
            o['cy'] + ex * math.sin(o['rot']) + ey * math.cos(o['rot']))


def segments(pts):
    """[(x, y, visible)] -> SVG path data of the visible runs (closed curves are joined at the seam)"""
    segs, cur = [], []
    for x, y, v in pts:
        if v:
            cur.append((x, y))
        elif cur:
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    return ['M' + ' L'.join(f'{x:.2f},{y:.2f}' for x, y in sg[::2] + [sg[-1]]) for sg in segs if len(sg) > 3]


N = 720
GAP = 4.8


def front_orbit():
    return [orbit_point(2 * math.pi * i / N) for i in range(N // 2 + 1)]       # sin(t) >= 0 -> in front


def orbit_paths():
    """orbit ring: the front half runs in front of the helmet without a break,
    the back half disappears behind the helmet (with a small gap at the shell)"""
    pts = []
    for i in range(N + 1):
        t = math.pi + math.pi * i / N                                       # back half, left -> right
        x, y = orbit_point(t)
        pts.append((x, y, math.hypot(x - HC[0], y - HC[1]) > HR + GAP))
    back = segments(pts)
    front = segments([(x, y, True) for x, y in front_orbit()])
    return back + front


def shell_paths():
    """helmet shell: ends with a small gap above the front orbit - the helmet sits inside the ring"""
    fo = front_orbit()
    def orbit_y(x):
        return min(fo, key=lambda p: abs(p[0] - x))[1]
    pts = []
    for i in range(0, 360 * 4 + 1):
        a = math.radians(90 + i / 4)                       # start at the bottom, so the gap is one piece
        x, y = HC[0] + HR * math.cos(a), HC[1] + HR * math.sin(a)
        pts.append((x, y, y < orbit_y(x) - GAP))
    return segments(pts)


def mark_paths(simple=False):
    p = shell_paths()
    # visor
    p.append('M40,45 C40,34.5 48.5,29 60,29 C71.5,29 80,34.5 80,45 C80,56.5 71.5,62 60,62 C48.5,62 40,56.5 40,45 Z')
    # water drop in the visor
    p.append('M60,34.5 C60,34.5 52.5,43.5 52.5,49 A7.5,7.5 0 0 0 67.5,49 C67.5,43.5 60,34.5 60,34.5 Z')
    # visor reflection
    if not simple:
        p.append('M45.5,42.5 C46.2,38.6 48.8,36 52,35')
    # collar
    p.append('M43,88 C50,94.5 70,94.5 77,88')
    # wave (water / membrane)
    if not simple:
        p.append('M33,106 q6.75,-5.5 13.5,0 t13.5,0 t13.5,0 t13.5,0')
    p += orbit_paths()
    return p


def mark_group(stroke, transform='', simple=False):
    t = f' transform="{transform}"' if transform else ''
    body = ''.join(f'<path d="{d}"/>' for d in mark_paths(simple))
    return (f'<g{t} fill="none" stroke="{stroke}" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round">'
            f'{body}</g>')


def gradient_def(gid, y1, y2):
    return (f'<defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y2}" x2="0" y2="{y1}">'
            f'<stop offset="0" stop-color="{WASSERBLAU}"/><stop offset="1" stop-color="{AQUA}"/></linearGradient></defs>')


# ---------- versions ----------
VERSIONS = {
    'flach_hell': dict(mark=TIEFBLAU, title=TIEFBLAU, sub=TIEFBLAU, line=TIEFBLAU, bg=None),
    'flach_dunkel': dict(mark=AQUA_HELL, title=AQUA_HELL, sub=AQUA_HELL, line=AQUA_HELL, bg=NACHTBLAU),
    'verlauf': dict(mark='url(#g)', title='url(#g)', sub=WASSERBLAU, line=WASSERBLAU, bg=None),
}


def svg(w, h, body, title, bg=None, defs=''):
    rect = f'<rect width="{w}" height="{h}" rx="18" fill="{bg}"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
            f'<title>{title}</title>{defs}{rect}{body}</svg>\n')


def build():
    files = {}
    # 1 horizontal: mark + wordmark
    title_d, tw = text_path(SERIF, 'Osmonauts', 78, 0, 0)
    sub_text = 'OPENOSMOSIS CONTROLLER'
    sub_size = 78 / 2.4 * 0.62                          # cap height of Lato vs. x-height of the title, ~2.4x smaller
    pad, mark_s = 24, 1.32
    mw = 120 * mark_s
    tx = pad + mw + 26
    title_d, tw = text_path(SERIF, 'Osmonauts', 78, tx, 92)
    sub_d, sw_ = text_path(SANS, sub_text, sub_size, 0, 0, tracking=0.16)
    sub_x = tx + 3 + (tw - 3 - sw_) / 2 if sw_ < tw else tx + 3
    sub_d, sw_ = text_path(SANS, sub_text, sub_size, sub_x, 140, tracking=0.16)
    W = int(max(tx + tw, sub_x + sw_) + pad)
    H = int(120 * mark_s + 2 * pad - 8)
    for v, c in VERSIONS.items():
        defs = gradient_def('g', pad, pad + mw) if v == 'verlauf' else ''
        body = (mark_group(c['mark'], f'translate({pad},{pad - 6}) scale({mark_s})') +
                f'<path d="{title_d}" fill="{c["title"]}"/>' +
                f'<line x1="{tx + 3}" x2="{tx + tw}" y1="110" y2="110" stroke="{c["line"]}" stroke-width="1.6"/>' +
                f'<path d="{sub_d}" fill="{c["sub"]}"/>')
        if v == 'verlauf':   # gradient runs over the title height for the wordmark
            defs = (f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="{H - pad}" x2="0" y2="{pad}">'
                    f'<stop offset="0" stop-color="{WASSERBLAU}"/><stop offset="1" stop-color="{AQUA}"/></linearGradient></defs>')
        files[f'osmonauts_logo_{v}.svg'] = svg(W, H, body, 'Osmonauts – OpenOsmosis Controller', c['bg'], defs)
    # 2 mark alone (square) – avatar, favicon, README badge
    for v, c in VERSIONS.items():
        defs = gradient_def('g', 8, 120) if v == 'verlauf' else ''
        files[f'osmonauts_zeichen_{v}.svg'] = svg(128, 128, mark_group(c['mark'], 'translate(4,4)'), 'Osmonauts', c['bg'], defs)
    # 3 favicon: without reflection and wave, thicker strokes, on a gletscherweiss tile
    global SW
    SW = 7.5
    files['favicon.svg'] = svg(128, 128, mark_group(TIEFBLAU, 'translate(-4,6) scale(1.13)', simple=True), 'Osmonauts', GLETSCHER)
    SW = 4.2
    # 4 social card 1280 x 640 (link preview on WhatsApp, LinkedIn, Facebook, Signal, X; GitHub "Social preview")
    CW, CH = 1280, 640
    logo = files['osmonauts_logo_flach_hell.svg']
    inner = logo[logo.index('</title>') + 8:logo.rindex('</svg>')]
    lw = 960
    lh = lw * H / W
    lx, ly = (CW - lw) / 2, 150
    tag_d, tag_w = text_path(SANS_REGULAR, 'Freie Steuerung für DIY-Umkehrosmoseanlagen · Arduino & ESP32', 34, 0, 0)
    tag_d, _ = text_path(SANS_REGULAR, 'Freie Steuerung für DIY-Umkehrosmoseanlagen · Arduino & ESP32', 34, (CW - tag_w) / 2, ly + lh + 52)
    by_d, by_w = text_path(SANS, 'KAI MOMMSEN & ELIAS DÖRRE · MOMANUFAKTUR WASSERVEREDELUNG', 17, 0, 0, tracking=0.14)
    by_d, _ = text_path(SANS, 'KAI MOMMSEN & ELIAS DÖRRE · MOMANUFAKTUR WASSERVEREDELUNG', 17, (CW - by_w) / 2, CH - 52, tracking=0.14)
    wave = ' '.join(['M0,560'] + [f'q{20},{-14} {40},0 t40,0' for _ in range(16)])
    card = (f'<rect width="{CW}" height="{CH}" fill="{GLETSCHER}"/>'
            f'<svg x="{lx:.1f}" y="{ly}" width="{lw}" height="{lh:.1f}" viewBox="0 0 {W} {H}">{inner}</svg>'
            f'<path d="{tag_d}" fill="{NACHTBLAU}"/>'
            f'<path d="{wave}" fill="none" stroke="{WASSERBLAU}" stroke-width="3" stroke-linecap="round" opacity=".55"/>'
            f'<path d="{by_d}" fill="{TIEFBLAU}"/>')
    files['osmonauts_social.svg'] = svg(CW, CH, card, 'Osmonauts – OpenOsmosis Controller')
    for name, data in files.items():
        open(os.path.join(OUT, name), 'w', encoding='utf-8').write(data)
    try:                                   # PNG for link previews (social networks do not show SVG)
        import cairosvg
        cairosvg.svg2png(bytestring=files['osmonauts_social.svg'].encode(), write_to=os.path.join(OUT, 'osmonauts_social.png'))
        cairosvg.svg2png(bytestring=files['osmonauts_zeichen_flach_hell.svg'].encode(), write_to=os.path.join(OUT, 'osmonauts_zeichen_512.png'),
                         output_width=512, output_height=512, background_color='#FFFFFF')
        print('osmonauts_social.png\nosmonauts_zeichen_512.png')
    except ImportError:
        print('::warning::cairosvg missing - PNG files not rebuilt')
    print('\n'.join(sorted(files)))


build()
