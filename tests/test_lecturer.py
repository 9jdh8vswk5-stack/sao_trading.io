"""Lecturer Mode tests: planner, frame rendering, flag round-trips.

Run: python tests/test_lecturer.py   (no display, voice model or API key needed)
"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from vs_app import lecturer as L, jobs as J
from vs_app.settings import Settings

SCRIPT = {"title": "The Tenets", "kicker": "CHAPTER 24",
          "subtitle": "Plan the trade. Trade the plan.",
          "closing": ["Trade the plan.", "See you next chapter."]}
SCENES = [
    {"heading": "Why a plan comes first",
     "items": [{"head": "Decide before the market opens"}],
     "chunks": ["Every successful trader starts with a plan."]},
    {"heading": "Reading the chart",
     "items": [{"head": "Entry near support"}],
     "chunks": ["Price holds above support; place the stop below invalidation and target resistance."]},
    {"heading": "The revenge trap",
     "items": [{"head": "Never chase a loss"}],
     "chunks": ["The biggest mistake is revenge trading. Avoid it."]},
    {"heading": "The tenet",
     "items": [{"head": "Plan the trade, trade the plan"}],
     "chunks": ["This rule you must always follow with discipline."]},
    {"heading": "Remember",
     "items": [{"head": "Plan"}, {"head": "Respect the stop"}],
     "chunks": ["Remember the plan and the stop."]},
]

def test_planner_templates_and_poses():
    scenes = [dict(s) for s in SCENES]
    plans = L.plan_script(dict(SCRIPT), scenes)
    templates = [p["template"] for p in plans]
    assert templates == ["opening", "concept", "chart", "warning", "rule", "summary", "closing"], templates
    assert [p["pose"] for p in plans] == ["welcome", "explaining", "pointing_left",
                                          "warning", "counting", "summary", "closing"]
    # later concept scenes alternate explaining -> tablet -> explaining
    many = [{"heading": f"Idea {i}", "chunks": ["A calm explanation of the idea."]}
            for i in range(4)]
    poses = [p["pose"] for p in L.plan_script(dict(SCRIPT), many)[1:-1]]
    assert poses == ["explaining", "tablet", "explaining", "summary"], poses
    for sc, plan in zip(scenes, plans[1:-1]):   # script JSON annotation
        assert sc["lecturer"]["template"] == plan["template"]
        assert sc["lecturer"]["pose"] == plan["pose"]
        assert sc["lecturer"]["board_lines"] == plan["board_lines"]
    print("planner templates + poses OK")

def test_board_lines_limits():
    scene = {"heading": "H", "items": [{"head": f"Point {i} " + "x" * 90} for i in range(9)],
             "chunks": ["Unused."]}
    lines = L.board_lines(scene)
    assert len(lines) == 4 and all(len(l) <= 72 for l in lines), lines
    scene2 = {"chunks": ["First sentence here for the board. Second sentence also long enough. Third one too."]}
    assert len(L.board_lines(scene2)) == 3
    print("board line limits OK")

def test_frame_rendering_all_templates():
    assert L.assets_ok(), "lecturer pose assets missing"
    for template in L.TEMPLATES:
        plan = {"template": template, "pose": L.POSE_FOR[template],
                "title": "Reading the chart and the plan", "kicker": "CHAPTER 24",
                "board_lines": ["Plan the trade, trade the plan", "Respect the stop loss",
                                "Review every single trade in your journal"]}
        img = L.render_frame(plan, "A tenet is a rule you follow before emotion takes over.", 0.85)
        assert img.size == (1920, 1080), (template, img.size)
        small = L.render_frame(plan, "Caption", 0.5, size=(1280, 720))
        assert small.size == (1280, 720)
        zoomed = L.zoomed(small, 1.0)
        assert zoomed.size == (1280, 720)
    # long / Burmese captions must not crash wrapping
    plan = {"template": "concept", "pose": "explaining", "title": "Test", "kicker": "",
            "board_lines": ["x" * 300]}
    L.render_frame(plan, "မြန်မာဘာသာ စာတန်းထိုး " * 12, 1.0)
    print("frame rendering (all templates, 1920x1080) OK")

def test_pose_assets_load():
    for pose in L.POSES:
        img = L.load_pose(pose)
        assert img.width > 100 and img.height > 100, pose
    # every template's primary pose has a fallback sheet pose behind it
    for template, pose in L.POSE_FOR.items():
        assert pose in L.POSES and L.FALLBACK_FOR[pose] in L.POSES, template
    # a missing newer pose falls back instead of crashing / gray box
    import vs_app.lecturer as mod
    real_dir, mod.ASSET_DIR = mod.ASSET_DIR, tempfile.mkdtemp()
    mod._pose_cache.clear()
    try:
        img = mod.load_pose("welcome")   # nothing there at all: still safe
        assert img.width > 100
    finally:
        mod.ASSET_DIR = real_dir
        mod._pose_cache.clear()
    print("pose assets OK")

def test_channel_identity_and_intro_frame():
    assert L.LECTURER_NAME == "KIAN"
    assert L.CHANNEL_NAME == "TENET TRADING ACADEMY"
    assert L.TAGLINE == "Plan the trade. Trade the plan."
    assert L.INTRO_TEXT == "Welcome to Tenet Trading Academy. I'm Kian. Plan the trade. Trade the plan."
    assert L.intro_asset_ok(), "channel intro asset missing"
    assert L.load_intro().width > 1000
    img = L.render_frame(L.intro_plan(), L.INTRO_TEXT, 0.5, size=(1280, 720))
    assert img.size == (1280, 720)
    plans = L.plan_script(dict(SCRIPT), [dict(SCENES[0])])
    assert L.TAGLINE in plans[0]["board_lines"], plans[0]
    src = open(os.path.join(os.path.dirname(__file__), "..", "vs_app", "lecturer.py"),
               encoding="utf-8").read()
    assert "YOUR LECTURER" not in src
    assert 'plate = f"{LECTURER_NAME}' in src
    print("channel identity + intro frame OK")

def test_intro_segment_timing():
    """Intro prepended, narration/SRT offset, toggle off = no intro."""
    import io, types
    import numpy as np, soundfile as sf
    from vs_app import pipeline, audio as A
    class FakeModels:
        def __init__(self): self.texts = []
        def generate_content(self, model, contents, config=None):
            text = contents[0]["parts"][0]["text"]; self.texts.append(text)
            dur = max(0.6, len(text.split()) * 0.32)
            t = np.arange(int(dur * A.SR)) / A.SR
            a = (0.25 * np.sin(2 * np.pi * 140 * t)).astype(np.float32)
            buf = io.BytesIO(); sf.write(buf, a, A.SR, format="WAV", subtype="PCM_16")
            part = types.SimpleNamespace(inline_data=types.SimpleNamespace(data=buf.getvalue()))
            return types.SimpleNamespace(candidates=[types.SimpleNamespace(
                content=types.SimpleNamespace(parts=[part]))])
    class FakeClient:
        def __init__(self): self.models = FakeModels()
    script = {"title": "Intro Timing", "kicker": "CHAPTER 1",
              "scenes": [{"heading": "The plan", "items": [{"head": "Plan first"}],
                          "chunks": ["Every trader needs a plan."]}]}
    out = tempfile.mkdtemp()
    st = Settings(); st.tts_provider = "gemini"; st.gemini_api_key = "x"
    fake = FakeClient()
    res = pipeline.build_video(st, dict(script, scenes=[dict(script["scenes"][0])]), out,
                               client=fake, log=lambda m: None,
                               lecturer_mode=True, channel_intro=True)
    assert res["ok"], res
    assert fake.models.texts[0] == L.INTRO_TEXT, fake.models.texts
    srt = open(res["srt"], encoding="utf-8").read()
    assert L.INTRO_TEXT in srt.split("\n\n")[0], srt[:200]
    assert "00:00:00,400" in srt, srt[:200]
    # chapter narration starts after intro (~5s) + title (5s)
    assert "00:00:1" in srt.split("\n\n")[1], srt
    saved = json.load(open(res["script"], encoding="utf-8"))
    assert saved["channel_intro"]["lecturer"] == "KIAN"
    # toggle off: no intro chunk, narration at title offset only
    fake2 = FakeClient(); out2 = tempfile.mkdtemp()
    res2 = pipeline.build_video(st, dict(script, scenes=[dict(script["scenes"][0])]), out2,
                                client=fake2, log=lambda m: None,
                                lecturer_mode=True, channel_intro=False)
    assert res2["ok"] and L.INTRO_TEXT not in fake2.models.texts
    assert res["seconds"] > res2["seconds"] + 3, (res["seconds"], res2["seconds"])
    print("intro segment prepended + timing offset OK")

def test_flag_roundtrips():
    tmp = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp
    s = Settings(); s.lecturer_mode = True; s.channel_intro = False; s.save()
    loaded = Settings.load()
    assert loaded.lecturer_mode is True and loaded.channel_intro is False
    assert Settings().channel_intro is True   # default ON
    path = os.path.join(tmp, "jobs.json")
    store = J.JobStore(path)
    store.add(J.Job(title="Lecture", lecturer_mode=True, channel_intro=False))
    store.add(J.Job(title="Plain"))
    again = J.JobStore(path)
    assert [j.lecturer_mode for j in again.jobs] == [True, False]
    assert [j.channel_intro for j in again.jobs] == [False, True]
    raw = json.load(open(path, encoding="utf-8"))
    assert raw[0]["lecturer_mode"] is True
    print("settings + job lecturer flag round-trip OK")

def test_b64_only_crlf_assets_and_default_on():
    """Fresh Windows clone: only .jpg.b64 files, CRLF endings (autocrlf)."""
    import shutil
    import vs_app.lecturer as mod
    tmp = tempfile.mkdtemp()
    for name in list(mod.POSES) + [mod.INTRO_ASSET] + ["cinematic_" + k for k in mod.CINEMATIC_SCENES]:
        src = os.path.join(mod.ASSET_DIR, name + ".jpg.b64")
        data = open(src, "rb").read().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        open(os.path.join(tmp, name + ".jpg.b64"), "wb").write(b"\xef\xbb\xbf" + data)
    real_dir, mod.ASSET_DIR = mod.ASSET_DIR, tmp
    mod._pose_cache.clear(); mod._effective_cache.clear(); mod._scene_cache.clear(); mod._frame_cache.clear(); mod._intro_cache = None
    try:
        found, total, missing = mod.asset_status()
        assert missing == [] and found == total, (found, total, missing)
        for pose in mod.POSES:
            img = mod.load_pose(pose)
            assert img.width > 100 and img.height > 100, pose
            assert mod.effective_pose(pose) == pose, pose
        assert mod.load_intro().width > 1000
        img = mod.preview_frame({"title": "T", "scenes": []}, (306, 172))
        assert img.size == (306, 172)
    finally:
        mod.ASSET_DIR = real_dir
        mod._pose_cache.clear(); mod._effective_cache.clear(); mod._scene_cache.clear(); mod._frame_cache.clear(); mod._intro_cache = None
        shutil.rmtree(tmp, ignore_errors=True)
    # Lecturer Mode defaults ON; old settings migrate ON once, then respect off
    assert Settings().lecturer_mode is True
    tmp2 = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp2
    os.makedirs(os.path.join(tmp2, "VideoStudio"), exist_ok=True)
    with open(os.path.join(tmp2, "VideoStudio", "settings.json"), "w") as f:
        json.dump({"lecturer_mode": False}, f)   # pre-Lecturer saved settings
    assert Settings.load().lecturer_mode is True  # one-time migration
    s = Settings.load(); s.lecturer_mode = False; s.lecturer_default_applied = True; s.save()
    assert Settings.load().lecturer_mode is False  # explicit off respected
    print("b64-only CRLF assets + Lecturer default ON OK")

def test_cinematic_style_default_migration_and_render():
    from vs_app import lipsync
    assert L.DEFAULT_STYLE == "cinematic" and Settings().lecturer_style == "cinematic"
    assert J.Job().lecturer_style == "cinematic"
    # existing users (panel-era settings) migrate to cinematic once,
    # then an explicit Panel choice is respected
    tmp = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp
    os.makedirs(os.path.join(tmp, "VideoStudio"), exist_ok=True)
    with open(os.path.join(tmp, "VideoStudio", "settings.json"), "w") as f:
        json.dump({"lecturer_mode": True, "lecturer_default_applied": True}, f)
    assert Settings.load().lecturer_style == "cinematic"
    s = Settings.load(); s.lecturer_style = "panel"; s.cinematic_default_applied = True; s.save()
    assert Settings.load().lecturer_style == "panel"
    # settings + job style round-trip
    path = os.path.join(tmp, "jobs.json"); store = J.JobStore(path)
    store.add(J.Job(title="Cine", lecturer_mode=True, lecturer_style="cinematic"))
    store.add(J.Job(title="Panel", lecturer_mode=True, lecturer_style="panel"))
    assert [j.lecturer_style for j in J.JobStore(path).jobs] == ["cinematic", "panel"]
    # every cinematic scene asset + mouth ROI present
    assert set(lipsync.CINEMATIC_MOUTH_ROI) == set(L.CINEMATIC_SCENES)
    for key in L.CINEMATIC_SCENES:
        img = L.load_cinematic_scene(key)
        assert img.width >= 1500 and img.height >= 1000, (key, img.size)
    # render all templates cinematic (default) + panel still works + mouth warp
    for template in L.TEMPLATES:
        plan = {"template": template, "pose": L.POSE_FOR[template],
                "title": "Reading the chart and the plan", "kicker": "CHAPTER 24",
                "board_lines": ["Plan the trade, trade the plan", "Respect the stop"]}
        cine = L.render_frame(plan, "Caption here.", 0.9)  # default style
        assert cine.size == (1920, 1080), template
        panel = L.render_frame(plan, "Caption here.", 0.9, style="panel")
        assert panel.size == (1920, 1080)
        assert cine.tobytes() != panel.tobytes(), template  # styles really differ
        cx, cy, rx, ry = L.cinematic_mouth_box(plan)
        assert 1000 < cx < 1700 and 200 < cy < 550 and rx > 20 and ry > 10, (template, cx, cy)
        warped = L.render_frame(plan, "Caption here.", 0.9, mouth=1.0)
        assert warped.tobytes() != cine.tobytes(), template  # mouth moves
    # concept tablet alternation picks the tablet studio scene
    assert L.cinematic_scene_key({"template": "concept", "pose": "tablet"}) == "concept_tablet"
    assert L.cinematic_scene_key({"template": "concept", "pose": "explaining"}) == "concept"
    # preview defaults to cinematic
    assert L.preview_frame({"title": "T", "scenes": []}, (306, 172)).size == (306, 172)
    print("cinematic style default/migration/render/mouth OK")


if __name__ == "__main__":
    test_planner_templates_and_poses()
    test_board_lines_limits()
    test_pose_assets_load()
    test_frame_rendering_all_templates()
    test_channel_identity_and_intro_frame()
    test_intro_segment_timing()
    test_flag_roundtrips()
    test_b64_only_crlf_assets_and_default_on()
    test_cinematic_style_default_migration_and_render()
    print("ALL LECTURER TESTS PASSED")
