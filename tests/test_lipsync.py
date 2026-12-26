"""Lip sync tests: envelope, mouth ROI map, warp locality, animated render.

Run: python tests/test_lipsync.py   (no display, voice model or API key needed)
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
from vs_app import lecturer as L, lipsync as LIP, jobs as J, engine as E
from vs_app.audio import ffmpeg_exe
from vs_app.settings import Settings

SR = 24000

def _speech_like(seconds=3.0):
    """Loud bursts with pauses, like syllables: 0.6s on, 0.4s off."""
    t = np.arange(int(seconds * SR)) / SR
    x = 0.5 * np.sin(2 * np.pi * 160 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
    gate = ((t % 1.0) < 0.6).astype(float)
    return (x * gate).astype(np.float32)

def test_envelope():
    silence = LIP.mouth_envelope(np.zeros(SR, np.float32), SR, fps=24, duration=1.0)
    assert len(silence) == 24 and float(silence.max()) == 0.0, silence
    env = LIP.mouth_envelope(_speech_like(3.0), SR, fps=24, duration=3.0)
    assert len(env) == 72
    assert float(env.max()) > 0.7, env.max()          # loud speech opens
    assert float(env[18:23].mean()) < 0.25, env[18:23]  # pause (0.75-0.95s) closes
    assert float(env[4:12].mean()) > 0.5, env[4:12]     # speech burst stays open
    assert LIP.openness_at(env, 0.3, 24) > LIP.openness_at(env, 0.85, 24)
    assert LIP.openness_at(None, 1.0) == 0.0
    print("envelope silence/loud/pause OK")

def test_roi_covers_all_poses():
    assert set(L.POSES) <= set(LIP.MOUTH_ROI), set(L.POSES) - set(LIP.MOUTH_ROI)
    for pose in L.POSES:
        cx, cy, rx, ry = L.mouth_box(pose, (1280, 720))
        assert 0 < cx < 1280 and 0 < cy < 720 and rx > 3 and ry > 2, (pose, cx, cy, rx, ry)
    assert set(L.CINEMATIC_SCENES) == set(LIP.CINEMATIC_MOUTH_ROI)
    for template in L.TEMPLATES:
        plan = {"template": template, "pose": L.POSE_FOR[template]}
        cx, cy, rx, ry = L.cinematic_mouth_box(plan, (1280, 720))
        assert 600 < cx < 1200 and 100 < cy < 400 and rx > 10 and ry > 5, (template, cx, cy)
    print("mouth ROI map covers all poses + cinematic scenes OK")

def test_warp_locality():
    plan = {"template": "chart", "pose": "pointing_left", "title": "Reading the chart",
            "kicker": "CHAPTER 24", "board_lines": ["Entry near support"]}
    closed = np.asarray(L.render_frame(plan, "Look at the chart.", 0.8, size=(1280, 720), mouth=0.0)).astype(int)
    opened = np.asarray(L.render_frame(plan, "Look at the chart.", 0.8, size=(1280, 720), mouth=1.0)).astype(int)
    diff = np.abs(opened - closed).max(axis=2)
    cx, cy, rx, ry = L.cinematic_mouth_box(plan, (1280, 720))  # cinematic is default
    mouth_diff = diff[int(cy - ry):int(cy + ry * 2), int(cx - rx):int(cx + rx)]
    assert mouth_diff.max() > 25, mouth_diff.max()       # mouth visibly changes
    far = diff.copy()
    far[int(cy - ry * 3):int(cy + ry * 4), int(cx - rx * 3):int(cx + rx * 3)] = 0
    assert far.max() == 0, far.max()                     # nothing outside ROI moves
    # cached base frame is not poisoned by an animated call
    again = np.asarray(L.render_frame(plan, "Look at the chart.", 0.8, size=(1280, 720), mouth=0.0)).astype(int)
    assert np.abs(again - closed).max() == 0
    print("warp changes mouth only, cache clean OK")

def test_animated_segment_render():
    plan = {"template": "concept", "pose": "explaining", "title": "Why a plan comes first",
            "kicker": "CHAPTER 24", "board_lines": ["Decide before the market opens"]}
    env = LIP.mouth_envelope(_speech_like(3.0), SR, fps=E.FPS, duration=3.0)
    E.set_context(ST={}, AD={}, B=[0.0, 3.0], SC=[[]], KINDS=["scene"],
                  CAPS=[(0.0, 3.0, "Every successful trader starts with a plan.")],
                  captions=True, LECTURER=[plan], LIP_SYNC=env, LECTURER_STYLE="cinematic")
    out = os.path.join(tempfile.mkdtemp(), "lip.mp4")
    frames = E.render_scene(0, out, ffmpeg_exe())
    assert frames == 72 and os.path.getsize(out) > 10000
    info = subprocess.run([ffmpeg_exe(), "-i", out], capture_output=True, text=True).stderr
    assert "h264" in info and "1280x720" in info and "24 fps" in info, info[-600:]
    assert "Duration: 00:00:03" in info, info[-600:]
    # mouth actually moves between a speech frame and a pause frame
    f_speech = np.asarray(E.frame(0.4, 0)).astype(int)
    f_pause = np.asarray(E.frame(0.9, 0)).astype(int)
    cx, cy, rx, ry = L.cinematic_mouth_box(plan, (1280, 720))
    region = np.abs(f_speech - f_pause).max(axis=2)[int(cy - ry):int(cy + ry * 2), int(cx - rx):int(cx + rx)]
    assert region.max() > 15, region.max()
    E.set_context(LECTURER=None, LIP_SYNC=None, LECTURER_STYLE="cinematic")
    print("animated lecturer segment render OK")

def test_flag_roundtrips():
    tmp = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp
    s = Settings(); assert s.lip_sync is True  # default on
    s.lip_sync = False; s.save()
    assert Settings.load().lip_sync is False
    path = os.path.join(tmp, "jobs.json")
    store = J.JobStore(path)
    store.add(J.Job(title="Lecture", lecturer_mode=True))            # default on
    store.add(J.Job(title="Still", lecturer_mode=True, lip_sync=False))
    again = J.JobStore(path)
    assert [j.lip_sync for j in again.jobs] == [True, False]
    raw = json.load(open(path, encoding="utf-8"))
    assert raw[1]["lip_sync"] is False
    print("settings + job lip_sync flag round-trip OK")

if __name__ == "__main__":
    test_envelope()
    test_roi_covers_all_poses()
    test_warp_locality()
    test_animated_segment_render()
    test_flag_roundtrips()
    print("ALL LIP SYNC TESTS PASSED")
