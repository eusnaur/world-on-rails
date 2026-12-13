"""Make a curiosity thumbnail (1280x720 JPEG) for an episode from its thumb.json.

thumb.json:
  {"source": {"clip": "Commons file.webm", "t": 73.5} or {"photo": "Commons file.jpg"},
   "crop": [cx, cy, zoom],                         # optional, relative centre and zoom of the frame
   "lines": [["WHY DOES IT", "white"], ["DRIVE INTO", "white"], ["A CLIFF?", "yellow"]],
   "text_box": [x, y, w, h],                       # relative area the text is fitted into
   "align": "left" | "right",
   "circle": [cx, cy, r],                          # optional red ring around the thing to look at
   "arrow": [[x1, y1], [x2, y2]],                  # optional red arrow, relative coordinates
   "badge": "4K"}                                  # optional small tag, bottom corner
Usage: python3 tools/make_thumb.py EPISODE_DIR [--raw]   (writes EP/thumbnail.jpg, and EP/thumb_raw.jpg with --raw)
"""
import json, math, os, subprocess, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "longform"))
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import look

W, H = 1280, 720
FONT = os.path.join(os.path.dirname(__file__), "..", "fonts", "Inter-Black.otf")
COL = {"white": (255, 255, 255), "yellow": (255, 204, 0), "red": (235, 30, 35)}
API = "https://commons.wikimedia.org/w/api.php?"


def get_source(src):
    import urllib.request, time
    UA = "WorldOnRailsThumb/1.0 (free-licence footage for credited videos) python-urllib/3"
    name = src.get("clip") or src.get("photo")
    q = dict(action="query", prop="imageinfo", iiprop="url|size", titles="File:" + name, format="json", formatversion="2")
    if "photo" in src: q["iiurlwidth"] = 3840
    def get(url, binary=False):
        for k in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300) as r:
                    b = r.read(); return b if binary else json.loads(b)
            except Exception as e:
                print("retry", e, flush=True); time.sleep(10 * (k + 1))
        raise RuntimeError("failed " + url)
    ii = get(API + urllib.parse.urlencode(q))["query"]["pages"][0]["imageinfo"][0]
    url = ii.get("thumburl") if "photo" in src and (ii.get("width") or 0) > 3840 else ii["url"]
    raw = "/tmp/thumb_src_" + str(abs(hash(name))) + os.path.splitext(name)[1].lower()
    open(raw, "wb").write(get(url, binary=True))
    if "clip" in src:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(src.get("t", 0)), "-i", raw, "-frames:v", "1", "-q:v", "1", "/tmp/thumb_frame.png"], check=True)
        return Image.open("/tmp/thumb_frame.png").convert("RGB")
    Image.MAX_IMAGE_PIXELS = None
    return Image.open(raw).convert("RGB")


def cover(im, cx=0.5, cy=0.5, zoom=1.0):
    ar = W / H; iw, ih = im.size
    ch = ih / zoom; cw = ch * ar
    if cw > iw / zoom: cw = iw / zoom; ch = cw / ar
    x = min(max(cx * iw - cw / 2, 0), iw - cw); y = min(max(cy * ih - ch / 2, 0), ih - ch)
    return im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.LANCZOS)


def fit_lines(lines, box):
    bx, by, bw, bh = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    size = 200
    while size > 20:
        f = ImageFont.truetype(FONT, size)
        widths = [f.getlength(t) for t, _ in lines]
        lh = size * 1.02
        if max(widths) <= bw and lh * len(lines) <= bh: return f, size, lh
        size -= 2
    return ImageFont.truetype(FONT, size), size, size * 1.02


def main():
    ep = sys.argv[1]; spec = json.load(open(os.path.join(ep, "thumb.json"), encoding="utf-8"))
    im = get_source(spec["source"])
    if spec.get("style") == "poster":
        import thumb_poster
        if "--raw" in sys.argv: cover(im, *spec.get("crop", [0.5, 0.5, 1.0])).save(os.path.join(ep, "thumb_raw.jpg"), quality=92)
        ins = get_source(spec["inset_source"]) if spec.get("inset_source") else im
        if "--raw" in sys.argv and spec.get("inset_source"): ins.save(os.path.join(ep, "thumb_raw_inset.jpg"), quality=92)
        thumb_poster.make(spec, im, ins, cover).save(os.path.join(ep, "thumbnail.jpg"), quality=93)
        print("thumbnail written", os.path.join(ep, "thumbnail.jpg")); return
    if "--raw" in sys.argv: cover(im, *spec.get("crop", [0.5, 0.5, 1.0])).save(os.path.join(ep, "thumb_raw.jpg"), quality=92)
    im = look.photo(cover(im, *spec.get("crop", [0.5, 0.5, 1.0])))
    # darken behind the text so it reads on a phone
    box = spec.get("text_box", [0.04, 0.06, 0.55, 0.6]); right = spec.get("align") == "right"
    grad = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(grad)
    x0 = box[0] * W; x1 = (box[0] + box[2]) * W
    for x in range(W):
        if right: d = (x - (x0 - 120)) / (W - x0 + 120)
        else: d = 1 - (x - 0) / (x1 + 120)
        gd.line([(x, 0), (x, H)], fill=int(max(0, min(1, d)) * 150))
    shade = Image.new("RGB", (W, H), (0, 0, 0)); im = Image.composite(shade, im, grad)
    dr = ImageDraw.Draw(im)
    # ring and arrow first, so the text sits on top
    if "circle" in spec:
        cx, cy, r = spec["circle"]; cx *= W; cy *= H; r *= H
        for k, col in ((14, (0, 0, 0)), (9, COL["red"])):
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=k)
    if "arrow" in spec:
        (ax, ay), (bx, by) = spec["arrow"]; ax *= W; ay *= H; bx *= W; by *= H
        ang = math.atan2(by - ay, bx - ax); L = 46
        tip = [(bx, by), (bx - L * math.cos(ang - 0.45), by - L * math.sin(ang - 0.45)), (bx - L * math.cos(ang + 0.45), by - L * math.sin(ang + 0.45))]
        sx, sy = bx - 0.8 * L * math.cos(ang), by - 0.8 * L * math.sin(ang)
        dr.line([(ax, ay), (sx, sy)], fill=(0, 0, 0), width=22); dr.polygon(tip, fill=(0, 0, 0))
        dr.line([(ax, ay), (sx, sy)], fill=COL["red"], width=14)
        tip2 = [(bx - 5 * math.cos(ang), by - 5 * math.sin(ang))] + tip[1:]
        dr.polygon(tip2, fill=COL["red"])
    f, size, lh = fit_lines(spec["lines"], box)
    y = box[1] * H
    for t, c in spec["lines"]:
        w = f.getlength(t); x = (box[0] + box[2]) * W - w if right else box[0] * W
        # soft shadow then a dark stroke for contrast
        sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).text((x + 6, y + 8), t, font=f, fill=200)
        im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, sh.filter(ImageFilter.GaussianBlur(8)))
        ImageDraw.Draw(im).text((x, y), t, font=f, fill=COL.get(c, (255, 255, 255)), stroke_width=max(3, size // 22), stroke_fill=(0, 0, 0))
        y += lh
    if spec.get("badge"):
        bf = ImageFont.truetype(os.path.join(os.path.dirname(FONT), "Inter-Bold.otf"), 34)
        t = spec["badge"]; tw = bf.getlength(t); pad = 14
        bx1 = W - 28; bx0 = bx1 - tw - 2 * pad; by1 = H - 26; by0 = by1 - 54
        d2 = ImageDraw.Draw(im); d2.rounded_rectangle([bx0, by0, bx1, by1], 10, fill=(0, 0, 0))
        d2.text((bx0 + pad, by0 + 7), t, font=bf, fill=(255, 255, 255))
    im.save(os.path.join(ep, "thumbnail.jpg"), quality=93)
    print("thumbnail written", os.path.join(ep, "thumbnail.jpg"))


if __name__ == "__main__":
    main()
