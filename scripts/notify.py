# -*- coding: utf-8 -*-
"""
Multi-channel push: Windows toast (best effort) + Feishu/Lark + WeCom (企业微信) + ServerChan (WeChat).
Channels are read from config/notify_config.json — empty fields are skipped.
NEVER commit the real notify_config.json (it holds webhook secrets) — see .gitignore.

API: notify(title, text) -> list of channels attempted.
Self-test: python notify.py
"""
import json, subprocess, urllib.request
from pathlib import Path

CFG = Path(__file__).resolve().parent.parent / "config" / "notify_config.json"


def _cfg():
    try:
        return json.loads(CFG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _post(url, payload):
    try:
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.getcode() == 200
    except Exception:
        return False


def _toast(title, text):
    # Windows only, best effort via BurntToast if installed; silently skips otherwise.
    ps = ("if(Get-Module -ListAvailable -Name BurntToast){Import-Module BurntToast;"
          f"New-BurntToastNotification -Text '{title}', '{text[:180].replace(chr(39),'')}'}}")
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=20, capture_output=True)
    except Exception:
        pass


def notify(title, text, with_toast=True):
    c = _cfg(); sent = []
    if with_toast:
        _toast(title, text); sent.append("toast(best-effort)")
    if c.get("feishu_webhook"):
        ok = _post(c["feishu_webhook"], {"msg_type": "text", "content": {"text": f"{title}\n{text}"}})
        sent.append(f"feishu={'ok' if ok else 'fail'}")
    if c.get("wecom_webhook"):
        ok = _post(c["wecom_webhook"], {"msgtype": "text", "text": {"content": f"{title}\n{text}"}})
        sent.append(f"wecom={'ok' if ok else 'fail'}")
    if c.get("serverchan_key"):
        ok = _post(f"https://sctapi.ftqq.com/{c['serverchan_key']}.send", {"title": title, "desp": text})
        sent.append(f"serverchan={'ok' if ok else 'fail'}")
    return sent


if __name__ == "__main__":
    print("configured channels:", {k: ("set" if v else "empty") for k, v in {
        "feishu_webhook": _cfg().get("feishu_webhook"),
        "wecom_webhook": _cfg().get("wecom_webhook"),
        "serverchan_key": _cfg().get("serverchan_key")}.items()})
    print("send result:", notify("Exposure monitor self-test", "If you see this, a channel works."))
