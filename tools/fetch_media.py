#!/usr/bin/env python3
"""Fetch an episode's real footage and photos from Wikimedia Commons (runs on GitHub's runner).

  python3 tools/fetch_media.py episodes/<id>

Reads episodes/<id>/media.txt:
  clip  | Commons file name | start seconds | length seconds   -> clips/<safe name>.mp4
  photo | Commons file name | local name                       -> img/<local name>
Lines starting with # are skipped. Files already present are kept.
"""
import os, re, subprocess, sys, time, urllib.parse, urllib.request

UA = "WorldOnRails-media-fetch/1.0 (GitHub Actions; free-licence footage for credited videos)"


def safe(name):
    stem = re.sub(r"[^A-Za-z0-9]", "_", os.path.splitext(name)[0])
    if not name.isascii():  # keep non-ASCII names apart
        stem = stem[:40] + "_" + __import__("hashlib").md5(name.encode()).hexdigest()[:8]
    return stem + ".mp4"


def get(name, dest, width=None):
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name)
    if width: url += f"?width={width}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b)
            if os.path.getsize(dest) > 1000: return
        except Exception as e:
            print("retry", name, e)
        time.sleep(5 * (attempt + 1))
    sys.exit(f"could not download {name}")


def main(ep):
    os.makedirs(os.path.join(ep, "clips"), exist_ok=True)
    os.makedirs(os.path.join(ep, "img"), exist_ok=True)
    path = os.path.join(ep, "media.txt")
    if not os.path.exists(path):
        print("no media.txt; nothing to fetch"); return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        parts = [p.strip() for p in line.split("|")]
        kind = parts[0]
        if kind == "clip":
            name, start, length = parts[1], parts[2], parts[3]
            out = os.path.join(ep, "clips", safe(name))
            if os.path.exists(out): continue
            src = os.path.join(ep, "clips", "_src.bin")
            print("clip", name); get(name, src)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", start, "-t", length, "-i", src, "-an",
                            "-vf", "scale=-2:'min(2160,ih)'", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", out], check=True)
            os.remove(src)
        elif kind == "photo":
            name, local = parts[1], parts[2]
            out = os.path.join(ep, "img", local)
            if os.path.exists(out): continue
            print("photo", name); get(name, out + ".dl", width=3840)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out + ".dl", out], check=True)
            os.remove(out + ".dl")
        time.sleep(1)


if __name__ == "__main__":
    main(sys.argv[1])
