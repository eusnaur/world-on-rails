"""Contact sheets (one frame every N seconds, time stamped) for Commons videos listed in request/peek.txt -> out/peek/."""
import json, os, re, subprocess, time, urllib.parse, urllib.request, urllib.error
UA = "WorldOnRailsFootagePeek/1.0 (contact sheets for footage selection) python-urllib/3"
API = "https://commons.wikimedia.org/w/api.php?"
os.makedirs("out/peek", exist_ok=True)
def get(url, binary=False):
    for k in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=600) as r:
                return r.read() if binary else json.loads(r.read())
        except urllib.error.HTTPError as e:
            w = int(e.headers.get("Retry-After") or 0) or 15 * (k + 1); print("retry", e, w, flush=True); time.sleep(w)
        except Exception as e:
            print("retry", e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError(url)
for line in open("request/peek.txt", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    name, _, step = line.partition("|"); step = float(step or 10)
    base = re.sub(r"[^A-Za-z0-9]", "_", os.path.splitext(name)[0])[:60]
    if not name.isascii(): base = base[:40] + "_" + __import__("hashlib").md5(name.encode()).hexdigest()[:8]
    if os.path.exists(f"out/peek/{base}_01.jpg"): continue
    j = get(API + urllib.parse.urlencode(dict(action="query", prop="imageinfo", iiprop="url", titles="File:" + name, format="json", formatversion="2")))
    url = j["query"]["pages"][0]["imageinfo"][0]["url"]
    raw = "/tmp/peek_src"; open(raw, "wb").write(get(url, binary=True)); time.sleep(1)
    vf = (f"fps=1/{step},scale=384:-2,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
          f"text='%{{pts\\:hms}}':x=6:y=6:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=6x6")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", vf, "-q:v", "4", f"out/peek/{base}_%02d.jpg"], check=True)
    print("ok", name, flush=True)
