---
name: studio-carousel
description: Build an Instagram carousel for a brand (1080x1350 slides, Sorani/Arabic right to left): cover that earns the swipe, one idea per slide, recap, save-it ending. Use for "carousel", "slides", "swipe post", or any list-shaped or step-shaped idea.
---

# studio-carousel

A carousel is the format people save. Build it like a short story: hook cover, why it matters, steps, recap, one ask.

## Steps
1. **Read the brand** (`brands/<brand>/brand.json`, `voice.md`): colours, font, forbidden claims. No font file means ask for one; never fall back to a font that cannot draw Kurdish.
2. **Plan 6 to 9 slides** (max 10):
   - `cover`: the hook in 5 to 9 words, promise below it ("4 steps before you ...").
   - `stake`: why it matters, in one sentence.
   - `step` x 3 to 5: label (Step 1), a 2 to 4 word title, one sentence. One idea per slide.
   - `recap`: the steps as a short list (this slide gets saved).
   - `cta`: one ask only: "save it" or "send it to someone who needs it". No link in the image.
3. **Write the copy in the brand's language.** Mark one accent phrase per slide with `<em>`. Keep every slide readable in 2 seconds: max about 14 words. Numbers and Latin words (IMEI, GitHub) stay in Latin letters.
4. **Spell-check** Sorani with the corrector step (`tools/rastnus`) if installed; Kurdish copy is a draft until a native speaker approves it.
5. **Build**: `python3 tools/carousel/build.py carousel.json` (JSON format in the script header). It renders 1080x1350 PNGs with headless Chrome and a `preview.jpg` contact sheet. Look at the preview: no text outside the frame, accent used once per slide, same layout on every slide.
6. **Caption** with `studio-caption`. First line (before "... more") repeats the cover promise.
7. **Publish** with `studio-publish` as type `carousel`: the publisher needs 2 to 10 public https image URLs, no cover image. Nothing posts without the owner's yes on the exact preview.

## Rules
- Facts only: no invented numbers or claims; sales and marketing claims follow the brand's `forbidden` list.
- Never rebuild a slide without saying what changed.
- Keep the source (`carousel.json`) next to the PNGs so a slide can be fixed later.
