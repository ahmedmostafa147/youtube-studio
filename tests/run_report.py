"""Checks for the video report on fake data: python tests/run_report.py (from the studio folder, with the .venv Python)."""

import asyncio
import io
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import fake_setup as fake  # patches the app before it is imported
import httpx
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mcp_server  # noqa: E402
from app import main, report, thumbcheck  # noqa: E402

c = TestClient(main.app)
passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    passed += bool(condition)
    failed += not condition
    print("OK  " if condition else "FAIL", name, "" if condition else str(detail)[:400])


def picture(left, right, size=(1280, 720)):
    img = Image.new("RGB", size, left)
    img.paste(right, (size[0] // 2, 0, size[0], size[1]))
    out = io.BytesIO()
    img.save(out, "JPEG")
    return out.getvalue()


STRONG, FLAT = picture((250, 220, 0), (20, 20, 60)), picture((120, 120, 120), (125, 125, 125))
served = {"data": STRONG, "calls": 0}


def fake_get(url, **kw):
    served["calls"] += 1
    if served["data"] is None:
        raise httpx.ConnectError("offline")
    return SimpleNamespace(content=served["data"], raise_for_status=lambda: None)


thumbcheck._client = SimpleNamespace(get=fake_get)
old = [k for k in fake.MINE if report.youtube.summary(fake.VIDS[k])["age_days"] > 10]
short = next(k for k in old if report.youtube.summary(fake.VIDS[k])["is_short"])
long_ = next(k for k in old if not report.youtube.summary(fake.VIDS[k])["is_short"])
get = lambda v, kw="": c.get("/api/report", params={"url": v, "keyword": kw})  # noqa: E731

# ---------- the report ----------
r = get(long_)
check("report opens", r.status_code == 200, r.text)
r = r.json()
check("six parts, scores within 0-100", len(r["parts"]) == 6 and all(p["score"] is None or 0 <= p["score"] <= 100 for p in r["parts"].values()), r["parts"])
scored = [p for p in r["parts"].values() if p["score"] is not None]
check("overall is the weighted average of the scored parts",
      r["overall"] == round(sum(p["score"] * p["weight"] for p in scored) / sum(p["weight"] for p in scored)), r["overall"])
check("fixes are ranked by impact", [f["impact"] for f in r["fixes"]] == sorted((f["impact"] for f in r["fixes"]), reverse=True))
usual = report._ratio_part("x", 3.66, 3.66, "x", "good", "low")["checks"][0]
low = report._ratio_part("x", 1, 3.66, "x", "good", "low")["checks"][0]
check("a normal number gets no advice, a low one does", (usual["status"], usual["tip"], low["status"], low["tip"]) == ("pass", "", "fail", "low"), (usual, low))
check("a typed keyword wins over the first tag", get(long_, "claude code").json()["keyword_source"] == "manual")
check("a full link works too", get(f"https://youtu.be/{long_}").json()["video"]["id"] == long_)
labels = [x["label"] for x in get(short).json()["parts"]["description"]["checks"]]
check("Shorts are not asked for chapters", not any("Chapters" in x for x in labels), labels)
for name, url in (("a bad link", "hello"), ("a missing video", "zzzzzzzzzzz")):
    bad = get(url)
    check(f"{name} gives a clear message", 400 <= bad.status_code < 500 and bad.json().get("error"), f"{bad.status_code} {bad.text}")

# ---------- the thumbnail ----------
before = r["parts"]["thumbnail"]["score"]
calls = served["calls"]
get(long_)
check("a second look reuses the saved image", served["calls"] == calls, served["calls"] - calls)
served["data"] = FLAT
thumb_file = thumbcheck.CACHE_DIR / f"{long_}.jpg"
os.utime(thumb_file, (time.time() - 7200,) * 2)
after = get(long_).json()["parts"]["thumbnail"]["score"]
check("a replaced thumbnail is scored again after an hour", after < before, (before, after))
os.utime(thumb_file, (time.time() - 7200,) * 2)
served["data"] = None
check("offline, the last saved thumbnail is used", get(long_).json()["parts"]["thumbnail"]["score"] == after)
other = next(k for k in old if k not in (long_, short))
r2 = get(other)
check("an unreadable thumbnail does not break the report", r2.status_code == 200 and r2.json()["parts"]["thumbnail"]["score"] is None, r2.text)
served["data"] = STRONG

# ---------- the tools for Claude ----------
rep = mcp_server.video_report(long_)
check("video_report returns the same video", rep["video"]["id"] == long_)
img = mcp_server.video_thumbnail(long_)
check("video_thumbnail returns the image bytes", bytes(img.data)[:2] == b"\xff\xd8")
names = {t.name for t in asyncio.run(mcp_server.server.list_tools())}
check("the three tools are registered", {"video_report", "video_thumbnail", "save_video_review"} <= names, sorted(names))
mcp_server.save_video_review(long_, "مراجعة", 140, ["كبّر الوش"], ["عنوان جديد"], "وصف", ["claude"], ["الثمبنيل"])
rv = get(long_).json()["review"]
check("a saved review shows in the report, score capped at 100", rv and rv["thumbnail_score"] == 100 and rv["title_ideas"][0]["title"] == "عنوان جديد", rv)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
