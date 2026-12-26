"""Scene templates. Gemini only chooses a template and fills in text; layout stays fixed (DCE-1)."""
from . import engine as E
from .engine import COLORS, TEAL, GREEN, RED, AMBER, WHITE, MUTED

TEMPLATES = ("bigword", "cards", "chips", "compare", "flow", "chart", "list")

def col(name, default=TEAL): return COLORS.get(str(name or "").lower(), default)
def s(v, n=80): v = " ".join(str(v or "").split()); return v if len(v) <= n else v[: n - 1].rstrip() + "…"

def tx(at, x, y, t, size, c=WHITE, w="Bold", **kw): return dict(k="text", at=at, x=x, y=y, s=t, size=size, col=c, w=w, **kw)
def cd(at, x, y, w, h, head, body=None, c=TEAL, **kw): return dict(k="card", at=at, x=x, y=y, w=w, h=h, head=head, body=body or None, col=c, **kw)
def ch(at, x, y, t, c=TEAL): return dict(k="chip", at=at, x=x, y=y, t=t, col=c)
def ar(at, x1, y1, x2, y2): return dict(k="arrow", at=at, x1=x1, y1=y1, x2=x2, y2=y2, col=MUTED)

def spread(n, keys):
    """Reveal n items across the scene's spoken chunks, one chunk at a time."""
    m = len(keys); out = []; used = {}
    for i in range(n):
        ci = min(m - 1, int(i * m / n)) if n else 0
        j = used.get(ci, 0); used[ci] = j + 1
        out.append((keys[ci], min(0.2 + 0.28 * j, 0.85)))
    return out

def clean_scene(sc):
    """Validate/normalise one scene dict from the AI. Returns None if unusable."""
    if not isinstance(sc, dict): return None
    chunks = [s(c, 400) for c in (sc.get("chunks") or []) if str(c).strip()]
    if not chunks: return None
    t = sc.get("template") if sc.get("template") in TEMPLATES else "cards"
    out = dict(sc); out["template"] = t; out["chunks"] = chunks
    out["heading"] = s(sc.get("heading"), 60)
    items = []
    for it in (sc.get("items") or []):
        if isinstance(it, str): it = {"head": it}
        if isinstance(it, dict) and str(it.get("head", "")).strip():
            items.append({"head": s(it.get("head"), 60), "body": s(it.get("body"), 70), "color": it.get("color", "teal")})
    out["items"] = items
    return out

def build(sc, keys):
    t = sc["template"]; items = sc["items"]; head = sc.get("heading", ""); els = []
    k0 = keys[0]
    def heading(y=100, size=50):
        if head: els.append(tx((k0, 0.0), 640, y, head, size if len(head) < 34 else 40))
    foot = s(sc.get("footer"), 80)
    def footer(at, y=480, size=34):
        if foot: els.append(tx(at, 640, y, foot, size, MUTED, "SemiBold", maxw=1000))

    if t == "bigword":
        word = s(sc.get("word") or head, 40); sub = s(sc.get("sub"), 80); kick = s(sc.get("kicker"), 40)
        size = 150 if len(word) <= 6 else 110 if len(word) <= 10 else 80 if len(word) <= 16 else 60
        slots = spread(2 + (1 if items else 0), keys)
        if kick: els.append(tx((k0, 0.0), 640, 110, kick, 26, TEAL, "SemiBold"))
        els.append(tx(slots[0], 640, 270, word, size, col(sc.get("color"), TEAL), maxw=1100))
        if sub: els.append(tx(slots[1], 640, 395, sub, 38, MUTED, "SemiBold", maxw=1000))
        if items: els.append(cd(slots[2], 640, 500, 820, 90, items[0]["head"], items[0]["body"] or None, col(items[0]["color"], AMBER), hs=28))
    elif t == "cards":
        heading(); n = min(3, len(items)) or 1; items = items[:3] or [{"head": head or "…", "body": "", "color": "teal"}]
        pos = {1: [(640, 760)], 2: [(340, 480), (940, 480)], 3: [(220, 340), (640, 340), (1060, 340)]}[n]
        slots = spread(n + (1 if foot else 0), keys)
        for i, it in enumerate(items):
            els.append(cd(slots[i], pos[i][0], 300, pos[i][1], 150, it["head"], it["body"] or None, col(it["color"], [TEAL, AMBER, GREEN][i])))
        if foot: footer(slots[n])
    elif t == "chips":
        heading(100, 46); chips = items[:4]; n = len(chips)
        slots = spread(n + 1, keys)
        xs = {1: [640], 2: [440, 840], 3: [320, 640, 960], 4: [230, 480, 800, 1050]}.get(n, [640])
        for i, it in enumerate(chips): els.append(ch(slots[i], xs[i], 250, it["head"], col(it["color"], TEAL)))
        if foot: els.append(cd(slots[n], 640, 420, 820, 100, foot, None, AMBER, hs=30))
    elif t == "compare":
        L, R = (items + [{}, {}])[:2]
        ll, rl = s(sc.get("left_label"), 24) or "YES", s(sc.get("right_label"), 24) or "NO"
        k_r = keys[min(1, len(keys) - 1)]
        els += [tx((k0, 0.0), 340, 115, ll.upper(), 24, GREEN, "SemiBold"), tx((k_r, 0.0), 940, 115, rl.upper(), 24, RED, "SemiBold"),
                cd((k0, 0.2), 340, 250, 480, 150, L.get("head", ""), L.get("body") or None, GREEN),
                cd((k_r, 0.1), 940, 250, 480, 150, R.get("head", ""), R.get("body") or None, RED)]
        shapes = {"steady": [0.3, 0.38, 0.45, 0.52, 0.6, 0.68], "spike": [0.03, 0.03, 1.0, 0.03, 0.03, 0.03], "falling": [0.7, 0.6, 0.5, 0.4, 0.3, 0.2]}
        if sc.get("bars_left") in shapes: els.append(dict(k="bars", at=(k0, 0.6), x=190, y=370, w=300, h=130, vals=shapes[sc["bars_left"]], col=GREEN))
        if sc.get("bars_right") in shapes: els.append(dict(k="bars", at=(k_r, 0.35), x=790, y=370, w=300, h=130, vals=shapes[sc["bars_right"]], col=RED))
        if sc.get("strike_right"): els.append(dict(k="strike", at=(k_r, 0.75), x1=700, y1=250, x2=1180, y2=250))
    elif t == "flow":
        heading(100, 46); nodes = items[:3]; n = max(2, len(nodes))
        while len(nodes) < n: nodes.append({"head": "…", "body": "", "color": "teal"})
        xs, w = ({2: ([360, 920], 400), 3: ([220, 640, 1060], 320)})[n]
        slots = spread(n + (1 if foot else 0), keys); cs = [TEAL, AMBER, GREEN]
        for i, it in enumerate(nodes):
            els.append(cd(slots[i], xs[i], 290, w, 140, it["head"], it["body"] or None, col(it["color"], cs[i]), hs=28))
            if i: els.append(ar(slots[i], xs[i - 1] + w // 2 + 10, 290, xs[i] - w // 2 - 10, 290))
        if foot: footer(slots[n], 470)
    elif t == "chart":
        heading(70, 42)
        shape = {"rise": [(0, .4), (.4, .45), (.6, .55), (1, .88)], "fall": [(0, .8), (.4, .7), (.7, .4), (1, .15)],
                 "volatile": [(0, .5), (.12, .58), (.2, .45), (.35, .88), (.45, .62), (.55, .7), (.72, .15), (.82, .4), (1, .55)],
                 "recovery": [(0, .6), (.3, .5), (.5, .15), (.75, .5), (1, .85)]}.get(sc.get("shape"), None) or \
                [(0, .5), (.12, .58), (.2, .45), (.35, .88), (.45, .62), (.55, .7), (.72, .15), (.82, .4), (1, .55)]
        pts = E.make_pts(shape, seed=5)
        marks = []; ms = (sc.get("marks") or [])[:2]; slots = spread(len(ms), keys) if ms else []
        fr_pick = {"rise": [(0.55, "up"), (1.0, "down")], "fall": [(0.3, "up"), (1.0, "down")], "volatile": [(0.35, "up"), (0.72, "down")], "recovery": [(0.5, "down"), (1.0, "up")]}
        picks = fr_pick.get(sc.get("shape"), fr_pick["volatile"])
        for i, m in enumerate(ms):
            fr, pos = picks[i]; marks.append((fr, s(m.get("label") if isinstance(m, dict) else m, 30), col(m.get("color") if isinstance(m, dict) else "teal"), slots[i], pos))
        total = sum(E.CTX["AD"][k] for k in keys)
        els.append(dict(k="chart", at=(k0, 0.02), x=150, y=120, w=980, h=340, pts=pts, dur=max(2.0, 0.9 * total),
                        label=s(sc.get("chart_label") or "Illustrative — not real data", 70), marks=marks))
    elif t == "list":
        heading(100, 46); its = items[:4]; slots = spread(len(its) + (1 if foot else 0), keys)
        pos = [(340, 250), (940, 250), (340, 380), (940, 380)]
        for i, it in enumerate(its): els.append(cd(slots[i], pos[i][0], pos[i][1], 520, 100, it["head"], it["body"] or None, col(it["color"], TEAL), hs=26))
        if foot: els.append(cd(slots[len(its)], 640, 500, 900, 90, foot, None, GREEN, hs=28))
    return els

def title_scene(script):
    title = s(script.get("title"), 90) or "Untitled"; sub = s(script.get("subtitle"), 80); kick = s(script.get("kicker"), 40).upper()
    size = 64
    while True:
        f = E.F(size, "Bold", title); wr = E.wrap(title, f, 1040); n = wr.count("\n") + 1
        if n <= 2 or size <= 40: break
        size -= 4
    hh = n * size * 1.22; yt = 300; yl = yt + hh / 2 + 26
    els = []
    if kick: els.append(dict(k="text", at=("@", 0.4), x=640, y=yt - hh / 2 - 40, s=kick, size=26, col=TEAL, w="SemiBold"))
    els.append(dict(k="text", at=("@", 0.9), x=640, y=yt, s=title, size=size, col=WHITE, w="Bold", maxw=1040))
    els.append(dict(k="line", at=("@", 1.6), x1=420, y1=yl, x2=860, y2=yl, col=TEAL, wd=3))
    if sub: els.append(dict(k="text", at=("@", 2.1), x=640, y=yl + 54, s=sub, size=36, col=MUTED, w="Medium", maxw=1040))
    return els

def outro_scene(script, disclaimer=""):
    lines = [s(l, 40) for l in (script.get("closing") or []) if str(l).strip()][:3] or [s(script.get("title"), 40)]
    ys = {1: [330], 2: [260, 370], 3: [210, 320, 430]}[len(lines)]; cs = [TEAL, WHITE, MUTED]; els = []
    for i, l in enumerate(lines): els.append(dict(k="text", at=("@", 0.5 + i * 1.0), x=640, y=ys[i], s=l, size=84 if i < 2 else 60, col=cs[i], w="Bold", maxw=1100))
    dis = s(disclaimer or script.get("disclaimer"), 120)
    if dis: els.append(dict(k="text", at=("@", 3.6), x=640, y=640, s=dis, size=22, col=MUTED, w="Regular", maxw=1100))
    return els
