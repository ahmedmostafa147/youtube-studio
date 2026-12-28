"""Technical checks on a thumbnail image (no AI): resolution, contrast, brightness, colour, clutter.

These measure the picture, not the design. An opinion on the design comes from Claude (see video_thumbnail
in the MCP server), which sees the same image.
"""

import io
import math
import time

import httpx
from PIL import Image, ImageFilter, ImageStat

from . import config

CACHE_DIR = config.DATA_DIR / "thumbs"
MAX_AGE = 3600  # a replaced thumbnail keeps the same address, so look again after an hour
_client = httpx.Client(timeout=20, follow_redirects=True)


def best_url(snippet):
    thumbs = snippet.get("thumbnails", {})
    for size in ("maxres", "standard", "high", "medium", "default"):
        if size in thumbs:
            return thumbs[size]["url"], size
    return "", ""


def fetch(video_id, url):
    """Thumbnail bytes, cached on disk so the report and Claude Code see the same file."""
    CACHE_DIR.mkdir(exist_ok=True)
    path = CACHE_DIR / f"{video_id}.jpg"
    if path.exists() and time.time() - path.stat().st_mtime < MAX_AGE:
        return path.read_bytes()
    try:
        response = _client.get(url)
        response.raise_for_status()
    except httpx.HTTPError:
        if path.exists():  # offline: the last copy is better than nothing
            return path.read_bytes()
        raise
    path.write_bytes(response.content)
    return response.content


def _colorfulness(img):
    """Hasler and Süsstrunk colourfulness: about 0 for grey, 30 moderate, 60+ very colourful."""
    rg, yb = [], []
    for r, g, b in img.getdata():
        rg.append(r - g)
        yb.append(0.5 * (r + g) - b)
    n = len(rg)
    mean_rg, mean_yb = sum(rg) / n, sum(yb) / n
    std_rg = math.sqrt(sum((x - mean_rg) ** 2 for x in rg) / n)
    std_yb = math.sqrt(sum((x - mean_yb) ** 2 for x in yb) / n)
    return math.sqrt(std_rg ** 2 + std_yb ** 2) + 0.3 * math.sqrt(mean_rg ** 2 + mean_yb ** 2)


def measure(data):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    width, height = img.size
    small = img.resize((320, 180))
    gray = small.convert("L")
    stat = ImageStat.Stat(gray)
    edges = ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).mean[0]
    return {
        "width": width, "height": height,
        "brightness": round(stat.mean[0] / 255 * 100),
        "contrast": round(stat.stddev[0]),
        "colorfulness": round(_colorfulness(small)),
        "detail": round(edges / 255 * 100, 1),
    }


def checks(m, size_name):
    """Checks in the same shape as seo.score so the report can treat every part alike."""
    rows = []

    def add(label, status, points, tip=""):
        earned = points if status == "pass" else points / 2 if status == "warn" else 0
        rows.append({"group": "الثمبنيل", "label": label, "status": status, "points": points, "earned": earned, "tip": tip})

    hd = m["width"] >= 1280 or size_name == "maxres"
    add(f"الجودة ({m['width']}×{m['height']})", "pass" if hd else "warn", 20,
        "" if hd else "ارفع الثمبنيل بمقاس 1280×720 عشان يبان حاد على الشاشات الكبيرة.")
    contrast = m["contrast"]
    add(f"التباين ({contrast})", "pass" if contrast >= 55 else "warn" if contrast >= 40 else "fail", 30,
        "" if contrast >= 55 else "الفرق بين الفاتح والغامق قليل، فالصورة هتبان باهتة وهي صغيرة. فتّح العنصر الأساسي أو غمّق الخلفية.")
    b = m["brightness"]
    ok = 15 <= b <= 85
    add(f"السطوع ({b}%)", "pass" if ok else "warn", 15,
        "" if ok else "غامقة جدًا وممكن تضيع في الوضع الغامق." if b < 15 else "فاتحة جدًا وممكن تضيع في الوضع الفاتح.")
    d = m["detail"]
    add(f"الزحمة ({d})", "pass" if d <= 14 else "warn", 20,
        "" if d <= 14 else "فيها تفاصيل كتير. عنصر واحد كبير بيتقري أسرع وهو صغير.")
    add(f"الألوان ({m['colorfulness']})", "pass" if m["colorfulness"] >= 20 else "warn", 15,
        "" if m["colorfulness"] >= 20 else "ألوان قليلة. لو ده ستايل قناتك تمام، بس لون واحد قوي بيلفت النظر في الصفحة الرئيسية.")
    return rows


def analyze(video_id, snippet):
    url, size_name = best_url(snippet)
    if not url:
        return None
    m = measure(fetch(video_id, url))
    return {"url": url, "metrics": m, "checks": checks(m, size_name)}
