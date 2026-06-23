# -*- coding: utf-8 -*-
"""
One-command daily driver — what a cron job / scheduled task should call.
  1) run a QUICK exposure measurement (L2 web-search models, fast/cheap)
  2) regenerate the report + append the trend row
  3) push a one-line heartbeat to your notify channels

Usage:  python daily_run.py
Schedule this (see scheduled-tasks/ for examples). Day-level cadence is plenty —
exposure moves over days as your content gets crawled; do NOT poll every few minutes.
"""
import json, subprocess, sys, csv, glob, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
T = json.loads((ROOT / "config" / "targets.json").read_text(encoding="utf-8"))
PRIMARY = T.get("primary_brand", "brand")


def run(pyfile, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / pyfile), *args],
                          capture_output=True, text=True, encoding="utf-8")


def latest_summary():
    mon = (ROOT / T["output_dir"]).resolve()
    dirs = sorted(glob.glob(str(mon / "exposure_*")))
    if not dirs:
        return None
    f = os.path.join(dirs[-1], "summary.csv")
    if not os.path.exists(f):
        return None
    return list(csv.DictReader(open(f, encoding="utf-8-sig")))


def main():
    r1 = run("exposure.py", "--quick")
    print(r1.stdout[-500:]); print(r1.stderr[-500:])
    run("efficacy_report.py")

    rows = latest_summary() or []
    l2 = [r for r in rows if r.get("layer") == "L2"]
    parts, alerts = [], []
    for r in l2:
        rate = r.get(f"{PRIMARY}_pct", "?")
        parts.append(f"{r['platform']} {rate}%")
        if int(r.get("ok", 0)) == 0:
            alerts.append(f"{r['platform']} returned no data (check API key?)")
    line = f"{PRIMARY} exposure: " + " / ".join(parts) if parts else "no L2 data this run"
    if alerts:
        line += "  ⚠ " + "; ".join(alerts)

    # notify (import locally so the kit still runs report-only without notify configured)
    sys.path.insert(0, str(SCRIPTS))
    import notify
    sent = notify.notify("GEO exposure heartbeat", line)
    print("heartbeat:", line, "| sent:", sent)


if __name__ == "__main__":
    main()
