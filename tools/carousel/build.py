#!/usr/bin/env python3
"""Build an Instagram carousel (1080x1350 PNG slides) from a small JSON file with headless Chrome.
usage: python3 tools/carousel/build.py carousel.json [--out dir]
carousel.json:
{
  "brand": {"bg": "#0a0a0c", "text": "#f5f3ef", "accent": "#ff5a36", "font_regular": "fonts/Font-Regular.ttf", "font_bold": "fonts/Font-Bold.ttf", "dir": "rtl", "handle": "@handle"},
  "cover_size": 150,
  "slides": [
    {"kind": "cover", "title": "Title with <em>accent</em>", "text": "one line promise"},
    {"kind": "stake", "title": "why it matters", "text": "..."},
    {"kind": "step",  "label": "Step 1", "title": "...", "text": "..."},
    {"kind": "recap", "title": "Recap", "items": ["one", "two", "three"]},
    {"kind": "cta",   "title": "Save it", "text": "for next time"}
  ]
}
Rules: 5 to 10 slides, one idea per slide, <em> marks the one accent phrase per slide. Fonts must be local files (the page is rendered offline).
Needs Google Chrome (set CHROME=/path if not in the default place). Pillow is optional (for the contact sheet).
"""
import json, os, subprocess, sys, pathlib
args = [a for a in sys.argv[1:] if not a.startswith('--')]
if not args: sys.exit(__doc__)
spec_path = pathlib.Path(args[0]).resolve()
spec = json.loads(spec_path.read_text(encoding='utf8'))
out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else spec_path.parent / 'carousel-out').resolve()
(out / 'html').mkdir(parents=True, exist_ok=True)
b = spec['brand']; base = spec_path.parent
def font_url(k): return (base / b[k]).resolve().as_uri() if b.get(k) else ''
css = f"""
@font-face{{font-family:B;font-weight:400;src:url({font_url('font_regular')})}}
@font-face{{font-family:B;font-weight:700;src:url({font_url('font_bold')})}}
@font-face{{font-family:B;font-weight:900;src:url({font_url('font_bold')})}}
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:{b['bg']};color:{b['text']};font-family:B,sans-serif;direction:{b.get('dir','rtl')};position:relative;overflow:hidden}}
.in{{position:absolute;inset:140px 120px 190px 120px;display:flex;flex-direction:column;justify-content:center;gap:48px}}
h1{{font-size:{spec.get('cover_size',150)}px;line-height:1.3;font-weight:900}}h2{{font-size:84px;line-height:1.35;font-weight:900}}
p{{font-size:50px;line-height:1.55}}
em{{font-style:normal;color:{b['accent']};font-weight:700}}
small{{display:block;font-size:44px;color:{b['accent']};font-weight:700;margin-bottom:28px}}
.cover p{{font-size:76px;color:{b['accent']};font-weight:700}}
.stake h2{{font-size:104px}}.stake p{{font-size:64px;font-weight:700}}
ol{{padding-inline-start:40px;font-size:54px;line-height:1.4;display:flex;flex-direction:column;gap:34px;font-weight:700}}
.bar{{position:absolute;top:0;left:0;width:100%;height:14px;background:{b['accent']}}}
.ft{{position:absolute;bottom:70px;left:120px;right:120px;display:flex;justify-content:space-between;font-size:36px;color:{b['text']}99;direction:ltr;font-family:sans-serif}}
"""
chrome = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
slides = spec['slides']; n = len(slides)
assert 2 <= n <= 10, 'a carousel has 2 to 10 slides (5 to 10 recommended)'
for i, s in enumerate(slides, 1):
    k = s['kind']
    if k == 'recap': body = f"<h2>{s['title']}</h2><ol>" + ''.join(f'<li>{x}</li>' for x in s['items']) + '</ol>'
    elif k == 'step': body = f"<small>{s['label']}</small><h2>{s['title']}</h2><p>{s['text']}</p>"
    elif k in ('cover', 'cta'): body = f"<h1>{s['title']}</h1><p>{s.get('text','')}</p>"
    else: body = f"<h2>{s['title']}</h2><p>{s.get('text','')}</p>"
    foot = f"<div class='ft'><span>{b.get('handle','')}</span><span>{i}/{n}</span></div>" if k != 'cover' else ''
    html = out / 'html' / f's{i}.html'
    html.write_text(f'<!doctype html><meta charset=utf-8><style>{css}</style><body class="{k}"><div class="bar"></div><div class="in">{body}</div>{foot}</body>', encoding='utf8')
    png = out / f's{i}.png'
    subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1080,1350', f'--screenshot={png}', html.as_uri()], capture_output=True, check=True)
print(f'{n} slides -> {out}')
try:
    from PIL import Image
    ims = [Image.open(out / f's{i}.png').resize((540, 675)) for i in range(1, n + 1)]
    rows = (n + 3) // 4; sheet = Image.new('RGB', (2160, 675 * rows))
    for i, im in enumerate(ims): sheet.paste(im, ((i % 4) * 540, (i // 4) * 675))
    sheet.save(out / 'preview.jpg', quality=85); print('preview:', out / 'preview.jpg')
except ImportError:
    pass
