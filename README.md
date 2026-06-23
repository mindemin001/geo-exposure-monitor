# GEO Exposure Monitor

A small, dependency-free toolkit to answer the only question that matters in
**GEO (Generative Engine Optimization):**

> When an AI assistant answers a category question — *"which brands of X are good?"* —
> does it **mention your brand**, **absorb your framing**, and **cite your URLs**?

It queries web-search-enabled LLMs on a schedule, scores each answer for your brands /
competitors / framing / URLs, writes a 1-screen report + a multi-day trend, and pushes
a heartbeat to Feishu / WeCom / WeChat.

> **Why not just track search-engine indexing?** Because indexing isn't the goal —
> being *surfaced by the AI* is. "Guaranteed-inclusion" media get indexed by definition;
> that tells you nothing about whether the model recommends you. This kit measures the
> end metric (AI exposure), not a proxy.

---

## What's in the box

```
geo-monitor-kit/
├─ scripts/
│   ├─ exposure.py          # core: ask the models, score the answers -> summary.csv/json
│   ├─ efficacy_report.py   # latest snapshot -> EXPOSURE_LATEST.md + append trend row
│   ├─ notify.py            # push to Feishu / WeCom(企业微信) / ServerChan(WeChat)
│   └─ daily_run.py         # one-command: quick exposure -> report -> heartbeat (cron this)
├─ config/
│   ├─ targets.example.json     # WHAT to measure: your brands, competitors, questions, URLs
│   ├─ platforms.example.json   # WHICH models to query (endpoints + env-var names)
│   └─ notify_config.example.json
├─ scheduled-tasks/
│   └─ schedule-examples.md  # cron / Task Scheduler / Claude scheduled-task snippets
└─ output/                   # generated (git-ignored): exposure_*/, EXPOSURE_LATEST.md, trend.csv
```

## L2 vs L3 (the core idea)

- **L2** = model **with web search on**. Real signal: once your content is indexed, the
  model can find and cite you here.
- **L3** = same model **without web search**. Baseline/control.
- The **L2 − L3 gap** ≈ what your published content is contributing.

## Setup (5 min, Python 3.8+, no pip installs — stdlib only)

1. **Copy the configs** and fill them in:
   ```
   cp config/targets.example.json   config/targets.json
   cp config/platforms.example.json config/platforms.json
   cp config/notify_config.example.json config/notify_config.json
   ```
   - `targets.json` — your `brands`, `competitors`, `questions` (category-intent prompts),
     and `our_urls` (pages you published; a hit = the AI cited you).
   - `platforms.json` — set your real model endpoint IDs. Keys are **NOT** here.
   - `notify_config.json` — paste your webhook(s); leave blank to skip a channel.

2. **Export your API keys as environment variables** (names must match `env` in platforms.json):
   ```
   export DASHSCOPE_API_KEY=...   # Aliyun Tongyi/Qwen
   export ARK_API_KEY=...         # Volcano Ark (Doubao / DeepSeek-hosted)
   ```
   Keys live only in your shell/secret store — never in the repo (`.gitignore` enforces this).

3. **Run it:**
   ```
   python scripts/exposure.py --quick   # ~fast, L2 only, first N questions, 1 repeat
   python scripts/efficacy_report.py    # builds output/EXPOSURE_LATEST.md + trend row
   # or just:
   python scripts/daily_run.py          # all of the above + a heartbeat push
   ```

4. **Schedule** `daily_run.py` daily (see `scheduled-tasks/schedule-examples.md`).

## How to read the output

- `output/EXPOSURE_LATEST.md` — per-platform exposure of your primary brand (with up/down
  vs last run), all-brands × L2 table, and **our-URL citation rate** (the hardest signal).
- `output/exposure_trend.csv` — one row per run. **Read the multi-day trend, not single days**
  (single-round n is small and noisy — one or two hits swing the percentage).

## Safety / anti-ban (built in)

- **Official APIs only.** Never scrape a chat website — that gets accounts banned.
- Gentle pacing: low concurrency (`max_workers`), a small sleep before each call, and
  exponential back-off on HTTP 429.
- A platform reading **0%** can be a *true 0* or *no data* (e.g. an expired key returning
  errors). The report flags this — verify the key before trusting a 0.

## Lessons baked in (so you don't relearn them the hard way)

1. The metric is **AI exposure**, not search indexing.
2. This is a **days-level** signal — schedule daily, don't poll every few minutes.
3. Watch the **trend**, not single noisy days.
4. Keep keys/webhooks out of git (`.gitignore` covers `config/*.json` except `*.example.json`).

## Extending it

`notify.py` + a scheduled task is a generic "check something daily and alert me" pattern.
For example, a companion task can watch your content-publishing pipeline (did N pieces go
out today? is any account stalled >30h?) and alert on the same channels — same idea, different check.
