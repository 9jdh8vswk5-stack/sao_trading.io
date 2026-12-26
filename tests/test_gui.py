"""Opens the real window under a virtual display, drives it with a fake Gemini and takes a screenshot."""
import os, sys, tempfile, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from test_pipeline import FakeClient, SCRIPT
from vs_app import gui, gemini_client as G, pipeline
from vs_app.kokoro_tts import KokoroVoice
from PIL import ImageGrab

gui.messagebox.showerror = lambda *a, **k: print('DIALOG ERROR:', a)
gui.messagebox.showwarning = lambda *a, **k: print('DIALOG WARN:', a)
out = tempfile.mkdtemp(prefix="vs_gui_"); os.environ["APPDATA"] = out
app = gui.App(); app.S.kokoro_dir = os.environ.get("KOKORO_DIR", "/home/claude/tts")
fake = FakeClient(KokoroVoice(app.S.kokoro_dir)); G.make_client = lambda key: fake        # no real key needed
app.v["out"].set(out); app.v["key"].set("test-key"); app.v["title"].set("GUI Test")
app.paste.insert("1.0", "Day trading needs a plan. " * 30)
def pump(sec):
    end = time.time() + sec
    while time.time() < end: app.update(); time.sleep(0.05)
app.update(); pump(0.3)
print("window opens, widgets:", len(app.winfo_children()))
app._create_script(); t0 = time.time()
while app.script_path is None and time.time() - t0 < 60: pump(0.3)
assert app.script_path and os.path.exists(app.script_path), "script was not created"
print("script created:", app.script_path)
app._make_video(); t0 = time.time()
while app.busy and time.time() - t0 < 280: pump(0.5)
assert app.last_out, "video not finished"
pump(0.5); mp4 = [f for f in os.listdir(app.last_out) if f.endswith(".mp4")]; print("video files:", mp4)
assert mp4
try: ImageGrab.grab(xdisplay=os.environ.get("DISPLAY")).save("/home/claude/app/gui_screenshot.png"); print("screenshot saved")
except Exception as e: print("screenshot skipped:", e)
print("GUI TEST PASSED")
app.destroy()
