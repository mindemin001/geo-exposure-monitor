# -*- coding: utf-8 -*-
"""
Efficacy report — turn raw exposure snapshots into a 1-screen readout + trend row.
Reads every summary.csv under output_dir, builds report_file (markdown) comparing
the latest run to the previous one, and appends one row to trend_file (multi-day trend).

Usage: python efficacy_report.py
"""
import csv, glob, json, os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = json.loads((ROOT / "config" / "targets.json").read_text(encoding="utf-8"))
MON = (ROOT / T["output_dir"]).resolve()
OUT = (ROOT / T["report_file"]).resolve()
TREND = (ROOT / T["trend_file"]).resolve()
BRANDS = list(T["brands"].keys())
PRIMARY = T.get("primary_brand", BRANDS[0])


def load_summaries():
    out = []
    for d in sorted(glob.glob(str(MON / "exposure_*"))):
        f = os.path.join(d, "summary.csv")
        if not os.path.exists(f):
            continue
        rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
        if not rows:
            continue
        run = {}
        for r in rows:
            plat = r.get("platform", "").strip()
            run[plat] = {b: float(r.get(f"{b}_pct", 0) or 0) for b in BRANDS}
            run[plat]["url"] = float(r.get("our_url_cited_pct", 0) or 0)
            run[plat]["layer"] = r.get("layer", "")
        out.append((os.path.basename(d).replace("exposure_", ""), run))
    return out


def main():
    runs = load_summaries()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if not runs:
        OUT.write_text("# GEO Exposure (latest)\n\nNo monitoring output yet.\n", encoding="utf-8")
        print("no data"); return
    cur_id, cur = runs[-1]
    prev = runs[-2][1] if len(runs) > 1 else {}
    plats = list(cur.keys())
    l2 = [p for p in plats if cur[p].get("layer") == "L2"]

    def arrow(plat, brand):
        if plat not in prev:
            return ""
        a, b = cur[plat].get(brand, 0), prev[plat].get(brand, 0)
        return " up" if a > b else (" down" if a < b else " flat")

    L = ["# GEO Exposure (latest)", "",
         f"> source: {cur_id}  |  {len(runs)} snapshots total", "",
         f"## `{PRIMARY}` exposure rate by platform (arrow = vs previous)", "",
         "| platform | exposure |", "|---|---|"]
    for p in plats:
        L.append(f"| {p} | {cur[p][PRIMARY]:.1f}%{arrow(p, PRIMARY)} |")
    if l2:
        L += ["", "## All brands x web-search (L2) platforms", "",
              "| brand | " + " | ".join(l2) + " |", "|---|" + "---|" * len(l2)]
        for b in BRANDS:
            L.append(f"| {b} | " + " | ".join(f"{cur[p][b]:.1f}%" for p in l2) + " |")
    L += ["", "## Our-URL citation rate (AI cites our page = hardest signal)", ""]
    for p in plats:
        L.append(f"- {p}: {cur[p]['url']:.1f}%")
    hz = {p: cur[p][PRIMARY] for p in l2}
    zero = [p for p, v in hz.items() if v == 0]
    url_any = any(cur[p]["url"] > 0 for p in plats)
    L += ["", "## Read",
          "- A platform showing 0% may be a true 0 OR no-data (e.g. API key expired). Verify the key before trusting a 0." if zero else "- All L2 platforms returned data.",
          f"- Our-URL citation: {'still 0% (biggest gap: AI names the brand but does not cite our page)' if not url_any else 'started (>0)'}",
          "- Single-round n is small and noisy; read the multi-day TREND, not any single day."]
    OUT.write_text("\n".join(L), encoding="utf-8")

    # append trend row
    new = not TREND.exists()
    TREND.parent.mkdir(parents=True, exist_ok=True)
    with TREND.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_id"] + [f"{PRIMARY}@{p}" for p in plats] + [f"url@{p}" for p in plats])
        w.writerow([cur_id] + [cur[p][PRIMARY] for p in plats] + [cur[p]["url"] for p in plats])
    print(f"wrote {OUT}  (run {cur_id}); trend -> {TREND}")


if __name__ == "__main__":
    main()
