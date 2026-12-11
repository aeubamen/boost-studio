// Make one image with an OpenRouter image model and print its real cost.
// node --env-file=.env.local tools/openrouter/image.mjs "<prompt>" --out file.png [--aspect 9:16] [--model google/gemini-nano-banana-2.1] [--ref style.png] [--budget 1.00 --ledger spend.json]
// --max-tokens (default 3000) caps the reservation OpenRouter holds per request: with a small pay-as-you-go balance an uncapped request is refused (402 in_flight_budget_exhausted).
// --ref attaches a style reference image (same look across a set). --ledger keeps a running total for a job;
// with --budget the call is refused before it starts when the ledger already reached the budget. The key is never printed.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
const a = process.argv.slice(2);
const opt = (n, d) => { const i = a.indexOf(`--${n}`); return i >= 0 ? a[i + 1] : d; };
const prompt = a[0];
const out = opt('out'), model = opt('model', 'google/gemini-nano-banana-2.1'), aspect = opt('aspect', '9:16');
const ref = opt('ref'), ledger = opt('ledger'), budget = Number(opt('budget', 'NaN'));
if (!prompt || prompt.startsWith('--') || !out) { console.error('usage: image.mjs "<prompt>" --out file.png [--aspect 9:16] [--model id] [--ref img] [--budget N --ledger f]'); process.exit(2); }
const key = process.env.OPENROUTER_API_KEY;
if (!key) { console.error('NO KEY: OPENROUTER_API_KEY missing'); process.exit(2); }
const led = ledger && existsSync(ledger) ? JSON.parse(readFileSync(ledger, 'utf8')) : { total: 0, items: [] };
if (Number.isFinite(budget) && led.total >= budget) { console.error(`BUDGET: $${led.total.toFixed(4)} already spent of $${budget.toFixed(2)}; not starting`); process.exit(3); }

const content = [{ type: 'text', text: prompt }];
if (ref) content.push({ type: 'image_url', image_url: { url: `data:image/png;base64,${readFileSync(ref).toString('base64')}` } });
const res = await fetch('https://openrouter.ai/api/v1/chat/completions', {
  method: 'POST',
  headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json', 'x-title': 'studio-image' },
  body: JSON.stringify({ model, messages: [{ role: 'user', content }], modalities: ['image', 'text'], max_tokens: Number(opt('max-tokens', '3000')), image_config: { aspect_ratio: aspect }, usage: { include: true } }),
});
const j = await res.json().catch(() => ({}));
if (!res.ok) { console.error(`HTTP ${res.status}: ${JSON.stringify(j).slice(0, 400)}`); process.exit(1); }
const img = j.choices?.[0]?.message?.images?.[0]?.image_url?.url;
const cost = Number(j.usage?.cost ?? 0);
led.total += cost; led.items.push({ out, model, cost, at: new Date().toISOString() });
if (ledger) writeFileSync(ledger, JSON.stringify(led, null, 1));
if (!img) { console.error(`NO IMAGE (cost $${cost.toFixed(4)}): ${String(j.choices?.[0]?.message?.content || '').slice(0, 300)}`); process.exit(1); }
writeFileSync(out, Buffer.from(img.split(',')[1], 'base64'));
console.log(`${out}  cost $${cost.toFixed(4)}  job total $${led.total.toFixed(4)}${Number.isFinite(budget) ? ` of $${budget.toFixed(2)}` : ''}`);
