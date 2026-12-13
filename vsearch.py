"""Search Commons for HD/4K videos (request/vsearch.txt: one query per line, optional |N)
-> out/vsearch.json and out/vsearch/<query>.jpg sheets of poster frames, numbered."""
import json, os, re, subprocess, time, urllib.error, urllib.parse, urllib.request
UA = "WorldOnRailsVideoSearch/1.0 (free-licence footage for credited videos) python-urllib/3"
API = "https://commons.wikimedia.org/w/api.php?"
os.makedirs("out/vsearch", exist_ok=True)
def get(url, binary=False):
    for k in range(8):
        try:
            time.sleep(0.4)
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                return r.read() if binary else json.loads(r.read())
        except urllib.error.HTTPError as e:
            w = int(e.headers.get("Retry-After") or 0) or 15 * (k + 1); print("retry", e, w, flush=True); time.sleep(w)
        except Exception as e:
            print("retry", e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError(url)
def strip(s): return re.sub(r"<[^>]+>", "", s or "").strip()
out = json.load(open("out/vsearch.json")) if os.path.exists("out/vsearch.json") else {}
for line in open("request/vsearch.txt", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    q, _, n = line.partition("|"); n = int(n or 24)
    if q in out: continue
    j = get(API + urllib.parse.urlencode(dict(action="query", generator="search", gsrsearch="filetype:video filew:>1279 " + q, gsrnamespace="6",
             gsrlimit="50", prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth="360",
             iiextmetadatafilter="LicenseShortName|Artist|DateTimeOriginal|ImageDescription", format="json", formatversion="2")))
    pages = sorted(j.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0))
    rows = []
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {})
        rows.append({"file": pg["title"][5:], "w": ii.get("width"), "h": ii.get("height"), "dur": round(ii.get("duration") or 0),
                     "lic": strip(m.get("LicenseShortName", {}).get("value")), "by": strip(m.get("Artist", {}).get("value"))[:60],
                     "date": strip(m.get("DateTimeOriginal", {}).get("value"))[:20],
                     "desc": strip(m.get("ImageDescription", {}).get("value"))[:120], "thumb": ii.get("thumburl")})
        if len(rows) >= n: break
    out[q] = rows
    slug = re.sub(r"[^A-Za-z0-9]+", "_", q)[:40]; tiles = []
    for i, r in enumerate(rows):
        t = f"/tmp/th_{i}.jpg"
        try: open(t, "wb").write(get(r["thumb"], binary=True))
        except Exception: continue
        lab = f"/tmp/tl_{i}.jpg"
        txt = f"{i} {r['h']}p {r['dur']}s".replace(":", "")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t, "-vf", "scale=360:240:force_original_aspect_ratio=decrease,pad=360:240:(ow-iw)/2:(oh-ih)/2,"
                        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{txt}':x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.7", lab])
        if os.path.exists(lab): tiles.append(lab)
    if tiles:
        args = sum((["-i", t] for t in tiles), [])
        k = len(tiles); cols = 6
        lay = "|".join(f"{(i % cols) * 360}_{(i // cols) * 240}" for i in range(k))
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", f"xstack=inputs={k}:layout={lay}:fill=black" if k > 1 else "null",
                        "-q:v", "4", f"out/vsearch/{slug}.jpg"])
    print(q, len(rows), flush=True)
    json.dump(out, open("out/vsearch.json", "w"), indent=0, ensure_ascii=False)
