"""Headless self-test: every scene template, offline voice, fake Gemini client (no API key needed)."""
import io, json, os, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, soundfile as sf
from vs_app import pipeline, gemini_client as G, audio as A
from vs_app.settings import Settings

SCRIPT = {"title": "Self Test: Every Template", "kicker": "TEST", "subtitle": "all seven scene types", "closing": ["Learn.", "Stay honest."], "disclaimer": "For educational purposes only.",
 "scenes": [
  {"template": "bigword", "word": "PLAN", "sub": "Every trader needs one", "kicker": "KEY IDEA", "color": "teal", "items": [{"head": "No plan, no edge", "color": "amber"}],
   "chunks": ["Every successful trader starts with a plan.", "Without one, there is no edge."]},
  {"template": "cards", "heading": "What success takes", "items": [{"head": "Time", "body": "invested in learning", "color": "teal"}, {"head": "Discipline", "body": "follow the system", "color": "amber"}, {"head": "Patience", "body": "wait for the setup", "color": "green"}],
   "chunks": ["It takes time and money for knowledge.", "It takes discipline to follow a strategy.", "And patience to wait for the right trade."]},
  {"template": "chips", "heading": "Indicators", "items": [{"head": "MACD"}, {"head": "Moving averages"}, {"head": "Stochastics"}], "footer": "Follow indicators, but none is certain",
   "chunks": ["Many traders use indicators such as these.", "But no indicator is certain."]},
  {"template": "compare", "left_label": "Designed for", "right_label": "Not designed for", "items": [{"head": "Smaller earnings", "body": "on a regular basis"}, {"head": "Huge fortunes", "body": "from one trade"}], "bars_left": "steady", "bars_right": "spike", "strike_right": True,
   "chunks": ["Day trading aims for smaller, regular earnings.", "It is not built for one huge win."]},
  {"template": "flow", "heading": "The loop", "items": [{"head": "Your system"}, {"head": "Follow it rigorously"}, {"head": "Highest probability", "body": "of profit"}], "footer": "Only trades the system indicates",
   "chunks": ["Start with your system.", "Follow it rigorously.", "Only those trades have the best odds."]},
  {"template": "chart", "heading": "Prices rise and fall", "shape": "volatile", "marks": [{"label": "Opportunity", "color": "green"}, {"label": "Risk", "color": "red"}], "chart_label": "Illustrative - not real data",
   "chunks": ["Prices rise and fall during the day.", "That creates both opportunity and risk."]},
  {"template": "list", "heading": "Action items", "items": [{"head": "Commit to the plan"}, {"head": "Start a journal", "body": "record every day"}], "footer": "Write down today's resolution",
   "chunks": ["First, commit to your plan.", "Second, start a trading journal."]},
 ]}

class FakeResp:  # mimics google-genai responses
    def __init__(self, text=None, audio=None):
        self.text = text
        if audio is not None:
            part = types.SimpleNamespace(inline_data=types.SimpleNamespace(data=audio)); self.candidates = [types.SimpleNamespace(content=types.SimpleNamespace(parts=[part]))]
class FakeModels:
    def __init__(self, voice): self.voice = voice; self.calls = []
    def generate_content(self, model, contents, config=None):
        self.calls.append(model)
        if config and "response_modalities" in config:
            a = self.voice.synth(contents[0]["parts"][0]["text"]); buf = io.BytesIO(); sf.write(buf, a, A.SR, format="WAV", subtype="PCM_16"); return FakeResp(audio=buf.getvalue())
        txt = contents if isinstance(contents, str) else ""
        if "numbered spoken chunks" in txt:
            n = len([l for l in txt.split("CHUNKS:")[1].strip().splitlines() if l.strip()])
            return FakeResp(text=json.dumps({"title": "Verbatim Test", "scenes": [{"template": "cards", "heading": "Part 1", "items": [{"head": "Idea"}], "chunk_range": [1, max(1, n // 2)]},
                                                                                      {"template": "bigword", "word": "END", "chunk_range": [max(1, n // 2) + 1, n]}]}))
        return FakeResp(text="```json\n" + json.dumps(SCRIPT) + "\n```")
class FakeClient:
    def __init__(self, voice): self.models = FakeModels(voice)

def main():
    out = tempfile.mkdtemp(prefix="vs_test_"); st = Settings(); st.kokoro_dir = os.environ.get("KOKORO_DIR", "/home/claude/tts"); st.tts_provider = "kokoro"; st.language = "en"
    from vs_app.kokoro_tts import KokoroVoice
    fake = FakeClient(KokoroVoice(st.kokoro_dir))
    print("1) script generation (write mode, fake Gemini)")
    sc = G.create_script(fake, "gemini-3.8-flash", "source text " * 50, "write", 1, "en"); assert len(sc["scenes"]) == 7, len(sc["scenes"])
    print("2) verbatim mode keeps wording exactly")
    text = "Day trading is risky. You need a plan, and you need discipline; without both, you will struggle. Keep learning every day."
    sc2 = G.create_script(fake, "gemini-3.8-flash", text, "verbatim", 1, "en"); joined = " ".join(c for s in sc2["scenes"] for c in s["chunks"])
    assert joined == " ".join(text.split()), joined
    print("3) full video: all templates, offline voice")
    res = pipeline.build_video(st, SCRIPT, out, log=print, progress=lambda f, m="": None, keep_temp=False)
    assert res["ok"], res
    print("4) Gemini TTS code path (fake client returns WAV)")
    st2 = Settings(); st2.tts_provider = "gemini"; st2.gemini_api_key = "x"
    small = {"title": "Gemini Path", "scenes": [SCRIPT["scenes"][0]]}
    res2 = pipeline.build_video(st2, small, out, client=fake, log=print); assert res2["ok"] and "gemini-3.8-flash-tts" in fake.models.calls
    print("5) own-audio mode (approximate alignment is reported honestly)")
    st.tts_provider = "kokoro"; kv = KokoroVoice(st.kokoro_dir); a = np.concatenate([kv.synth("Learning matters at every level."), np.zeros(int(0.7 * A.SR)), kv.synth("Discipline matters even more.")])
    wav = os.path.join(out, "mine.wav"); sf.write(wav, a, A.SR)
    small2 = {"title": "Own Audio", "scenes": [{"template": "cards", "heading": "Two ideas", "items": [{"head": "Learning"}, {"head": "Discipline"}], "chunks": ["Learning matters at every level.", "Discipline matters even more."]}]}
    res3 = pipeline.build_video(st, small2, out, user_audio=wav, log=print); assert res3["ok"]
    print("ALL TESTS PASSED:", out); print(json.dumps({k: v for k, v in res.items()}, indent=1))
if __name__ == "__main__": main()
