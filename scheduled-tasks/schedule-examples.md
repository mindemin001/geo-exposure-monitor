# Scheduling the daily run

Run `python scripts/daily_run.py` on a **daily** cadence (twice a day at most).
Exposure changes over days as content gets crawled — polling more often just wastes API calls.

Pick whichever scheduler you use:

## A) Linux/macOS cron
```cron
# 09:37 and 20:37 every day (off-:00 minutes spread API load)
37 9,20 * * * cd /path/to/geo-monitor-kit && DASHSCOPE_API_KEY=xxx ARK_API_KEY=yyy /usr/bin/python3 scripts/daily_run.py >> output/cron.log 2>&1
```
Put the keys in the crontab or a sourced env file — not in the repo.

## B) Windows Task Scheduler
```powershell
$env:DASHSCOPE_API_KEY = "xxx"   # better: set as a persistent User env var via System settings
$env:ARK_API_KEY       = "yyy"
schtasks /Create /TN "GEO-exposure-daily" /SC DAILY /ST 09:37 /TR "python C:\path\to\geo-monitor-kit\scripts\daily_run.py"
```

## C) Claude Code / Claude app scheduled task (what this kit was extracted from)
Create a scheduled task whose prompt is essentially:
> Every day at 09:37 and 20:37: cd into the kit, run `python scripts/daily_run.py`,
> then read `output/EXPOSURE_LATEST.md` and push a one-line heartbeat of the primary
> brand's exposure per platform. If a platform returned 0 successes, flag a possible
> expired API key. Day-level cadence only — never poll in minutes.

## Verdict upgrade (optional)
Once you have >= 3 trend rows in `output/exposure_trend.csv` and a few days of data,
have the scheduler (or you) compare the latest vs the baseline row and decide:
**exposure trending up → the content push is working → do more of the same;
flat after a week → that channel isn't moving the AI → change tactics.**
