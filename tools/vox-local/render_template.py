#!/usr/bin/env python3
"""Local-mode Vox-style render for the Ayoub 'behind the reel' remake.
AI made only the still pieces (img/cut/*.png); all motion, text and timing are drawn here and piped to ffmpeg.
Run: ~/tools/vox-venv/bin/python render.py [--only-frame N] [--preview]
Kurdish text: Pillow with Raqm (HarfBuzz + FriBidi), direction='rtl', the real font file, NO arabic_reshaper/get_display (those emit presentation forms the brand font lacks, and mirror the text if combined).
Kurdish copy is a DRAFT, needs native review.
"""
import math, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = __import__('pathlib').Path(__file__).parent
W, H, FPS = 1080, 1920, 30
DUR = 25.0
MINT = (140, 255, 140)
INK = (10, 10, 10)
PAPER = (240, 233, 214)
FONT = str(HERE / 'fonts' / 'Zain-Bold.ttf')   # Ayoub brand font (Zain 700); Latin words use Kanit
LATIN = str(HERE / 'fonts' / 'Kanit-Bold.ttf')

# voice segment starts/ends (seconds), from the one-take pause map
SEG = [(0.0, 2.73), (3.15, 6.07), (6.69, 9.28), (9.77, 11.44), (11.86, 14.86), (15.41, 17.73), (18.07, 19.77), (20.19, 22.45)]

def ease_out(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 4
def ease_io(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def back(t, k=1.9):
    t = max(0, min(1, t)) - 1
    return 1 + (k + 1) * t ** 3 + k * t ** 2
def rs(s): return s

_font = {}
def font(sz):
    if sz not in _font: _font[sz] = ImageFont.truetype(FONT, sz)
    return _font[sz]

def load(name, size):
    im = Image.open(HERE / 'img' / 'cut' / f'{name}.png').convert('RGBA')
    bb = im.getchannel('A').getbbox(); im = im.crop(bb)
    r = size / max(im.size)
    return im.resize((max(1, round(im.width * r)), max(1, round(im.height * r))), Image.LANCZOS)

PIECES = {
    'laptop': load('laptop', 760), 'camera': load('camera', 520), 'clapper': load('clapper', 470),
    'gift': load('gift', 560), 'script': load('script', 640), 'mic': load('mic', 640),
    'film': load('film', 700), 'scissors': load('scissors', 760),
}

def bg_plate():
    rng = np.random.default_rng(7)
    base = np.full((H, W, 3), 14, np.float32)
    noise = rng.normal(0, 5, (H, W, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
    img = np.clip((base + noise) * vig[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(img, 'RGB')
    d = ImageDraw.Draw(im)
    # faint halftone dots, bottom-left and top-right
    for cx, cy in ((120, 1640), (980, 300)):
        for i in range(14):
            for j in range(14):
                r = max(0.5, 5 - 0.35 * math.hypot(i - 7, j - 7))
                x, y = cx + (i - 7) * 22, cy + (j - 7) * 22
                d.ellipse((x - r, y - r, x + r, y + r), fill=(34, 34, 32))
    return im.convert('RGBA')
_bg = Image.open(HERE / 'img' / 'bg.png').convert('RGB')
_r = max(W / _bg.width, H / _bg.height)
_bg = _bg.resize((round(_bg.width * _r), round(_bg.height * _r)), Image.LANCZOS)
_l, _t = (_bg.width - W) // 2, (_bg.height - H) // 2
BG = _bg.crop((_l, _t, _l + W, _t + H)).convert('RGBA')   # AI paper plate (OpenRouter), replaces the drawn one


def paste(canvas, piece, cx, cy, scale=1.0, rot=0.0, alpha=1.0, shadow=True):
    im = piece
    if scale != 1.0: im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BILINEAR)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = im.getchannel('A').point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    x, y = round(cx - im.width / 2), round(cy - im.height / 2)
    if shadow and alpha > 0.3:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda v: int(v * 0.35 * alpha)))
        sh = sh.filter(ImageFilter.GaussianBlur(20))
        canvas.alpha_composite(sh, (x + 6, y + 10)) if 0 <= x + 10 < W and 0 <= y + 18 < H else None
    canvas.alpha_composite(im, (x, y)) if (-im.width < x < W and -im.height < y < H) and x >= 0 and y >= 0 else canvas.paste(im, (x, y), im)

def drift(t, a=1.0, ph=0.0):
    return math.sin(t * 1.7 + ph) * 7 * a, math.cos(t * 1.3 + ph) * 6 * a, math.sin(t * 1.1 + ph) * 1.6 * a

def marker(draw, p0, p1, prog, w=34):
    """one mint marker stroke drawn from p0 to p1 up to prog (0..1), slightly wobbly"""
    prog = max(0, min(1, prog))
    if prog <= 0: return
    n = 14
    pts = []
    for i in range(int(n * prog) + 1):
        u = min(prog, i / n); wob = math.sin(u * 9) * 5
        pts.append((p0[0] + (p1[0] - p0[0]) * u + wob, p0[1] + (p1[1] - p0[1]) * u - wob))
    if len(pts) > 1:
        draw.line(pts, fill=MINT + (255,), width=w, joint='curve')
        for p in (pts[0], pts[-1]): draw.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=MINT + (255,))

def cross(draw, cx, cy, size, prog):
    marker(draw, (cx - size, cy - size), (cx + size, cy + size), prog * 2)
    marker(draw, (cx + size, cy - size), (cx - size, cy + size), prog * 2 - 1)

def check(draw, cx, cy, s, prog, w=40):
    marker(draw, (cx - s, cy), (cx - s * 0.3, cy + s * 0.7), prog * 2, w)
    marker(draw, (cx - s * 0.3, cy + s * 0.7), (cx + s, cy - s * 0.8), prog * 2 - 1, w)

import re
_lat = {}
def latin_font(sz):
    if sz not in _lat: _lat[sz] = ImageFont.truetype(LATIN, sz)
    return _lat[sz]

def run_image(text, size, color):
    """one line, logical order RTL; Latin words (GitHub) drawn with Kanit, Kurdish with Zain; first run sits at the right"""
    parts = [(m, bool(re.match(r'[A-Za-z]', m))) for m in re.findall(r'[A-Za-z][A-Za-z0-9]*|[^A-Za-z]+', text)]
    items = []
    for m, lat in parts:
        m2 = m if lat else m
        if not m2.strip(): items.append((None, round(size * 0.28))); continue
        f = latin_font(int(size * 0.86)) if lat else font(size)
        wdt = f.getlength(m2, direction=None if lat else 'rtl')
        items.append(((m2, f, lat), wdt))
    total = sum(w for _, w in items)
    img = Image.new('RGBA', (round(total) + 8, size + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    x = img.width - 4
    for it, w in items:
        if it:
            m2, f, lat = it
            d.text((x, img.height / 2), m2, font=f, fill=color + (255,), anchor='rm' if not lat else 'rm',
                   **({} if lat else dict(direction='rtl', language='ckb')))
        x -= w
    return img

def label(canvas, text, cy, size=84, t_in=0.0, t=0.0, color=PAPER, mint_words=None, t_out=1e9):
    """paper strip with Kurdish text (up to 2 lines), pops in with overshoot; RTL"""
    k = back((t - t_in) / 0.28) * (1 - ease_io((t - t_out) / 0.25))
    if t < t_in or k <= 0.02: return
    size = max(size, 96)
    def width(tx): return run_image(tx, size, color).width
    lines = [text]
    if width(text) > 880:
        words = text.split(' ')
        best = None
        for i in range(1, len(words)):
            l1, l2 = ' '.join(words[:i]), ' '.join(words[i:])
            m = max(width(l1), width(l2))
            if best is None or m < best[0]: best = (m, l1, l2)
        lines = [best[1], best[2]]
    imgs = [run_image(l, size, color) for l in lines]
    while max(i.width for i in imgs) > 900 and size > 52:
        size -= 6; imgs = [run_image(l, size, color) for l in lines]
    pad = 44; lh = size + 26
    sw = max(i.width for i in imgs) + pad * 2; sh = lh * len(imgs) + 50
    strip = Image.new('RGBA', (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(strip)
    d.rounded_rectangle((0, 0, sw - 1, sh - 1), radius=16, fill=(18, 18, 16, 238), outline=PAPER + (255,), width=4)
    for n, im in enumerate(imgs):
        strip.alpha_composite(im, (round((sw - im.width) / 2), 25 + n * lh - 4))
    paste(canvas, strip, W / 2, cy, scale=k, rot=-1.2 * (1 - ease_out((t - t_in) / 0.4)), shadow=True)

def stroke_arcs(draw, cx, cy, t, n=3):
    for i in range(n):
        ph = (t * 1.8 + i * 0.33) % 1.0
        r = 120 + ph * 330
        a = int(255 * (1 - ph))
        draw.arc((cx - r, cy - r, cx + r, cy + r), -40, 40, fill=MINT + (a,), width=14)
        draw.arc((cx - r, cy - r, cx + r, cy + r), 140, 220, fill=MINT + (a,), width=14)

def number_card(canvas, n, cx, cy, t0, t, size=190, t_out=1e9):
    k = back((t - t0) / 0.3) * (1 - ease_io((t - t_out) / 0.25))
    if t < t0 or k <= 0.02: return
    c = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=18, fill=PAPER + (255,), outline=(255, 255, 255, 255), width=5)
    d.text((size / 2, size / 2 + 6), rs(n), font=font(int(size * 0.62)), fill=INK + (255,), anchor='mm', direction='rtl', language='ckb')
    paste(canvas, c, cx, cy, scale=k, rot=(-4 if int(cx) % 2 else 3) * k)

def scene_in(t, t0, d=0.35):
    return ease_out((t - t0) / d)

def flood(canvas, t, t0, dur=0.7):
    """ALERT WASH: whole frame floods mint once, then recedes"""
    u = (t - t0) / dur
    if u < 0 or u > 1: return
    a = int(255 * (math.sin(u * math.pi) ** 0.8) * 0.88)
    over = Image.new('RGBA', (W, H), MINT + (a,)); canvas.alpha_composite(over)

_rg = np.random.default_rng(3)
GRAIN = [(_rg.normal(0, 6, (H, W, 1))).astype(np.int16) for _ in range(6)]

# ---------------- world layout: stickers stay still, the camera travels over the paper ----------------
ARR = [0.0, 2.84, 6.35, 10.0, 12.75, 16.6, 19.82, 22.4]          # camera arrival times (speech start of each beat)
STOPS = [(0, 0), (1000, -900), (1900, -100), (1700, 1000), (700, 1700), (-600, 1300), (-900, 200), (0, 0)]
MOVE = 0.75   # camera travel time before each arrival
CX0, CY0 = W / 2, H / 2

def cam_at(t):
    for i in range(1, len(ARR)):
        t0, t1 = ARR[i] - MOVE, ARR[i]
        if t < t0: return STOPS[i - 1], 0.0
        if t <= t1:
            u = (t - t0) / MOVE; e = u * u * (3 - 2 * u)
            (x0, y0), (x1, y1) = STOPS[i - 1], STOPS[i]
            return (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e), math.sin(u * math.pi)
    return STOPS[-1], 0.0

def label_out(i):   # label of stop i leaves when the camera starts to leave
    return ARR[i + 1] - MOVE - 0.05

# mirrored paper mosaic so the plate can travel anywhere without seams
_tile = BG.convert('RGB').crop((110, 190, 970, 1730)).resize((W, H), Image.LANCZOS)   # inner part: no cut-off scraps at tile seams
MOS_X0, MOS_Y0 = -1080, -1920
MOS = Image.new('RGB', (W * 3, H * 3))
for _i in range(3):
    for _j in range(3):
        _t = _tile
        if _i % 2 == 1: _t = _t.transpose(Image.FLIP_LEFT_RIGHT)
        if _j % 2 == 1: _t = _t.transpose(Image.FLIP_TOP_BOTTOM)
        MOS.paste(_t, (_i * W, _j * H))
MOS = MOS.convert('RGBA')

def frame(t):
    (cx, cy), mv = cam_at(t)
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0))   # still stickers, drawn at world - camera
    ui = Image.new('RGBA', (W, H), (0, 0, 0, 0))  # text + wash, screen space
    shx, shy = 5 * mv * math.sin(t * 23), 4 * mv * math.sin(t * 19 + 1)
    ox, oy = CX0 - cx + shx, CY0 - cy + shy
    def at(stop, sx, sy):      # screen layout position sx,sy inside stop -> current screen position
        wx, wy = STOPS[stop]
        return wx + (sx - CX0) + ox, wy + (sy - CY0) + oy
    def put(name, stop, sx, sy, rot):
        x, y = at(stop, sx, sy)
        if -700 < x < W + 700 and -700 < y < H + 700:
            paste(c, PIECES[name], x, y, 1.0, rot)
    d = ImageDraw.Draw(c)
    # stop 0: hook (also the end)
    put('laptop', 0, 540, 1180, 0); put('camera', 0, 330, 900, -7); put('clapper', 0, 760, 940, 6)
    x1, y1 = at(0, 330, 900); x2, y2 = at(0, 760, 940)
    cross(d, x1, y1, 150, 1.0); cross(d, x2, y2, 140, 1.0)
    # stop 1: gift + four numbered cards
    put('gift', 1, 540, 1270, -3)
    for i, n in enumerate('١٢٣٤'):
        x, y = at(1, 205 + i * 223, 800)
        number_card(c, n, x, y, ARR[1] + 0.1 + i * 0.35, t, 190, t_out=1e9)
    # stop 2: script + checks
    put('script', 2, 540, 1070, -4)
    for i in range(3):
        x, y = at(2, 300, 900 + i * 135); check(d, x, y, 36, (t - (ARR[2] + 0.5 + i * 0.5)) / 0.4)
    # stop 3: mic + sound arcs
    put('mic', 3, 540, 1150, 0)
    x, y = at(3, 540, 1000)
    if abs(x - 540) < 700: stroke_arcs(d, x, y, t)
    # stop 4: film, stop 5: scissors
    put('film', 4, 540, 1110, 0); put('scissors', 5, 540, 1130, 4)
    # stop 6: payoff laptop + big check
    put('laptop', 6, 540, 1200, 0)
    x, y = at(6, 540, 960); check(d, x, y, 190, (t - (ARR[6] + 0.35)) / 0.5, w=64)
    # ---- labels (screen space, pop in when the camera lands, out when it leaves)
    label(ui, 'ئەم ڕیلە بێ کامێرا و بێ ئێدیتەر دروست کراوە', 420, 110, -0.5, t, t_out=label_out(0))
    label(ui, 'چوار هەنگاو، بەخۆڕایی لە GitHub', 400, 110, ARR[1] + 0.05, t, t_out=label_out(1))
    label(ui, '١ سکریپت و پشکنین', 420, 110, ARR[2] + 0.05, t, t_out=label_out(2))
    label(ui, '٢ دەنگ دروست دەکرێت', 420, 110, ARR[3] + 0.05, t, t_out=label_out(3))
    label(ui, '٣ کلۆد بە کۆد وێنەی جووڵاو دروست دەکات', 420, 110, ARR[4] + 0.05, t, t_out=label_out(4))
    label(ui, '٤ بڕین و ڕەنگ بە کۆد', 420, 110, ARR[5] + 0.05, t, t_out=label_out(5))
    label(ui, 'پشکنین دەکرێت و ئامادەیە', 420, 110, ARR[6] + 0.05, t, t_out=label_out(6))
    flood(ui, t, ARR[6] + 1.6, 0.7)
    label(ui, 'ئەم ڕیلە بێ کامێرا و بێ ئێدیتەر دروست کراوە', 420, 110, ARR[7] + 0.05, t)
    label(ui, 'لە کۆمێنت بنووسە Claude و لینکەکەت بۆ دەنێرم', 1620, 96, ARR[7] + 0.35, t, color=MINT)
    # ---- parallax: the paper moves slower than the stickers
    bx, by = cx * 0.6 - CX0 - MOS_X0, cy * 0.6 - CY0 - MOS_Y0
    out = MOS.crop((round(bx), round(by), round(bx) + W, round(by) + H))
    out.alpha_composite(c); out.alpha_composite(ui)
    g = GRAIN[int(t * FPS) % len(GRAIN)]
    arr = np.asarray(out.convert('RGB'), dtype=np.int16) + g
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')

def main():
    if '--only-frame' in sys.argv:
        t = float(sys.argv[sys.argv.index('--only-frame') + 1]); frame(t).save(HERE / f'frame_{t:.2f}.png'); return
    out = HERE / 'out' / 'silent.mp4'; out.parent.mkdir(exist_ok=True)
    n = round(DUR * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print('wrote', out)

if __name__ == '__main__':
    main()
