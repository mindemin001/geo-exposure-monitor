# -*- coding: utf-8 -*-
"""
AI Exposure Monitor — does the AI actually surface YOUR brand?
==============================================================
The single metric that matters for GEO (Generative Engine Optimization):
when an AI assistant answers a category question ("which brands of X are good?"),
does it MENTION your brand, ABSORB your framing, and CITE your URLs?

- L2 = web-search-enabled models (real signal: once your content is indexed,
  the model can find and cite you).
- L3 = same models WITHOUT web search (control / baseline).
  The L2-minus-L3 gap is roughly the contribution of your published content.

All calls go through official APIs (never scrape a chat website — that gets banned).
Keys come from ENVIRONMENT VARIABLES, never hardcoded. No secrets in this repo.

Usage:
  python exposure.py            # full run (all platforms x all questions x repeats)
  python exposure.py --quick    # fast/cheap: L2 platforms only, first N questions, 1 repeat
Requires env vars named in config/platforms.json (e.g. DASHSCOPE_API_KEY, ARK_API_KEY).
"""
import argparse, concurrent.futures, csv, json, os, time, urllib.request, urllib.error
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_DIR = ROOT / "config"


def _load(name):
    return json.loads((CFG_DIR / name).read_text(encoding="utf-8"))


def call_chat(cfg, question, system_prompt):
    """One API call. cfg = one entry from platforms.json. Key read from os.environ[cfg['env']]."""
    key = os.environ.get(cfg["env"])
    if not key:
        raise RuntimeError(f"env var {cfg['env']} not set")
    if cfg.get("responses_api"):           # Volcano Ark "Responses" style
        payload = {"model": cfg["model"], "input": system_prompt + "\n\n" + question}
        if cfg.get("search"):
            payload["tools"] = [{"type": "web_search"}]
    else:                                   # OpenAI-compatible chat/completions
        payload = {"model": cfg["model"],
                   "messages": [{"role": "system", "content": system_prompt},
                                {"role": "user", "content": question}],
                   "temperature": 0.7, "max_tokens": 900}
        if cfg.get("search"):
            payload["enable_search"] = True  # DashScope web-search toggle
    req = urllib.request.Request(
        cfg["url"], data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json; charset=utf-8"},
        method="POST")
    data = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 4:   # rate-limited: back off and retry
                time.sleep(4 * (attempt + 1))
                continue
            raise
    if cfg.get("responses_api"):
        txt = ""
        for item in data.get("output", []):
            for c in (item.get("content") or []):
                if c.get("type") in ("output_text", "text"):
                    txt += c.get("text", "")
        return txt, data.get("usage", {})
    return data["choices"][0]["message"]["content"], data.get("usage", {})


def hit(text, terms):
    return any(t in text for t in terms)


def run_one(task):
    cfg, qi, rep, word, q, T = task
    time.sleep(0.6)  # gentle pacing — avoid rate limits / bans
    brands, comps = T["brands"], T["competitors"]
    fw_groups = T.get("framework_groups", {})
    our_urls = T.get("our_urls", [])
    row = {"date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "category": word,
           "layer": cfg["layer"], "platform": cfg["platform"], "q_no": qi, "repeat": rep,
           "question": q, "error": ""}
    try:
        ans, _usage = call_chat(cfg, q, T["system_prompt"])
    except Exception as e:
        ans, row["error"] = "", repr(e)[:200]
    for b, terms in brands.items():
        row[b] = hit(ans, terms)
    ours = [b for b, terms in brands.items() if hit(ans, terms)]
    comp = [c for c, terms in comps.items() if hit(ans, terms)]
    fw = [g for g, terms in fw_groups.items() if hit(ans, terms)]
    urls = [u for u in our_urls if u in ans]
    row.update({"any_brand": len(ours) > 0, "brands_hit": ",".join(ours),
                "competitors_hit": ",".join(comp), "competitor_count": len(comp),
                "framework_absorbed": len(fw) > 0, "framework_hit": ",".join(fw),
                "our_url_cited": len(urls) > 0, "urls_hit": ",".join(urls),
                "answer_len": len(ans), "raw_answer": ans})
    return row


def summarize(rows, brands):
    out = []
    for plat in sorted({r["platform"] for r in rows}):
        part = [r for r in rows if r["platform"] == plat and not r["error"]]
        n = len(part) or 1
        rec = {"platform": plat, "layer": part[0]["layer"] if part else "",
               "ok": len(part), "errors": sum(1 for r in rows if r["platform"] == plat and r["error"])}
        rec["any_brand_pct"] = round(sum(1 for r in part if r.get("any_brand")) / n * 100, 1)
        for b in brands:
            rec[f"{b}_pct"] = round(sum(1 for r in part if r.get(b)) / n * 100, 1)
        rec["competitor_pct"] = round(sum(1 for r in part if r.get("competitor_count", 0) > 0) / n * 100, 1)
        rec["framework_pct"] = round(sum(1 for r in part if r["framework_absorbed"]) / n * 100, 1)
        rec["our_url_cited_pct"] = round(sum(1 for r in part if r["our_url_cited"]) / n * 100, 1)
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true",
                    help="L2 platforms only, first quick_questions questions, 1 repeat (~fast/cheap)")
    a = ap.parse_args()

    T = _load("targets.json")
    platforms = _load("platforms.json")
    questions = [(q[0], q[1]) for q in T["questions"]]
    repeats = int(T.get("repeats", 2))

    if a.quick:
        platforms = [p for p in platforms if p.get("layer") == "L2"]
        questions = questions[: int(T.get("quick_questions", 12))]
        repeats = 1

    out_dir = (ROOT / T["output_dir"]).resolve() / f"exposure_{datetime.now():%Y%m%d_%H%M%S}"
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = [(cfg, qi, rep, word, qtext, T)
             for cfg in platforms
             for qi, (word, qtext) in enumerate(questions, 1)
             for rep in range(1, repeats + 1)]
    print(json.dumps({"started": True, "tasks": len(tasks), "out": str(out_dir)}, ensure_ascii=False), flush=True)

    rows = []
    rows_path = out_dir / "rows.csv"
    # stream-write so a mid-run interruption still keeps partial data
    rf = rows_path.open("w", encoding="utf-8-sig", newline="")
    writer = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(T.get("max_workers", 2))) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(run_one, t) for t in tasks]):
            r = fut.result()
            rows.append(r)
            if writer is None:
                writer = csv.DictWriter(rf, fieldnames=list(r.keys())); writer.writeheader()
            writer.writerow(r); rf.flush()
    rf.close()

    summary = summarize(rows, list(T["brands"].keys()))
    with (out_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys())); w.writeheader(); w.writerows(summary)
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"done": True, "summary": summary}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
