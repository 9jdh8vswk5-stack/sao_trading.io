"""Dark Cinematic Explainer (DCE-1) renderer. Locked style tokens live here."""
import os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
BG_TOP, BG_BOT = (11, 18, 32), (17, 30, 56)
TEAL = (45, 212, 191); AMBER = (245, 185, 66); RED = (248, 113, 113); GREEN = (74, 222, 128)
WHITE = (232, 238, 249); MUTED = (143, 160, 191); PANEL = (22, 34, 60); EDGE = (46, 64, 104)
COLORS = {"teal": TEAL, "green": GREEN, "red": RED, "amber": AMBER, "muted": MUTED, "white": WHITE}
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
CAPTION_TOP = 586          # nothing but captions below this y

CTX = dict(ST={}, AD={}, B=[0, 1], SC=[], KINDS=[], CAPS=[], captions=True, LECTURER=None, LIP_SYNC=None, LECTURER_STYLE="cinematic")
def set_context(**kw): CTX.update(kw)

# ---------------- fonts ----------------
_f = {}
def has_my(s): return any("\u1000" <= c <= "\u109f" for c in (s or ""))
def _my_path():
    for p in (os.path.join(FONT_DIR, "NotoSansMyanmar-Regular.ttf"), r"C:\Windows\Fonts\mmrtext.ttf",
              "/usr/share/fonts/truetype/noto/NotoSansMyanmar-Regular.ttf"):
        if os.path.exists(p): return p
    return None
def myanmar_font_available(): return _my_path() is not None
def F(size, w="Medium", s=""):
    if s and has_my(s) and _my_path():
        key = ("my", size)
        if key not in _f: _f[key] = ImageFont.truetype(_my_path(), size)
        return _f[key]
    fam = "InterDisplay" if size >= 40 else "Inter"
    key = (size, w, fam)
    if key not in _f:
        bold = w in ("Bold", "SemiBold")
        candidates = [os.path.join(FONT_DIR, f"{fam}-{w}.otf"),
                      r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
                      r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
                      else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        for path in candidates:
            if os.path.exists(path):
                try:
                    _f[key] = ImageFont.truetype(path, size); break
                except Exception:
                    continue
        else:
            _f[key] = ImageFont.load_default()
    return _f[key]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ez(x): x = clamp(x); return 1 - (1 - x) ** 3
def T(at, s0):
    k, fr = at
    return s0 + fr if k == "@" else CTX["ST"][k] + fr * CTX["AD"][k]

# ---------------- background ----------------
def _make_bg():
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array(BG_TOP) * (1 - y) + np.array(BG_BOT) * y) * np.ones((1, W, 1))
    xx, yy = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
    glow = np.exp(-(((xx + 0.7) ** 2) * 1.2 + ((yy + 0.8) ** 2) * 1.6))[..., None] * np.array([8, 40, 48])
    vig = 1 - 0.35 * np.clip((xx ** 2 + yy ** 2) - 0.4, 0, 1)[..., None]
    return Image.fromarray(np.clip((img + glow) * vig, 0, 255).astype(np.uint8)).convert("RGBA")
BG = _make_bg()
def base(t):
    im = BG.copy(); d = ImageDraw.Draw(im); off = (t * 7) % 90
    for x in range(-90, W + 90, 90): d.line([(x - off, 0), (x - off, H)], fill=(22, 34, 58, 255), width=1)
    for y in range(60, H, 90): d.line([(0, y), (W, y)], fill=(20, 31, 54, 255), width=1)
    return im

# ---------------- text helpers ----------------
_NOBREAK = set(range(0x102B, 0x103F)) | {0x1056, 0x1057, 0x1058, 0x1059, 0x105E, 0x105F, 0x1060, 0x1062, 0x1063, 0x1064,
           0x1067, 0x1068, 0x1069, 0x106A, 0x106B, 0x106C, 0x106D, 0x1071, 0x1072, 0x1073, 0x1074, 0x1082, 0x1083,
           0x1084, 0x1085, 0x1086, 0x1087, 0x1088, 0x1089, 0x108A, 0x108B, 0x108C, 0x108D, 0x108F, 0x109A, 0x109B, 0x109C, 0x109D, 0x1039}
def _tokens(para):
    """Latin: split on spaces. Burmese has no spaces: split at syllable-ish boundaries (approximate)."""
    if not has_my(para): return para.split(" "), " "
    out, cur = [], ""
    for i, ch in enumerate(para):
        if cur and ord(ch) not in _NOBREAK and ch != " " and not cur.endswith("\u1039") and \
           (0x1000 <= ord(ch) <= 0x1021 or ord(ch) in (0x1025, 0x1027, 0x1029, 0x102A, 0x103F)):
            out.append(cur); cur = ""
        cur += ch
    if cur: out.append(cur)
    return out, ""
def wrap(s, font, maxw):
    lines = []
    for para in s.split("\n"):
        toks, sep = _tokens(para); line = ""
        for w in toks:
            test = (line + sep + w) if line else w
            if font.getlength(test) <= maxw: line = test
            else:
                if line: lines.append(line)
                line = w
        lines.append(line)
    return "\n".join(lines)
def text(d, x, y, s, size, col, w="Bold", maxw=None):
    f = F(size, w, s)
    if maxw: s = wrap(s, f, maxw)
    d.multiline_text((x, y), s, font=f, fill=col + (255,), anchor="mm", align="center", spacing=int(size * 0.22))

def _fit_head(head, hs, maxw, maxh):
    while True:
        f = F(hs, "Bold", head); wr = wrap(head, f, maxw); n = wr.count("\n") + 1
        if n * hs * 1.22 <= maxh or hs <= 18: return wr, hs, f
        hs -= 2
def card(d, e):
    x, y, w, h = e["x"], e["y"], e["w"], e["h"]; col = e.get("col", TEAL)
    d.rounded_rectangle([x - w // 2, y - h // 2, x + w // 2, y + h // 2], 14, fill=PANEL + (255,), outline=EDGE + (255,), width=2)
    d.rounded_rectangle([x - w // 2, y - h // 2 + 10, x - w // 2 + 6, y + h // 2 - 10], 3, fill=col + (255,))
    body = e.get("body"); inner_w = w - 50
    bh = 0; bwr = None; bf = None
    if body:
        bsz = 22
        while True:
            bf = F(bsz, "Medium", body); bwr = wrap(body, bf, inner_w); nb = bwr.count("\n") + 1; bh = nb * bsz * 1.25
            if bh <= (h - 24) * 0.45 or bsz <= 16: break
            bsz -= 2
    head, hs, hf = _fit_head(e["head"], e.get("hs", 32), inner_w, h - 24 - (bh + 10 if body else 0))
    hh = (head.count("\n") + 1) * hs * 1.22
    if body:
        tot = hh + 10 + bh; y0 = y - tot / 2
        d.multiline_text((x + 4, y0 + hh / 2), head, font=hf, fill=WHITE + (255,), anchor="mm", align="center", spacing=int(hs * 0.22))
        d.multiline_text((x + 4, y0 + hh + 10 + bh / 2), bwr, font=bf, fill=MUTED + (255,), anchor="mm", align="center", spacing=5)
    else:
        d.multiline_text((x + 4, y), head, font=hf, fill=WHITE + (255,), anchor="mm", align="center", spacing=int(hs * 0.22))
def chip(d, e):
    f = F(24, "SemiBold", e["t"]); w = f.getlength(e["t"]) + 44; x, y = e["x"], e["y"]; col = e.get("col", TEAL)
    d.rounded_rectangle([x - w / 2, y - 23, x + w / 2, y + 23], 23, fill=PANEL + (255,), outline=col + (255,), width=2)
    d.text((x, y), e["t"], font=f, fill=WHITE + (255,), anchor="mm")
def arrow(d, e, p=1.0):
    x1, y1, x2, y2 = e["x1"], e["y1"], e["x2"], e["y2"]; col = e.get("col", MUTED)
    d.line([(x1, y1), (x1 + (x2 - x1) * p, y1 + (y2 - y1) * p)], fill=col + (255,), width=4)
    if p > 0.95:
        ang = np.arctan2(y2 - y1, x2 - x1)
        for da in (2.6, -2.6): d.line([(x2, y2), (x2 + 16 * np.cos(ang + da), y2 + 16 * np.sin(ang + da))], fill=col + (255,), width=4)
def make_pts(anchors, n=140, seed=3, noise=0.012):
    xs = np.array([a[0] for a in anchors]); ys = np.array([a[1] for a in anchors]); g = np.linspace(0, 1, n)
    b = np.interp(g, xs, ys); r = np.random.default_rng(seed).normal(0, noise, n); r = np.convolve(r, np.ones(3) / 3, "same")
    return np.clip(b + r, 0.02, 0.98)
def chart(d, e, t, s0):
    x, y, w, h = e["x"], e["y"], e["w"], e["h"]; t0 = T(e["at"], s0); p = clamp((t - t0) / e["dur"])
    d.rounded_rectangle([x - 14, y - 14, x + w + 14, y + h + 14], 12, fill=(14, 23, 42, 255), outline=EDGE + (255,), width=2)
    for i in range(1, 5): d.line([(x, y + h * i / 5), (x + w, y + h * i / 5)], fill=(30, 44, 74, 255), width=1)
    pts = e["pts"]; n = len(pts); X = lambda i: x + i / (n - 1) * w; Y = lambda v: y + h - v * h
    k = p * (n - 1); i0 = int(k); line = [(X(i), Y(pts[i])) for i in range(i0 + 1)]
    if i0 < n - 1:
        fr = k - i0; line.append((X(i0 + fr), Y(pts[i0] + (pts[i0 + 1] - pts[i0]) * fr)))
    if len(line) > 1: d.line(line, fill=TEAL + (255,), width=4, joint="curve")
    hx, hy = line[-1]; d.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=TEAL + (255,), outline=WHITE + (255,), width=2)
    for fr, lab, col, at, pos in e.get("marks", []):
        if t >= T(at, s0) and p >= fr - 1e-3:
            i = int(round(fr * (n - 1))); mx, my = X(i), Y(pts[i])
            d.ellipse([mx - 9, my - 9, mx + 9, my + 9], fill=col + (255,), outline=WHITE + (255,), width=2)
            f = F(24, "SemiBold", lab); tw = f.getlength(lab) + 30; ly = my - 44 if pos == "up" else my + 44
            lx = min(max(mx, x + tw / 2), x + w - tw / 2)
            d.rounded_rectangle([lx - tw / 2, ly - 20, lx + tw / 2, ly + 20], 20, fill=PANEL + (255,), outline=col + (255,), width=2)
            d.text((lx, ly), lab, font=f, fill=WHITE + (255,), anchor="mm")
    if e.get("label"): d.text((x, y + h + 34), e["label"], font=F(20, "Medium", e["label"]), fill=MUTED + (255,), anchor="lm")
def bars(d, e, t, s0):
    x, y, w, h = e["x"], e["y"], e["w"], e["h"]; t0 = T(e["at"], s0); vals = e["vals"]; n = len(vals); bw = w / n * 0.62
    for i, v in enumerate(vals):
        a = ez((t - t0 - 0.12 * i) / 0.45) * v
        if a > 0:
            cx = x + (i + 0.5) * w / n; d.rounded_rectangle([cx - bw / 2, y + h - a * h, cx + bw / 2, y + h], 4, fill=e["col"] + (255,))
    d.line([(x, y + h), (x + w, y + h)], fill=EDGE + (255,), width=2)
def meter(d, e, t, s0):
    x, y, w, h = e["x"], e["y"], e["w"], e["h"]; t0 = T(e["at"], s0); p = ez((t - t0) / e["dur"]); v = e["a"] + (e["b"] - e["a"]) * p
    d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=(14, 23, 42, 255), outline=EDGE + (255,), width=2)
    col = tuple(int(RED[i] * v + GREEN[i] * (1 - v)) for i in range(3))
    d.rounded_rectangle([x + 4, y + 4, x + 4 + (w - 8) * v, y + h - 4], h // 2 - 4, fill=col + (255,))
    d.text((x, y - 18), e["label"], font=F(22, "SemiBold", e["label"]), fill=MUTED + (255,), anchor="ls")
    d.text((x, y + h + 26), "LOW", font=F(18, "SemiBold"), fill=MUTED + (255,), anchor="lm"); d.text((x + w, y + h + 26), "HIGH", font=F(18, "SemiBold"), fill=MUTED + (255,), anchor="rm")

SELF = {"chart", "bars", "meter", "strike", "arrow", "line"}
def draw_el(im, e, t, s0):
    k = e["k"]; t0 = T(e["at"], s0)
    if t < t0: return
    if k in SELF:
        d = ImageDraw.Draw(im)
        if k == "chart": chart(d, e, t, s0)
        elif k == "bars": bars(d, e, t, s0)
        elif k == "meter": meter(d, e, t, s0)
        elif k == "arrow": arrow(d, e, ez((t - t0) / 0.5))
        elif k == "strike":
            p = ez((t - t0) / 0.5)
            d.line([(e["x1"], e["y1"]), (e["x1"] + (e["x2"] - e["x1"]) * p, e["y1"] + (e["y2"] - e["y1"]) * p)], fill=RED + (255,), width=7)
        elif k == "line":
            p = ez((t - t0) / 0.8); d.line([(e["x1"], e["y1"]), (e["x1"] + (e["x2"] - e["x1"]) * p, e["y1"])], fill=e.get("col", TEAL) + (255,), width=e.get("wd", 3))
        return
    a = ez((t - t0) / 0.45)
    if a <= 0.01: return
    slide = int(18 * (1 - ez((t - t0) / 0.45)))
    if a >= 0.995: tgt = im; d = ImageDraw.Draw(im); lay = None
    else: lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if k == "text": text(d, e["x"], e["y"] + slide, e["s"], e["size"], e.get("col", WHITE), e.get("w", "Bold"), e.get("maxw"))
    elif k == "card": ee = dict(e); ee["y"] = e["y"] + slide; card(d, ee)
    elif k == "chip": ee = dict(e); ee["y"] = e["y"] + slide; chip(d, ee)
    if lay is not None:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a))); im.alpha_composite(lay)

def caption(im, t):
    for s, e, txt in CTX["CAPS"]:
        if s - 0.05 <= t <= e + 0.15:
            a = clamp(min((t - (s - 0.05)) / 0.15, ((e + 0.15) - t) / 0.15))
            f = F(30, "Medium", txt); wr = wrap(txt, f, 1020); lines = wr.split("\n"); h = len(lines) * 38 + 24
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            wmax = max(f.getlength(l) for l in lines) + 56; y1 = H - 34; y0 = y1 - h
            d.rounded_rectangle([640 - wmax / 2, y0, 640 + wmax / 2, y1], 16, fill=(6, 10, 20, 215))
            d.multiline_text((640, (y0 + y1) / 2), wr, font=f, fill=(240, 244, 252, 255), anchor="mm", align="center", spacing=8)
            if a < 0.995: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(lay); return

def frame(t, si):
    B = CTX["B"]; kind = CTX["KINDS"][si]; s0, s1 = B[si], B[si + 1]
    plans = CTX.get("LECTURER")
    if plans and si < len(plans):
        from . import lecturer as L
        cap = ""
        if kind in ("scene", "intro") and CTX["captions"]:
            cap = next((txt for cs, ce, txt in CTX["CAPS"] if cs - 0.05 <= t <= ce + 0.15), "")
        prog = clamp((t - s0) / max(0.1, s1 - s0))
        mouth = 0.0
        env = CTX.get("LIP_SYNC")
        if env is not None and len(env):
            from . import lipsync
            mouth = lipsync.openness_at(env, t, FPS)
        im = L.zoomed(L.render_frame(plans[si], cap, prog, (W, H), CTX["captions"], mouth=mouth, style=CTX.get("LECTURER_STYLE", "cinematic")), prog).convert("RGBA")
        if si == 0: a = clamp((s1 - t) / 0.35)
        elif si == len(CTX["KINDS"]) - 1: a = clamp((t - s0) / 0.35) * clamp((s1 - t) / 1.2)
        else: a = clamp(min((t - s0) / 0.35, (s1 - t) / 0.35))
        if a < 1: im = Image.blend(base(t), im, a)
        return im.convert("RGB")
    im = base(t)
    for e in CTX["SC"][si]: draw_el(im, e, t, s0)
    if kind == "scene" and CTX["captions"]: caption(im, t)
    if si == 0: a = clamp((s1 - t) / 0.35)
    elif si == len(CTX["KINDS"]) - 1: a = clamp((t - s0) / 0.35) * clamp((s1 - t) / 1.2)
    else: a = clamp(min((t - s0) / 0.35, (s1 - t) / 0.35))
    if a < 1: im = Image.blend(base(t), im, a)
    return im.convert("RGB")

def render_scene(si, path, ffmpeg_exe, cancel=None, tick=None):
    B = CTX["B"]; f0, f1 = round(B[si] * FPS), round(B[si + 1] * FPS)
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    p = subprocess.Popen([ffmpeg_exe, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS), path],
        stdin=subprocess.PIPE, **kw)
    try:
        for fi in range(f0, f1):
            if cancel is not None and cancel.is_set(): break
            p.stdin.write(frame(fi / FPS, si).tobytes())
            if tick and (fi - f0) % 12 == 0: tick((fi - f0) / max(1, f1 - f0))
    finally:
        try: p.stdin.close()
        except Exception: pass
        p.wait()
    return f1 - f0
