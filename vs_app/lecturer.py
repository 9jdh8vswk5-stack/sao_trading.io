"""Lecturer Mode: one consistent realistic character teaches every scene.

The character is the man from Thein's reference sheets (spiky black hair,
navy suit, white open-collar shirt, pocket square, watch, no tie). Gesture
poses (welcome, explaining, tablet, pointing_left, warning, counting,
summary, closing) plus the original sheet poses as fallbacks live in
assets/lecturer/; each .jpg has a
.jpg.b64 twin so the files can travel through text-only sync/push tools,
and the loader decodes whichever is present.

A heuristic planner assigns each scene a lecture template and pose, and
the frame renderer composites board + chart + character + caption at
1920x1080 design size (scaled to the pipeline resolution when asked).
Poses are stills with a subtle slow zoom; lipsync.py adds amplitude-driven
mouth movement on top (opens on speech energy, closes in pauses).
"""
import base64, hashlib, io, os, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from . import lipsync

DESIGN_W, DESIGN_H = 1920, 1080
LECTURER_NAME = "KIAN"
CHANNEL_NAME = "TENET TRADING ACADEMY"
TAGLINE = "Plan the trade. Trade the plan."
INTRO_TEXT = "Welcome to Tenet Trading Academy. I'm Kian. Plan the trade. Trade the plan."
INTRO_ASSET = "channel_intro"
# Lecturer visual styles. "cinematic" (default): full realistic studio
# scenes with Kian integrated, teaching text overlaid on the glass board.
# "panel": the older framed gray-background pose panel, still selectable.
STYLES = ("cinematic", "panel")
DEFAULT_STYLE = "cinematic"
CINEMATIC_SCENES = ("opening", "concept", "chart", "warning", "rule",
                    "concept_tablet", "summary", "closing")
def normalize_style(style):
    return style if style in STYLES else DEFAULT_STYLE
def cinematic_scene_key(plan):
    """Scene asset key for a plan; concept alternates explaining/tablet."""
    if plan.get("template") == "concept":
        return "concept_tablet" if plan.get("pose") == "tablet" else "concept"
    return plan.get("template") if plan.get("template") in CINEMATIC_SCENES else "concept"
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "lecturer")
TEMPLATES = ("opening", "concept", "chart", "warning", "rule", "summary", "closing")
POSE_FOR = {"opening": "welcome", "concept": "explaining", "chart": "pointing_left",
            "warning": "warning", "rule": "counting", "summary": "summary",
            "closing": "closing"}
# Later concept scenes alternate to the tablet pose so he does not freeze
# in one gesture for a whole chapter.
CONCEPT_POSES = ("explaining", "tablet")
# Original reference-sheet poses, used if a newer pose asset is missing.
FALLBACK_FOR = {"welcome": "front", "explaining": "speaking", "tablet": "speaking",
                "pointing": "speaking", "pointing_left": "speaking",
                "warning": "thinking", "counting": "natural",
                "summary": "confident", "closing": "confident"}
POSES = ("welcome", "explaining", "tablet", "pointing", "pointing_left", "warning",
         "counting", "summary", "closing",
         "front", "natural", "speaking", "thinking", "confident", "confident_fist")

NAVY_TOP, NAVY_BOT = (7, 12, 24), (13, 24, 48)
BOARD, BOARD_EDGE = (10, 18, 36), (46, 84, 140)
TEAL, AMBER, RED, GREEN = (45, 212, 191), (245, 185, 66), (248, 113, 113), (74, 222, 128)
WHITE, MUTED = (238, 243, 252), (150, 166, 196)
ACCENT_FOR = {"intro": AMBER, "opening": TEAL, "concept": TEAL, "chart": GREEN, "warning": RED,
              "rule": AMBER, "summary": TEAL, "closing": AMBER}
LABEL_FOR = {"intro": CHANNEL_NAME, "opening": "WELCOME", "concept": "CONCEPT", "chart": "CHART EXAMPLE",
             "warning": "COMMON MISTAKE", "rule": "THE RULE", "summary": "SUMMARY",
             "closing": "CLOSING"}

_WARNING = ("risk", "warning", "mistake", "never", "avoid", "danger", "loss", "lose",
            "blow up", "revenge", "overtrade", "overtrading", "fear", "greed", "panic")
_CHART = ("chart", "entry", "enter", "stop", "target", "support", "resistance", "price",
          "breakout", "trend", "candle", "level", "setup", "signal")
_RULE = ("rule", "tenet", "always", "must", "principle", "discipline", "plan the trade")

# ---------------- assets ----------------
_pose_cache = {}
def _read_pose_file(name):
    jpg = os.path.join(ASSET_DIR, name + ".jpg")
    b64 = jpg + ".b64"
    try:
        if os.path.exists(jpg):
            with Image.open(jpg) as im:
                return im.convert("RGB")
        if os.path.exists(b64):
            # CRLF / BOM / stray-whitespace proof: Windows git autocrlf
            # rewrites the .b64 text files, so strip everything that is
            # not base64 alphabet before decoding.
            raw = open(b64, "rb").read().decode("utf-8-sig", "ignore")
            cleaned = re.sub(r"[^A-Za-z0-9+/=]", "", raw)
            with Image.open(io.BytesIO(base64.b64decode(cleaned))) as im:
                return im.convert("RGB")
    except Exception:
        pass
    return None

def load_pose(name):
    """Pose still as RGB Image, from .jpg or its .jpg.b64 twin.

    A missing newer pose falls back to its reference-sheet pose so a
    partial asset folder still renders the same character.
    """
    if name not in POSES:
        name = "explaining"
    if name in _pose_cache:
        return _pose_cache[name]
    img = _read_pose_file(name)
    if img is None and name in FALLBACK_FOR:
        img = _read_pose_file(FALLBACK_FOR[name])
    if img is None:  # never crash a render over a missing asset
        img = Image.new("RGB", (600, 860), (90, 98, 112))
    _pose_cache[name] = img
    return img

_effective_cache = {}
def effective_pose(name):
    """Pose actually displayed (fallback sheet pose if the asset is missing)."""
    if name not in POSES:
        name = "explaining"
    if name not in _effective_cache:
        exists = (os.path.exists(os.path.join(ASSET_DIR, name + ".jpg")) or
                  os.path.exists(os.path.join(ASSET_DIR, name + ".jpg.b64")))
        _effective_cache[name] = name if exists else FALLBACK_FOR.get(name, name)
    return _effective_cache[name]

PANEL = (1136, 64, 1856, 892)  # character panel box at design size
def mouth_box(pose, size=(DESIGN_W, DESIGN_H)):
    """Mouth centre/radii in output pixels for a pose in the panel."""
    pose = effective_pose(pose)
    cx, cy, rx, ry = lipsync.MOUTH_ROI[pose]
    src = load_pose(pose)
    x0, y0, x1, y1 = PANEL; w, h = x1 - x0, y1 - y0
    if src.width > src.height:  # landscape gesture pose fitted to panel width
        fit_h = w * src.height / src.width
        px, py = x0 + cx * w, y0 + cy * fit_h
        prx, pry = rx * w, ry * fit_h
    else:  # portrait fallback, cover-cropped (mirrors _character_panel)
        scale = max(w / src.width, h / src.height)
        nw, nh = src.width * scale, src.height * scale
        crop_x = (nw - w) / 2
        crop_y = (nh - h) * (0.08 if pose == "front" else 0.18)
        px, py = x0 + cx * nw - crop_x, y0 + cy * nh - crop_y
        prx, pry = rx * nw, ry * nh
    sx, sy = size[0] / DESIGN_W, size[1] / DESIGN_H
    return px * sx, py * sy, prx * sx, pry * sy

_scene_cache = {}
def load_cinematic_scene(key):
    """Full studio scene still (jpg or .b64 twin); falls back safely."""
    if key not in CINEMATIC_SCENES:
        key = "concept"
    if key not in _scene_cache:
        img = _read_pose_file("cinematic_" + key)
        if img is None:  # partial pull: never crash, show the pose instead
            img = load_pose(POSE_FOR.get(key, "explaining"))
        _scene_cache[key] = img
    return _scene_cache[key]

# Cinematic crop: 1920x1280 scene -> 1920x1080 design, keeping hair,
# face and hands (only the desk/bottom is trimmed).
CINEMATIC_CROP_Y = 24
def cinematic_mouth_box(plan, size=(DESIGN_W, DESIGN_H)):
    """Mouth centre/radii in output pixels for a cinematic scene plan."""
    key = cinematic_scene_key(plan)
    cx, cy, rx, ry = lipsync.CINEMATIC_MOUTH_ROI[key]
    src = load_cinematic_scene(key)
    scale = max(DESIGN_W / src.width, DESIGN_H / src.height)
    nw, nh = src.width * scale, src.height * scale
    crop_x = (nw - DESIGN_W) / 2
    crop_y = min(CINEMATIC_CROP_Y, max(0.0, nh - DESIGN_H))
    px, py = cx * nw - crop_x, cy * nh - crop_y
    sx, sy = size[0] / DESIGN_W, size[1] / DESIGN_H
    return px * sx, py * sy, rx * nw * sx, ry * nh * sy

def asset_status():
    """(found, total, missing_names) — actually decodes every asset.

    Used at startup so a broken/partial pull warns loudly in the log
    instead of silently rendering a blank character panel.
    """
    names = list(POSES) + [INTRO_ASSET] + ["cinematic_" + k for k in CINEMATIC_SCENES]
    missing = [n for n in names if _read_pose_file(n) is None]
    return len(names) - len(missing), len(names), missing

def assets_ok():
    return asset_status()[2] == []

def intro_asset_ok():
    return (os.path.exists(os.path.join(ASSET_DIR, INTRO_ASSET + ".jpg")) or
            os.path.exists(os.path.join(ASSET_DIR, INTRO_ASSET + ".jpg.b64")))

_intro_cache = None
def load_intro():
    """Channel intro still (Kian + TENET TRADING ACADEMY), jpg or .b64 twin."""
    global _intro_cache
    if _intro_cache is None:
        _intro_cache = _read_pose_file(INTRO_ASSET)
        if _intro_cache is None:  # never crash a render over a missing asset
            _intro_cache = load_pose("welcome")
    return _intro_cache

def intro_plan():
    return {"template": "intro", "pose": "welcome", "title": CHANNEL_NAME,
            "kicker": LECTURER_NAME, "board_lines": [TAGLINE], "chunks": [INTRO_TEXT]}

# ---------------- fonts (Burmese-safe fallback) ----------------
_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
_font_cache = {}
def _has_my(s):
    return any("\u1000" <= c <= "\u109f" for c in (s or ""))
def _font_paths(bold, myanmar):
    if myanmar:
        yield os.path.join(_FONT_DIR, "NotoSansMyanmar-Regular.ttf")
        yield r"C:\Windows\Fonts\mmrtext.ttf"
        yield "/usr/share/fonts/truetype/noto/NotoSansMyanmar-Regular.ttf"
    fam = "InterDisplay" if bold else "Inter"
    yield os.path.join(_FONT_DIR, f"{fam}-{'Bold' if bold else 'Medium'}.otf")
    yield os.path.join(_FONT_DIR, f"{fam}-{'SemiBold' if bold else 'Regular'}.otf")
    if bold:
        yield r"C:\Windows\Fonts\segoeuib.ttf"; yield r"C:\Windows\Fonts\arialbd.ttf"
        yield "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    else:
        yield r"C:\Windows\Fonts\segoeui.ttf"; yield r"C:\Windows\Fonts\arial.ttf"
        yield "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(size, bold=False, text=""):
    size = max(10, int(size))
    key = (size, bold, _has_my(text))
    if key not in _font_cache:
        f = None
        for p in _font_paths(bold, key[2]):
            if os.path.exists(p):
                try:
                    f = ImageFont.truetype(p, size); break
                except Exception:
                    continue
        _font_cache[key] = f or ImageFont.load_default()
    return _font_cache[key]

def _wrap(text, fnt, maxw, max_lines=None):
    """Word wrap; long unspaced (Burmese) runs are hard-split by width."""
    lines = []
    for para in str(text or "").split("\n"):
        line = ""
        for word in para.split(" "):
            while fnt.getlength(word) > maxw and len(word) > 1:  # hard split
                cut = max(1, int(len(word) * maxw / max(1, fnt.getlength(word))))
                while cut > 1 and fnt.getlength(word[:cut]) > maxw:
                    cut -= 1
                if line:
                    lines.append(line); line = ""
                lines.append(word[:cut]); word = word[cut:]
            test = (line + " " + word).strip()
            if fnt.getlength(test) <= maxw or not line:
                line = test
            else:
                lines.append(line); line = word
        if line:
            lines.append(line)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" .") + "…"
    return lines

def _short(s, n):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"

# ---------------- planning ----------------
def board_lines(scene, limit=4):
    """Short key lines for the board: item heads first, else chunk sentences."""
    lines = []
    for it in scene.get("items") or []:
        head = it.get("head") if isinstance(it, dict) else it
        body = it.get("body") if isinstance(it, dict) else ""
        if head and str(head).strip():
            lines.append(_short(f"{head} — {body}" if body else head, 72))
    if not lines:
        for chunk in scene.get("chunks") or []:
            for sent in re.split(r"(?<=[.!?။])\s+", str(chunk)):
                if len(sent.strip()) >= 12:
                    lines.append(_short(sent, 72))
    if not lines and scene.get("heading"):
        lines = [_short(scene["heading"], 72)]
    out, seen = [], set()
    for ln in lines:
        if ln.lower() not in seen:
            seen.add(ln.lower()); out.append(ln)
        if len(out) >= limit:
            break
    return out

def _score(text, words):
    t = " " + re.sub(r"[^a-z0-9 ]+", " ", text.lower()) + " "
    return sum(1 for w in words if f" {w} " in t or f" {w}s " in t)

def classify(scene, index, total):
    """Template for one content scene. First teaches, last summarizes."""
    if total > 1 and index == total - 1:
        return "summary"
    text = " ".join([str(scene.get("heading", "")),
                     " ".join(str(c) for c in scene.get("chunks") or []),
                     " ".join(str(i.get("head", "")) if isinstance(i, dict) else str(i)
                              for i in scene.get("items") or [])])
    if scene.get("template") == "chart":
        return "chart"
    scores = {"warning": _score(text, _WARNING), "chart": _score(text, _CHART),
              "rule": _score(text, _RULE)}
    best = max(scores, key=scores.get)
    strong_warning = _score(text, ("never", "mistake", "warning", "avoid", "revenge")) >= 1
    if scores[best] >= 2 or (best == "warning" and strong_warning):
        return best
    return "concept"

def plan_scene(scene, index, total, kicker="", concept_index=0):
    template = classify(scene, index, total)
    pose = (CONCEPT_POSES[concept_index % len(CONCEPT_POSES)]
            if template == "concept" else POSE_FOR[template])
    title = _short(scene.get("heading") or scene.get("word") or "Key idea", 64)
    return {"template": template, "pose": pose, "title": title,
            "kicker": _short(kicker, 40), "board_lines": board_lines(scene),
            "chunks": list(scene.get("chunks") or [])}

def plan_script(script, scenes):
    """Plans aligned with pipeline scenes: [opening, *content, closing].

    Also annotates each content scene dict with its lecturer plan so the
    saved script JSON records template/pose/board lines.
    """
    plans = [{"template": "opening", "pose": POSE_FOR["opening"],
              "title": _short(script.get("title") or "Lecture", 80),
              "kicker": _short(script.get("kicker") or "LECTURE", 40),
              "board_lines": list(dict.fromkeys(
                  [_short(script.get("subtitle"), 72)] if script.get("subtitle") else [])) + [TAGLINE]
                  if _short(script.get("subtitle"), 72) != TAGLINE else [TAGLINE],
              "chunks": []}]
    concept_count = 0
    for i, sc in enumerate(scenes):
        plan = plan_scene(sc, i, len(scenes), script.get("kicker", ""), concept_count)
        if plan["template"] == "concept":
            concept_count += 1
        sc["lecturer"] = {"template": plan["template"], "pose": plan["pose"],
                          "board_lines": plan["board_lines"]}
        plans.append(plan)
    closing = [_short(l, 56) for l in (script.get("closing") or []) if str(l).strip()][:3]
    plans.append({"template": "closing", "pose": POSE_FOR["closing"],
                  "title": closing[0] if closing else "Thank you",
                  "kicker": _short(script.get("kicker") or "LECTURE", 40),
                  "board_lines": closing[1:] or ([_short(script.get("disclaimer"), 72)]
                                                  if script.get("disclaimer") else []),
                  "chunks": []})
    script["lecturer_mode"] = True
    return plans

# ---------------- rendering ----------------
def _background():
    img = Image.new("RGB", (DESIGN_W, DESIGN_H))
    d = ImageDraw.Draw(img)
    for y in range(DESIGN_H):
        f = y / DESIGN_H
        d.line([(0, y), (DESIGN_W, y)],
               fill=tuple(int(NAVY_TOP[i] * (1 - f) + NAVY_BOT[i] * f) for i in range(3)))
    glow = Image.new("L", (DESIGN_W, DESIGN_H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-500, -420, 900, 620], fill=70)
    gd.ellipse([1250, -300, 2250, 700], fill=55)
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    img = Image.composite(Image.new("RGB", img.size, (16, 52, 74)), img, glow)
    d = ImageDraw.Draw(img)
    for x in range(0, DESIGN_W, 120):
        d.line([(x, 0), (x, DESIGN_H)], fill=(16, 28, 52), width=1)
    for y in range(0, DESIGN_H, 120):
        d.line([(0, y), (DESIGN_W, y)], fill=(14, 25, 47), width=1)
    d.rectangle([0, DESIGN_H - 10, DESIGN_W, DESIGN_H], fill=TEAL)
    return img
_BG = None

def _cover(img, w, h, focus_y=0.22):
    """Resize+crop to fill w x h, keeping the face (upper part) in frame."""
    scale = max(w / img.width, h / img.height)
    nw, nh = max(w, int(img.width * scale)), max(h, int(img.height * scale))
    r = img.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = int((nh - h) * focus_y)
    return r.crop((x, y, x + w, y + h))

def _character_panel(img, pose, box, accent, template=""):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 8], 36, outline=accent + (160,), width=10)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    src = load_pose(pose)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], 32, fill=255)
    if src.width > src.height:
        # Landscape gesture poses (960x640): fit the whole pose so face and
        # hands survive, over a blurred darkened backdrop of itself; the
        # lower panel becomes his name plate instead of dead gray space.
        backdrop = _cover(src, w, h, focus_y=0.25).filter(ImageFilter.GaussianBlur(28))
        backdrop = Image.blend(backdrop, Image.new("RGB", (w, h), (8, 14, 28)), 0.72)
        panel = backdrop
        fit_h = int(w * src.height / src.width)
        panel.paste(src.resize((w, fit_h), Image.LANCZOS), (0, 0))
        pd = ImageDraw.Draw(panel, "RGBA")
        pd.line([(48, fit_h + 56), (w - 48, fit_h + 56)], fill=accent + (255,), width=5)
        label = LABEL_FOR.get(template, "")
        if label:
            pd.text((w / 2, fit_h + 128), label, font=font(44, True, label),
                    fill=WHITE + (255,), anchor="mm")
        plate_y = y1 - 118
    else:
        panel = _cover(src, w, h, focus_y=0.08 if pose == "front" else 0.18)
        plate_y = y1 - 78
    img.paste(panel, (x0, y0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 32, outline=accent + (255,), width=4)
    plate = f"{LECTURER_NAME}  ·  {CHANNEL_NAME}"
    f = font(26, True, plate)
    pw = f.getlength(plate) + 52
    px = x0 + (w - pw) / 2
    d.rounded_rectangle([px, plate_y, px + pw, plate_y + 54], 27,
                        fill=(6, 12, 24, 225), outline=accent + (255,), width=2)
    d.text((px + pw / 2, plate_y + 27), plate, font=f, fill=WHITE + (255,), anchor="mm")

def _candles(d, box, seed_text, progress):
    x0, y0, x1, y1 = box
    for i in range(1, 5):
        gy = y0 + (y1 - y0) * i / 5
        d.line([(x0, gy), (x1, gy)], fill=(26, 42, 72, 255), width=1)
    seed = int(hashlib.sha256(seed_text.encode()).hexdigest()[:8], 16)
    n, vals, v = 34, [], 0.30
    state = seed
    for i in range(n):  # deterministic rising series with pullbacks
        state = (1103515245 * state + 12345) % (2 ** 31)
        rnd = state / 2 ** 31
        v = max(0.08, min(0.94, v + 0.020 + (rnd - 0.47) * 0.13))
        vals.append(v)
    levels = [("Resistance", 0.86, RED), ("Support", 0.55, TEAL), ("Invalidation", 0.30, AMBER)]
    for label, frac, col in levels:
        ly = y1 - frac * (y1 - y0)
        for x in range(int(x0), int(x1 - 210), 26):
            d.line([(x, ly), (x + 15, ly)], fill=col + (200,), width=3)
        f = font(30, True, label)
        tw = f.getlength(label) + 36
        d.rounded_rectangle([x1 - tw, ly - 26, x1, ly + 26], 26,
                            fill=(10, 20, 38, 255), outline=col + (255,), width=2)
        d.text((x1 - tw / 2, ly), label, font=f, fill=WHITE + (255,), anchor="mm")
    shown = max(2, int(n * max(0.06, min(1.0, progress))))
    cw = (x1 - x0 - 230) / n
    prev = vals[0]
    for i in range(shown):
        close = vals[i]; open_ = prev; prev = close
        cx = x0 + (i + 0.5) * cw
        hi = max(open_, close) + 0.045; lo = min(open_, close) - 0.045
        Y = lambda f: y1 - f * (y1 - y0)
        col = GREEN if close >= open_ else RED
        d.line([(cx, Y(hi)), (cx, Y(lo))], fill=col + (255,), width=3)
        top, bot = Y(max(open_, close)), Y(min(open_, close))
        d.rectangle([cx - cw * 0.30, top, cx + cw * 0.30, max(bot, top + 5)], fill=col + (255,))
    d.text((x0, y1 + 34), "Illustrative chart — not real market data",
           font=font(26, False), fill=MUTED + (255,), anchor="lm")

def _board_content(d, plan, box, progress):
    x0, y0, x1, y1 = box
    template, accent = plan["template"], ACCENT_FOR[plan["template"]]
    lines = plan.get("board_lines") or []
    reveal = max(1, int(round(len(lines) * min(1.0, progress + 0.25)))) if lines else 0
    if template == "chart":
        _candles(d, (x0 + 10, y0 + 30, x1 - 10, y1 - 70), plan["title"], progress)
        return
    if template == "rule":
        quote = lines[0] if lines else plan["title"]
        f = font(64, True, quote)
        wrapped = _wrap("“" + quote + "”", f, x1 - x0 - 80, 4)
        y = (y0 + y1) / 2 - len(wrapped) * 42
        for ln in wrapped:
            d.text(((x0 + x1) / 2, y), ln, font=f, fill=WHITE + (255,), anchor="mm")
            y += 84
        rest = lines[1:3]
        for ln in rest:
            d.text(((x0 + x1) / 2, y + 30), _short(ln, 64), font=font(34, False, ln),
                   fill=MUTED + (255,), anchor="mm")
            y += 52
        return
    if template == "warning":
        cx, cy = x0 + 66, y0 + 66
        d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=RED + (255,))
        d.text((cx, cy + 2), "!", font=font(64, True), fill=(30, 8, 8, 255), anchor="mm")
    y = y0 + (150 if template == "warning" else 26)
    for i, ln in enumerate(lines[:reveal]):
        if template in ("summary", "closing"):
            d.ellipse([x0 + 6, y + 6, x0 + 58, y + 58], outline=accent + (255,), width=3)
            d.text((x0 + 32, y + 33), str(i + 1), font=font(32, True),
                   fill=accent + (255,), anchor="mm")
            tx = x0 + 86
        else:
            d.ellipse([x0 + 14, y + 22, x0 + 34, y + 42], fill=accent + (255,))
            tx = x0 + 62
        f = font(42, False, ln)
        wrapped = _wrap(ln, f, x1 - tx - 30, 2)
        for j, wl in enumerate(wrapped):
            d.text((tx, y + 32 + j * 52), wl, font=f, fill=WHITE + (255,), anchor="lm")
        y += max(92, len(wrapped) * 52 + 34)
        if y > y1 - 60:
            break

def _caption_bar(d, caption):
    f = font(40, False, caption)
    wrapped = _wrap(caption, f, 1560, 2)
    h = len(wrapped) * 52 + 34
    wmax = max(f.getlength(l) for l in wrapped) + 90
    x0, x1 = (DESIGN_W - wmax) / 2, (DESIGN_W + wmax) / 2
    y1, y0 = DESIGN_H - 36, DESIGN_H - 36 - h
    d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(4, 8, 18, 232),
                        outline=BOARD_EDGE + (255,), width=2)
    for i, ln in enumerate(wrapped):
        d.text((DESIGN_W / 2, y0 + 40 + i * 52), ln, font=f,
               fill=(245, 248, 255, 255), anchor="mm")

def _render_cinematic(plan, caption, bucket, captions):
    """Full-frame realistic studio scene + teaching text on the board.

    Kian is already integrated in the scene image (real light/shadows, no
    gray panel); a subtle dark glass overlay on the board area keeps the
    title/lines/chart readable over the faint chart behind it.
    """
    src = load_cinematic_scene(cinematic_scene_key(plan))
    scale = max(DESIGN_W / src.width, DESIGN_H / src.height)
    nw, nh = max(DESIGN_W, int(src.width * scale)), max(DESIGN_H, int(src.height * scale))
    resized = src.resize((nw, nh), Image.LANCZOS)
    crop_x = (nw - DESIGN_W) // 2
    crop_y = int(min(CINEMATIC_CROP_Y, max(0, nh - DESIGN_H)))
    img = resized.crop((crop_x, crop_y, crop_x + DESIGN_W, crop_y + DESIGN_H)).convert("RGBA")
    # gentle vignette/gradient so text + captions sit naturally
    shade = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(DESIGN_H - 260, DESIGN_H):
        sd.line([(0, y), (DESIGN_W, y)], fill=(2, 5, 12, int(120 * (y - (DESIGN_H - 260)) / 260)))
    img.alpha_composite(shade)
    accent = ACCENT_FOR[plan["template"]]
    board = (56, 56, 1088, 884)  # glass board area, left of Kian
    glass = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    gd.rounded_rectangle(board, 28, fill=(5, 11, 24, 172),
                         outline=(RED if plan["template"] == "warning" else accent) + (150,),
                         width=5 if plan["template"] == "warning" else 2)
    img.alpha_composite(glass)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([board[0] + 28, board[1] + 26, board[0] + 116, board[1] + 34], 4,
                        fill=accent + (255,))
    label = LABEL_FOR[plan["template"]]
    if plan["template"] == "opening":
        label = f"{CHANNEL_NAME}  ·  {label}"
    elif plan.get("kicker"):
        label = f"{plan['kicker'].upper()}  ·  {label}"
    d.text((board[0] + 48, board[1] + 76), label, font=font(30, True, label),
           fill=accent + (255,), anchor="lm")
    title_f = font(78 if plan["template"] == "opening" else 64, True, plan["title"])
    title_lines = _wrap(plan["title"], title_f, board[2] - board[0] - 96, 2)
    ty = board[1] + 150
    for ln in title_lines:
        d.text((board[0] + 48, ty), ln, font=title_f, fill=WHITE + (255,), anchor="lm")
        ty += 84
    d.line([(board[0] + 48, ty + 4), (board[0] + 300, ty + 4)], fill=accent + (255,), width=5)
    _board_content(d, plan, (board[0] + 48, ty + 44, board[2] - 48, board[3] - 32), bucket)
    # tasteful lower-third name plate, right side under Kian
    plate = f"{LECTURER_NAME}  ·  {CHANNEL_NAME}"
    f = font(25, True, plate)
    pw = f.getlength(plate) + 52
    px, py = DESIGN_W - 64 - pw, 884 - 58
    d.rounded_rectangle([px, py, px + pw, py + 52], 26,
                        fill=(5, 10, 20, 205), outline=accent + (220,), width=2)
    d.text((px + pw / 2, py + 26), plate, font=f, fill=WHITE + (255,), anchor="mm")
    if captions and caption:
        _caption_bar(d, caption)
    return img

_frame_cache = {}
def render_frame(plan, caption="", progress=1.0, size=(DESIGN_W, DESIGN_H), captions=True, mouth=0.0, style=DEFAULT_STYLE):
    """One lecturer frame. progress 0..1 reveals board lines / draws chart.

    mouth 0..1 is lip-sync openness; the cached base frame stays
    mouth-closed and the warp is applied to a copy, so animation never
    poisons the frame cache.
    """
    if plan.get("template") == "intro":
        return render_intro_frame(caption, progress, size, captions)
    style = normalize_style(style)
    bucket = round(max(0.0, min(1.0, progress)) * 20) / 20
    key = (style, plan["template"], plan["pose"], plan["title"], plan.get("kicker", ""),
           tuple(plan.get("board_lines") or []),
           caption if captions else "", bucket, size)
    box = (cinematic_mouth_box(plan, size) if style == "cinematic"
           else mouth_box(plan["pose"], size))
    if key in _frame_cache:
        base = _frame_cache[key].copy()
        if mouth and mouth >= 0.02:
            return lipsync.warp_mouth(base, *box, mouth)
        return base
    if style == "cinematic":
        out = _render_cinematic(plan, caption, bucket, captions).convert("RGB")
        if size != (DESIGN_W, DESIGN_H):
            out = out.resize(size, Image.LANCZOS)
        if len(_frame_cache) > 96:
            _frame_cache.clear()
        _frame_cache[key] = out
        if mouth and mouth >= 0.02:
            return lipsync.warp_mouth(out.copy(), *box, mouth)
        return out.copy()
    global _BG
    if _BG is None:
        _BG = _background()
    img = _BG.copy().convert("RGBA")
    d = ImageDraw.Draw(img)
    accent = ACCENT_FOR[plan["template"]]
    board = (64, 64, 1088, 892)
    d.rounded_rectangle(board, 30, fill=BOARD + (255,),
                        outline=(RED if plan["template"] == "warning" else BOARD_EDGE) + (255,),
                        width=5 if plan["template"] == "warning" else 3)
    d.rounded_rectangle([board[0], board[1], board[2], board[1] + 14], 7, fill=accent + (255,))
    label = LABEL_FOR[plan["template"]]
    if plan["template"] == "opening":
        label = f"{CHANNEL_NAME}  ·  {label}"
    elif plan.get("kicker"):
        label = f"{plan['kicker'].upper()}  ·  {label}"
    d.text((board[0] + 48, board[1] + 58), label, font=font(30, True, label),
           fill=accent + (255,), anchor="lm")
    title_f = font(76 if plan["template"] == "opening" else 62, True, plan["title"])
    title_lines = _wrap(plan["title"], title_f, board[2] - board[0] - 96, 2)
    ty = board[1] + 128
    for ln in title_lines:
        d.text((board[0] + 48, ty), ln, font=title_f, fill=WHITE + (255,), anchor="lm")
        ty += 82
    d.line([(board[0] + 48, ty + 6), (board[0] + 300, ty + 6)], fill=accent + (255,), width=5)
    _board_content(d, plan, (board[0] + 48, ty + 48, board[2] - 48, board[3] - 36), bucket)
    _character_panel(img, plan["pose"], PANEL, accent, plan["template"])
    if captions and caption:
        f = font(40, False, caption)
        wrapped = _wrap(caption, f, 1560, 2)
        h = len(wrapped) * 52 + 34
        wmax = max(f.getlength(l) for l in wrapped) + 90
        x0, x1 = (DESIGN_W - wmax) / 2, (DESIGN_W + wmax) / 2
        y1, y0 = DESIGN_H - 36, DESIGN_H - 36 - h
        d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(4, 8, 18, 232),
                            outline=BOARD_EDGE + (255,), width=2)
        for i, ln in enumerate(wrapped):
            d.text((DESIGN_W / 2, y0 + 40 + i * 52), ln, font=f,
                   fill=(245, 248, 255, 255), anchor="mm")
    out = img.convert("RGB")
    if size != (DESIGN_W, DESIGN_H):
        out = out.resize(size, Image.LANCZOS)
    if len(_frame_cache) > 96:
        _frame_cache.clear()
    _frame_cache[key] = out
    if mouth and mouth >= 0.02:
        return lipsync.warp_mouth(out.copy(), *box, mouth)
    return out.copy()

def render_intro_frame(caption="", progress=1.0, size=(DESIGN_W, DESIGN_H), captions=True):
    """Full-frame channel intro still with slow zoom handled by zoomed().

    The asset already carries the channel name, Kian and the tagline, so
    only the narration caption is composited on top.
    """
    img = _cover(load_intro(), DESIGN_W, DESIGN_H, focus_y=0.5).convert("RGBA")
    if captions and caption:
        d = ImageDraw.Draw(img)
        f = font(40, False, caption)
        wrapped = _wrap(caption, f, 1560, 2)
        h = len(wrapped) * 52 + 34
        wmax = max(f.getlength(l) for l in wrapped) + 90
        x0, x1 = (DESIGN_W - wmax) / 2, (DESIGN_W + wmax) / 2
        y1, y0 = DESIGN_H - 36, DESIGN_H - 36 - h
        d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(4, 8, 18, 232),
                            outline=BOARD_EDGE + (255,), width=2)
        for i, ln in enumerate(wrapped):
            d.text((DESIGN_W / 2, y0 + 40 + i * 52), ln, font=f,
                   fill=(245, 248, 255, 255), anchor="mm")
    out = img.convert("RGB")
    return out.resize(size, Image.LANCZOS) if size != (DESIGN_W, DESIGN_H) else out

def zoomed(frame_img, progress):
    """Subtle slow push-in so still poses feel alive (max +3.5%)."""
    z = 1.0 + 0.035 * max(0.0, min(1.0, progress))
    w, h = frame_img.size
    cw, ch = int(w / z), int(h / z)
    x, y = (w - cw) // 2, int((h - ch) * 0.42)
    return frame_img.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)

def preview_frame(script, size=(612, 344), style=DEFAULT_STYLE):
    """Opening frame thumbnail for the GUI preview panel."""
    scenes = [s for s in (script or {}).get("scenes", []) if isinstance(s, dict)]
    plans = plan_script(dict(script or {"title": "Your lecture"}),
                        [dict(s) for s in scenes] or [{"heading": "Key idea", "chunks": ["Welcome."]}])
    caption = ""
    if scenes and scenes[0].get("chunks"):
        caption = str(scenes[0]["chunks"][0])
    return render_frame(plans[1] if len(plans) > 2 else plans[0], caption, 1.0, size, style=style)
