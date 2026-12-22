#!/usr/bin/env python3
"""note「ろかぽり編集部」の最新記事を取得し、index.html のコラム欄を更新する。"""
import html, io, json, re, sys, urllib.request
from datetime import datetime
from pathlib import Path

CREATOR = "locapoli"
COUNT = 6
API = f"https://note.com/api/v2/creators/{CREATOR}/contents?kind=note&page=1&per_page=20"
UA = {"User-Agent": "Mozilla/5.0 (locapoli-jp auto update)"}
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
IMG_DIR = ROOT / "assets" / "note"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def save_thumb(key, url):
    """アイキャッチを assets/note/<key>.jpg に保存。失敗時は共通画像。"""
    dest = IMG_DIR / f"{key}.jpg"
    if dest.exists():
        return f"assets/note/{key}.jpg"
    if not url:
        return "assets/og.jpg"
    try:
        from PIL import Image
        base = url.split("?")[0]
        img = Image.open(io.BytesIO(get(base + "?width=1200"))).convert("RGB")
        if img.width > 1200:
            img = img.resize((1200, round(img.height * 1200 / img.width)))
        IMG_DIR.mkdir(parents=True, exist_ok=True)
        img.save(dest, "JPEG", quality=85)
        return f"assets/note/{key}.jpg"
    except Exception as e:  # noqa: BLE001
        print(f"thumb failed {key}: {e}", file=sys.stderr)
        return "assets/og.jpg"


def main():
    data = json.loads(get(API))["data"]["contents"]
    notes = [c for c in data if c.get("status") == "published" and c.get("key")]
    notes.sort(key=lambda c: c["publishAt"], reverse=True)
    notes = notes[:COUNT]
    if not notes:
        print("no notes fetched; abort")
        return 1
    cards = []
    for c in notes:
        key = c["key"]
        img = save_thumb(key, c.get("eyecatch"))
        d = datetime.fromisoformat(c["publishAt"]).strftime("%Y.%m.%d")
        title = html.escape(c["name"].strip(), quote=True)
        cards.append(
            f'      <a href="https://note.com/{CREATOR}/n/{key}" target="_blank" rel="noopener">'
            f'<img src="{img}" alt="" width="1200" height="630" loading="lazy">'
            f'<span class="d">{d}</span><b>{title}</b></a>'
        )
    src = INDEX.read_text(encoding="utf-8")
    pat = re.compile(r'(<div class="nts">\n)(.*?)(\n    </div>\n    <p style="margin-top:32px">)', re.S)
    if not pat.search(src):
        print("nts block not found", file=sys.stderr)
        return 1
    new = pat.sub(lambda m: m.group(1) + "\n".join(cards) + m.group(3), src, count=1)
    if new != src:
        INDEX.write_text(new, encoding="utf-8")
        print("index.html updated")
    else:
        print("no change in index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
