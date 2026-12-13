"""World on Rails look: bright, punchy, sharp. Shared by the Shorts and long-video renderers.

Every shot is measured first. Hazy or dark footage gets its black and white points stretched
(auto levels, the same for all three channels so colours don't shift) and its midtones lifted
if it is still dark; then the house grade adds contrast and colour, and a sharpen pass follows.
"""
import subprocess
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

# house grade: a little brighter in the mids than before, clean S-curve, richer colour
GRADE = ("eq=contrast=1.12:saturation=1.28:gamma=1.03,"
         "curves=m='0/0 0.12/0.09 0.5/0.53 0.86/0.91 1/1'")
TARGET_MEAN = 0.44          # average brightness a shot is lifted towards when it is dark
MAX_LIFT = 1.30             # strongest midtone lift


def _levels(lum):
    """lum: array of 0..1 luminance samples. Returns (lo, hi, gamma)."""
    lo = float(np.percentile(lum, 0.5)); hi = float(np.percentile(lum, 99.6))
    lo = min(max(lo - 0.005, 0.0), 0.12)            # never crush more than a little
    hi = max(min(hi + 0.005, 1.0), 0.72)            # never blow out more than a little
    if lo < 0.025: lo = 0.0
    if hi > 0.97: hi = 1.0
    st = np.clip((lum - lo) / (hi - lo), 0, 1)
    m = float(np.median(st)); g = 1.0
    if 0.02 < m < TARGET_MEAN:                       # dark shot: lift the midtones
        g = min(MAX_LIFT, float(np.log(m) / np.log(TARGET_MEAN)))
    return lo, hi, g


def _lum(arr):
    a = arr.astype(np.float32) / 255.0
    return (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).ravel()


def clip_filter(path, start=0.0, dur=6.0, samples=6):
    """ffmpeg filter (ending in a comma, or empty) that normalises one clip section."""
    frames = []
    for k in range(samples):
        t = start + dur * (k + 0.5) / samples
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", "scale=320:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if r.stdout: frames.append(np.frombuffer(r.stdout, np.uint8).reshape(-1, 3))
    if not frames: return ""
    lo, hi, g = _levels(_lum(np.concatenate(frames)))
    f = ""
    if lo > 0 or hi < 1:
        f += f"colorlevels=rimin={lo:.3f}:gimin={lo:.3f}:bimin={lo:.3f}:rimax={hi:.3f}:gimax={hi:.3f}:bimax={hi:.3f},"
    if g > 1.01: f += f"eq=gamma={g:.3f},"
    return f


def photo(im):
    """Return a PIL photo normalised and graded to the house look (for stills drawn without ffmpeg)."""
    im = im.convert("RGB"); a = np.asarray(im)
    small = np.asarray(im.resize((320, max(1, int(320 * im.height / im.width)))))
    lo, hi, g = _levels(_lum(small))
    x = np.clip((a.astype(np.float32) / 255.0 - lo) / (hi - lo), 0, 1) ** (1.0 / g)
    # S-curve + contrast like GRADE
    x = np.interp(x, [0, 0.12, 0.5, 0.86, 1], [0, 0.09, 0.53, 0.91, 1])
    out = Image.fromarray((x * 255 + 0.5).astype(np.uint8))
    out = ImageEnhance.Color(out).enhance(1.25)
    return out.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
