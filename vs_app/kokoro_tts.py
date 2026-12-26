import os, urllib.request
from . import audio as A
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ("kokoro-v1.0.onnx", "voices-v1.0.bin")

def ensure_model(folder, log=print):
    os.makedirs(folder, exist_ok=True)
    for fn in FILES:
        dst = os.path.join(folder, fn)
        if os.path.exists(dst) and os.path.getsize(dst) > 1_000_000: continue
        log(f"Downloading offline voice file {fn} (one time, about 350 MB in total)...")
        tmp = dst + ".part"; last = [-1]
        def hook(b, bs, total):
            if total > 0:
                pct = int(b * bs * 100 / total) // 10 * 10
                if pct != last[0]: last[0] = pct; log(f"  {fn}: {pct}%")
        urllib.request.urlretrieve(BASE + fn, tmp, hook); os.replace(tmp, dst)

class KokoroVoice:
    def __init__(self, folder, log=print):
        ensure_model(folder, log)
        from kokoro_onnx import Kokoro
        self.k = Kokoro(os.path.join(folder, FILES[0]), os.path.join(folder, FILES[1]))
    def synth(self, text):
        s, sr = self.k.create(text, voice="am_michael", speed=0.92, lang="en-us")
        return A.resample(s, sr)
