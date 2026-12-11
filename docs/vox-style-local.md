# Vox style, local mode (our saved recipe)

Made and approved on the Ayoub test reel (a test reel, 2026-12-11). Cost about about $0.45 (AI stickers only); voice, cutouts, motion, text and mix are free and local.

## Pipeline
1. Script: hooks.md + frames.md, gate it (`tools/retention/gate.mjs script`). One-take voice (`tools/voiceover/run.mjs`, charon). Measure pauses with `ffmpeg silencedetect` and write a line-to-time map.
2. Look: make 3 style options, owner picks one, then use the pick as `--ref` for every other picture so the set matches. Style A used: near-black paper, off-white newsprint cutouts, halftone, rough white keyline, ONE accent (mint #8cff8c).
3. Pictures: `tools/openrouter/image.mjs ... --ref style.png --budget 1.00 --ledger spend.json` (1:1 white background single objects + one 9:16 empty paper plate). Nano Banana 2.1, ~$0.038 each. Needs $1 balance on OpenRouter; `--max-tokens` keeps the hold small.
4. Cutouts: `rembg i in.png out.png` (uv tool, python 3.12, rembg[cpu,cli]).
5. Render: `tools/vox-local/render_template.py` (Pillow frames piped to ffmpeg). Run it with `~/tools/vox-venv/bin/python` (Pillow with Raqm). Edit the scene times to the voice map.
6. Mix: `tools/vox-local/mix_template.sh` (voice to -16 LUFS, soft whooshes, one low thud at the wash).
7. Checks: `tools/render-check/check.mjs`, `tools/retention/gate.mjs render`.

## Style rules
- ONE continuous shot, no cuts. (v5, preferred) Stickers sit STILL on a big paper world; the camera travels over the paper from sticker to sticker (0.75 s ease in-out, arriving as the voice starts that beat), paper moves at 0.6x for parallax, tiny shake only while moving, route returns to the start so the end matches the first frame. Text pops in when the camera lands and out when it leaves. (v4, older) Every sticker pops IN (scale 0 to 1 with ~10-15% overshoot, 0.38 s, small tilt) and pops OUT (shrinks, tilts, rises 0.3 s). One new sticker or text every 2-3 s.
- Persistent paper background. Parallax camera: sticker layer pushes in more (1.07x) than the paper (1.025x), plus a tiny shake; zoom returns to 1.0 at the end so last frame = first frame (loop).
- Soft shadow under stickers (offset ~6/10 px, blur 20, ~35%). Film grain every frame.
- Text on a dark strip with paper outline, pops in with overshoot, out with the sticker. Two lines max, wraps by words.
- One accent colour only, used for hand-drawn marks (X, checks, sound arcs), the CTA text, and ONE full-frame wash at the payoff.
- Hook composition is fully built at frame 0 and returns at the end with the CTA.

## Kurdish text (important)
- Use Pillow with Raqm: `draw.text(..., direction='rtl', language='ckb')` and the real font file. Do NOT use arabic_reshaper or python-bidi with the brand fonts (empty boxes or mirrored text).
- Brand font: Ayoub = Zain 700 (convert the woff2 to ttf with fontTools, keep it in fonts/) and Kanit for Latin words. Other brands: use their own fonts.
- No « » guillemets (not in Zain). Latin words (GitHub, Claude) are drawn with Kanit.
- Kurdish copy is a draft until a native speaker reviews it.

## Lessons
- Old G4 gate passed a 10 s static shot; keep the picture moving. A one-shot reel reads "0 hard cuts" in the checker; that is expected.
- Real Vox Shorts cut every 0.8-1.5 s; ours is slower by design (one shot). Add secondary pop-ins if retention needs more motion.
- Keep the final CTA as comment-keyword ("comment Claude"), not a link in the video.
