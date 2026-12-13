"""Poster-style thumbnail (the channel's template, after Nad's Albula design):
hero photo boosted bright and sharp; big outlined title (white + yellow); a red brush banner with the hook;
a yellow-ringed circle inset zooming into the key detail with a dashed yellow arrow; a yellow sticker with a
curiosity question (number in red) and a big red question mark; a red "Watch to the End" tag at the bottom.

thumb.json keys for "style": "poster":
  source: {"photo": "Commons file"} or {"clip": ..., "t": s};  crop: [cx, cy, zoom] of the hero
  inset_source: same form as source (optional, default = source);  inset_crop: [cx, cy, zoom]
  inset: [x, y, r] relative position and radius of the circle;  arrow_from: [x, y] where the dashed arrow starts
  title: ["The", "BERNINA LINE"];  hook: [["The Train That", "white"], ["LOOPS UNDER", "yellow"], ["Itself!", "white"]]
  question: "How Does a Train Drop {1,800 m} Without a Cog?"   ({} = red)
  cta: ["Watch to the End", "to See How It Works!"]
"""
import math, os, random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1280, 720
FD = os.path.join(os.path.dirname(__file__), "..", "fonts")
BI = os.path.join(FD, "Inter-BlackItalic.otf"); XB = os.path.join(FD, "Inter-ExtraBoldItalic.otf")
YEL, RED, WHITE, BLACK = (255, 214, 0), (214, 18, 24), (255, 255, 255), (0, 0, 0)
COL = {"white": WHITE, "yellow": YEL, "red": RED}


def boost(im, sat=1.45, con=1.12, bri=1.05):
    im = ImageEnhance.Color(im).enhance(sat); im = ImageEnhance.Contrast(im).enhance(con)
    im = ImageEnhance.Brightness(im).enhance(bri)
    return im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=120, threshold=2))


def font(path, size): return ImageFont.truetype(path, size)


def outlined(dr, xy, t, f, fill, stroke=None, shadow=True, base=None):
    s = stroke if stroke is not None else max(4, f.size // 12)
    if shadow and base is not None:
        sh = Image.new("L", base.size, 0); ImageDraw.Draw(sh).text((xy[0] + 5, xy[1] + 7), t, font=f, fill=210, stroke_width=s)
        base.paste(BLACK, (0, 0), sh.filter(ImageFilter.GaussianBlur(6)))
        dr = ImageDraw.Draw(base)
    dr.text(xy, t, font=f, fill=fill, stroke_width=s, stroke_fill=BLACK)
    return dr


def brush(size, color, seed=3):
    """A red paint-stroke shape with ragged ends and streaks."""
    w, h = size; rnd = random.Random(seed)
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    pts_top = [(x, rnd.randint(0, h // 14)) for x in range(int(w * 0.03), int(w * 0.98), 18)]
    pts_bot = [(x, h - rnd.randint(0, h // 14)) for x in range(int(w * 0.98), int(w * 0.03), -18)]
    left = [(rnd.randint(0, int(w * 0.06)), y) for y in range(h, 0, -14)]
    right = [(w - rnd.randint(0, int(w * 0.08)), y) for y in range(0, h, 14)]
    d.polygon(pts_top + right + pts_bot + left, fill=255)
    for _ in range(14):     # dry-brush streaks at the ends
        y = rnd.randint(0, h); L = rnd.randint(int(w * 0.05), int(w * 0.16)); th = rnd.randint(2, 7)
        if rnd.random() < 0.5: d.line([(w - L, y), (w + 4, y + rnd.randint(-4, 4))], fill=255, width=th)
        else: d.line([(-4, y), (L, y + rnd.randint(-4, 4))], fill=255, width=th)
    m = m.filter(ImageFilter.GaussianBlur(0.8))
    tile = Image.new("RGBA", (w, h), color + (0,)); tile.putalpha(m)
    shade = Image.new("RGBA", (w, h), (120, 0, 0, 0)); g = Image.new("L", (w, h), 0); gd = ImageDraw.Draw(g)
    for y in range(h): gd.line([(0, y), (w, y)], fill=int(90 * y / h))
    shade.putalpha(Image.composite(g, Image.new("L", (w, h), 0), m))
    return Image.alpha_composite(tile, shade)


def dashed_curve(dr, p0, p1, p2, color, width=7, dash=22, gap=14):
    pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
           for t in [i / 400 for i in range(401)]]
    acc, on, seg = 0.0, True, [pts[0]]
    for a, b in zip(pts, pts[1:]):
        acc += math.dist(a, b); seg.append(b)
        if acc >= (dash if on else gap):
            if on:
                dr.line(seg, fill=BLACK, width=width + 6, joint="curve"); dr.line(seg, fill=color, width=width, joint="curve")
            on, acc, seg = not on, 0.0, [b]
    ang = math.atan2(p2[1] - pts[-12][1], p2[0] - pts[-12][0]); L = 34
    tri = [p2, (p2[0] - L * math.cos(ang - 0.5), p2[1] - L * math.sin(ang - 0.5)), (p2[0] - L * math.cos(ang + 0.5), p2[1] - L * math.sin(ang + 0.5))]
    dr.polygon(tri, fill=color, outline=BLACK, width=3)


def make(spec, hero, inset_img, cover):
    im = boost(cover(hero, *spec.get("crop", [0.5, 0.5, 1.0]))).convert("RGBA")
    # soft dark vignette on the left for the title and hook
    g = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(g)
    for x in range(W): gd.line([(x, 0), (x, H)], fill=int(max(0, 1 - x / 760) ** 1.4 * 150))
    im = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), im, g)
    dr = ImageDraw.Draw(im)
    # inset circle and dashed arrow
    ix, iy, ir = spec["inset"]; ix, iy, ir = ix * W, iy * H, ir * H
    cx, cy, z = spec.get("inset_crop", [0.5, 0.5, 2.0]); src = inset_img
    side = min(src.width, src.height) / z
    box = (int(cx * src.width - side / 2), int(cy * src.height - side / 2))
    box = (max(0, min(box[0], int(src.width - side))), max(0, min(box[1], int(src.height - side))))
    circ = boost(src.crop((box[0], box[1], int(box[0] + side), int(box[1] + side))).resize((int(2 * ir), int(2 * ir)), Image.LANCZOS)).convert("RGBA")
    mk = Image.new("L", circ.size, 0); ImageDraw.Draw(mk).ellipse([0, 0, circ.width - 1, circ.height - 1], fill=255)
    sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse([ix - ir + 6, iy - ir + 10, ix + ir + 6, iy + ir + 10], fill=180)
    im.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    im.paste(circ, (int(ix - ir), int(iy - ir)), mk); dr = ImageDraw.Draw(im)
    dr.ellipse([ix - ir - 4, iy - ir - 4, ix + ir + 4, iy + ir + 4], outline=BLACK, width=14)
    dr.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], outline=YEL, width=8)
    if spec.get("arrow_from"):
        ax, ay = spec["arrow_from"][0] * W, spec["arrow_from"][1] * H
        ang = math.atan2(ay - iy, ax - ix); ex, ey = ix + (ir + 14) * math.cos(ang), iy + (ir + 14) * math.sin(ang)
        mx, my = (ax + ex) / 2, min(ay, ey) - 90
        dashed_curve(dr, (ax, ay), (mx, my), (ex, ey), YEL)
    # title
    pre, main = spec["title"]; f1 = font(BI, 66); size = 112
    while size > 40 and f1.getlength(pre + " ") + font(BI, size).getlength(main) > 700: size -= 2
    f2 = font(BI, size); x, y = 34, 18
    dr = outlined(dr, (x, y + size - 66 - 4), pre, f1, WHITE, base=im)
    dr = outlined(dr, (x + f1.getlength(pre + " "), y), main, f2, YEL, base=im)
    # red swoosh under the title
    ty = y + size + 14; sw = brush((int(f1.getlength(pre + " ") + f2.getlength(main)) + 30, 16), RED, seed=7)
    im.alpha_composite(sw, (x - 6, int(ty))); dr = ImageDraw.Draw(im)
    # hook on a red brush banner
    lines = spec["hook"]; fs = [64, 96, 70]
    fonts = []
    for k, (t, c) in enumerate(lines):
        s = fs[min(k, 2)] if len(lines) == 3 else 80
        while s > 30 and font(BI, s).getlength(t) > 520: s -= 2
        fonts.append(font(BI, s))
    bh = int(sum(f.size * 1.05 for f in fonts) + 50); bw = int(max(f.getlength(t) for f, (t, _) in zip(fonts, lines)) + 100)
    ban = brush((bw, bh), RED, seed=11).rotate(3, expand=True, resample=Image.BICUBIC)
    bx, by = 10, int(ty + 34)
    im.alpha_composite(ban, (bx, by)); dr = ImageDraw.Draw(im)
    yy = by + 30
    for f, (t, c) in zip(fonts, lines):
        tx = bx + (ban.width - f.getlength(t)) / 2
        dr = outlined(dr, (tx, yy), t, f, COL.get(c, WHITE), base=im); yy += f.size * 1.05
    # question sticker
    q = spec["question"]; fq = font(XB, 35)
    words = q.split(" "); rows, cur = [], ""
    for wd in words:
        test = (cur + " " + wd).strip()
        if fq.getlength(test.replace("{", "").replace("}", "")) > 380 and cur: rows.append(cur); cur = wd
        else: cur = test
    rows.append(cur)
    sw_, sh_ = 440, int(len(rows) * 43 + 40)
    st = Image.new("RGBA", (sw_, sh_), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rectangle([6, 6, sw_ - 1, sh_ - 1], fill=(0, 0, 0, 160)); sd.rectangle([0, 0, sw_ - 7, sh_ - 7], fill=YEL + (255,))
    yy = 20; red = False
    for r in rows:
        xx = (sw_ - 7 - fq.getlength(r.replace("{", "").replace("}", ""))) / 2
        for part in r.replace("{", "\x00{").replace("}", "}\x00").split("\x00"):
            if not part: continue
            if part.startswith("{"): red = True; part = part[1:]
            if part.endswith("}"): txt, end = part[:-1], True
            else: txt, end = part, False
            sd.text((xx, yy), txt, font=fq, fill=RED if red else BLACK); xx += fq.getlength(txt)
            if end: red = False
        yy += 43
    st = st.rotate(-3, expand=True, resample=Image.BICUBIC)
    qx, qy = W - st.width - 70, H - st.height - 30
    im.alpha_composite(st, (qx, qy)); dr = ImageDraw.Draw(im)
    fqm = font(BI, 150)
    dr = outlined(dr, (W - 92, qy - 40), "?", fqm, RED, stroke=8, base=im)
    # watch to the end tag
    if spec.get("cta"):
        a, b = spec["cta"]; fa = font(BI, 44); fb = font(XB, 28)
        px, py = 26, H - 86
        dr.rounded_rectangle([px, py + 4, px + 80, py + 60], 16, fill=RED, outline=WHITE, width=3)
        dr.polygon([(px + 30, py + 16), (px + 30, py + 48), (px + 58, py + 32)], fill=WHITE)
        dr = outlined(dr, (px + 96, py + 2), a, fa, WHITE, stroke=5, base=im)
        dr = outlined(dr, (px + 104 + fa.getlength(a), py + 16), b, fb, WHITE, stroke=3, base=im)
    return im.convert("RGB")
