"""Full report for one video, like vidIQ's video scorecard: a score per part, then fixes ranked by impact.

Every score here is computed from YouTube data without AI. Claude's opinion (thumbnail design, better titles)
is added by Claude Code through the MCP tools and stored with save_review, then shown in the same report.
"""

import json
import time

from . import db, seo, thumbcheck, util, youtube
from .youtube import YouTubeError

HOUR = 3600
# How much each part counts in the overall score. Performance weighs most: it is what actually happened.
WEIGHTS = {"title": 20, "description": 15, "tags": 5, "thumbnail": 15, "performance": 30, "engagement": 15}
PART_NAMES = {"title": "العنوان", "description": "الوصف", "tags": "التاجز", "thumbnail": "الثمبنيل",
              "performance": "المشاهدات", "engagement": "التفاعل"}


def _part(checks):
    possible = sum(c["points"] for c in checks)
    score = round(sum(c["earned"] for c in checks) / possible * 100) if possible else None
    return {"score": score, "checks": checks}


def _engagement(v):
    return ((v["likes"] or 0) + (v["comments"] or 0)) / v["views"] * 100 if v["views"] else 0


def _ratio_part(label, value, usual, unit, good_tip, low_tip):
    """Score a number against the channel's usual: ×2 or more is 100, the usual is 60, half of it is 20."""
    if not usual:
        return {"score": None, "checks": [], "note": "مفيش فيديوهات كفاية على القناة للمقارنة."}
    ratio = value / usual
    score = round(util.clamp(20 + 40 * (ratio - 0.5) / 0.5 if ratio < 1 else 60 + 40 * min(ratio - 1, 1)))
    # Within 10% of the usual is normal: nothing to fix, so no advice either.
    status = "pass" if ratio >= 0.9 else "warn" if ratio >= 0.7 else "fail"
    check = {"group": label, "label": f"{unit}: {value:,.4g} قصاد المعتاد {usual:,.4g} (×{ratio:.1f})",
             "status": status, "points": 10, "earned": 10 if status == "pass" else 5 if status == "warn" else 0,
             "tip": good_tip if ratio >= 1.2 else "" if status == "pass" else low_tip}
    return {"score": score, "checks": [check], "ratio": round(ratio, 2)}


def build(url, keyword=""):
    vid = util.video_id(url)
    if not vid:
        raise YouTubeError("ده مش لينك فيديو يوتيوب.")
    items = youtube.videos([vid], ttl=HOUR)
    if not items:
        raise YouTubeError("الفيديو ده مش موجود أو خاص.")
    item = items[0]
    v = youtube.summary(item)
    channel = youtube.channels([v["channel_id"]])[0]
    others = [youtube.summary(x) for x in youtube.uploads(channel) if x["id"] != vid]
    same = [o for o in others if o["is_short"] == v["is_short"] and o["age_days"] >= 7]

    keyword = keyword.strip()
    keyword_source = "manual" if keyword else ""
    if not keyword and v["tags"]:
        keyword, keyword_source = v["tags"][0], "first_tag"

    s = seo.score(v["title"], v["description"], v["tags"], keyword, short=v["is_short"])
    by_group = {g: [c for c in s["checks"] if c["group"] == g] for g in ("العنوان", "الوصف", "التاجز")}
    parts = {
        "title": _part(by_group["العنوان"]),
        "description": _part(by_group["الوصف"]),
        "tags": _part(by_group["التاجز"]),
    }

    thumb = None
    try:
        thumb = thumbcheck.analyze(vid, item["snippet"])
    except Exception as e:  # a missing or unreadable image must not break the whole report
        print("thumbnail check failed:", e)
    parts["thumbnail"] = _part(thumb["checks"]) if thumb else {"score": None, "checks": [], "note": "مقدرتش أقرا الثمبنيل."}

    if v["age_days"] < 2:
        parts["performance"] = {"score": None, "checks": [], "note": "الفيديو لسه جديد. استنى يومين قبل ما تحكم على المشاهدات."}
    else:
        usual = util.median([o["views"] for o in same])
        parts["performance"] = _ratio_part("المشاهدات", v["views"], usual, "المشاهدات",
                                           "الفيديو ده شغال أحسن من المعتاد. اعمل فيديو تاني في نفس الموضوع أو بنفس الزاوية.",
                                           "أقل من المعتاد. غالبًا العنوان أو الثمبنيل مش جاذبين كفاية للموضوع ده.")
        if v["age_days"] < 7 and (parts["performance"].get("ratio") or 0) < 1:
            parts["performance"] = {"score": None, "checks": parts["performance"]["checks"],
                                    "note": "الفيديو عمره أقل من أسبوع ولسه بيكبر، فالمقارنة مش عادلة لسه."}
    usual_eng = util.median([_engagement(o) for o in same if o["views"]])
    if v["age_days"] < 2 or v["views"] < 100:
        parts["engagement"] = {"score": None, "checks": [], "note": "مشاهدات لسه قليلة عشان نحكم على التفاعل."}
    else:
        parts["engagement"] = _ratio_part(
            "التفاعل", round(_engagement(v), 2), round(usual_eng, 2), "لايكات وكومنتات من كل 100 مشاهدة",
            "الناس بتتفاعل أكتر من العادي، يعني الموضوع لمسهم.",
            "تفاعل أقل من العادي. اسأل المشاهد سؤال محدد جوه الفيديو ورد على أول الكومنتات.")

    scored = {k: p["score"] for k, p in parts.items() if p.get("score") is not None}
    total_weight = sum(WEIGHTS[k] for k in scored)
    overall = round(sum(WEIGHTS[k] * sc for k, sc in scored.items()) / total_weight) if total_weight else None

    fixes = []
    for key, p in parts.items():
        for c in p.get("checks", []):
            if c["status"] != "pass" and c.get("tip"):
                lost = c["points"] - c["earned"]
                fixes.append({"part": PART_NAMES[key], "label": c["label"], "tip": c["tip"], "status": c["status"],
                              "impact": round(lost / sum(x["points"] for x in p["checks"]) * WEIGHTS[key], 1)})
    fixes.sort(key=lambda f: f["impact"], reverse=True)

    for key, p in parts.items():
        p["name"] = PART_NAMES[key]
        p["weight"] = WEIGHTS[key]
    del v["description"]
    return {
        "video": {**v, "description": item["snippet"].get("description", ""), "engagement": round(_engagement(v), 2)},
        "channel": youtube.channel_summary(channel),
        "keyword": keyword, "keyword_source": keyword_source,
        "overall": overall,
        "parts": parts,
        "thumbnail": {"url": thumb["url"], "metrics": thumb["metrics"]} if thumb else None,
        "fixes": fixes[:8],
        "review": latest_review(vid),
    }


def save_review(video_id, review):
    db.execute("INSERT INTO ai_reviews (video_id, created, data) VALUES (?, ?, ?)",
               (video_id, time.time(), json.dumps(review, ensure_ascii=False)))


def latest_review(video_id):
    rows = db.query("SELECT created, data FROM ai_reviews WHERE video_id = ? ORDER BY created DESC LIMIT 1", (video_id,))
    return {**json.loads(rows[0]["data"]), "created": rows[0]["created"]} if rows else None


def claude_prompt(video_id):
    """The message the user pastes into Claude Code to get a free AI review saved back into the report."""
    return (f"اعمل مراجعة كاملة لفيديو https://youtu.be/{video_id} بأدوات youtube-studio: "
            "شغّل video_report و video_thumbnail، قيّم الثمبنيل من 100 وقول إيه اللي يتحسن فيه، "
            "واقترح 5 عناوين أحسن ووصف جديد وتاجز، وبعدين احفظ كل ده بـ save_video_review عشان يظهر في الأداة.")
