import io, os, re, subprocess, tempfile, numpy as np, soundfile as sf
SR = 24000

def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        from shutil import which
        p = which("ffmpeg")
        if p: return p
        raise RuntimeError("FFmpeg not found. Run: pip install imageio-ffmpeg")

def _run(cmd):
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def resample(x, sr):
    if sr == SR: return x.astype(np.float32)
    n = int(round(len(x) * SR / sr)); return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)

def decode_audio_bytes(data):
    """Gemini 3.8 TTS returns WAV (RIFF). Older models return raw 16-bit 24 kHz PCM."""
    if data[:4] == b"RIFF":
        x, sr = sf.read(io.BytesIO(data), dtype="float32")
    else:
        x, sr = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0, SR
    if x.ndim > 1: x = x.mean(axis=1)
    return resample(x, sr)

def load_any_audio(path, workdir):
    out = os.path.join(workdir, "user_audio_24k.wav")
    r = _run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), out])
    if r.returncode: raise RuntimeError("Could not read the audio file: " + r.stderr[-300:])
    x, _ = sf.read(out, dtype="float32"); return x

def speech_intervals(path, min_gap=0.30, noise_db=-35):
    r = _run([ffmpeg_exe(), "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_gap}", "-f", "null", "-"])
    txt = r.stderr; starts = [float(m) for m in re.findall(r"silence_start: ([\d.]+)", txt)]; ends = [float(m) for m in re.findall(r"silence_end: ([\d.]+)", txt)]
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", txt)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    iv, cur = [], 0.0
    for i, s0 in enumerate(starts):
        if s0 - cur > 0.15: iv.append((cur, s0))
        cur = ends[i] if i < len(ends) else dur
    if dur - cur > 0.15: iv.append((cur, dur))
    return iv, dur

def align_chunks(chunks, intervals, total_dur):
    """Exact when #speech intervals == #chunks, otherwise proportional by text length (approximate)."""
    if len(intervals) == len(chunks): return [(a, b - a) for a, b in intervals], True
    a0 = intervals[0][0] if intervals else 0.0; b0 = intervals[-1][1] if intervals else total_dur
    w = np.array([max(1, len(c)) for c in chunks], float); w /= w.sum(); out = []; cur = a0
    for wi in w: d = (b0 - a0) * wi; out.append((cur, d * 0.96)); cur += d
    return out, False

def ambient_pad(total, title_end, outro_start, voice_rms):
    N = int(np.ceil(total * SR)); tt = np.arange(N) / SR; pad = np.zeros(N)
    chords = [[110, 130.81, 164.81, 220], [87.31, 110, 130.81, 174.61], [130.81, 164.81, 196, 261.63], [98, 123.47, 146.83, 196]]; L = 12.0
    for ci in range(int(total // L) + 2):
        c = chords[ci % 4]; t0 = ci * L - 1.5; t1 = t0 + L + 3
        lo = max(0, int(np.floor(t0 * SR))); hi = min(N, int(np.ceil(t1 * SR)))
        if hi <= lo: continue
        t = tt[lo:hi]
        env = np.clip(np.minimum((t - t0) / 3.0, (t1 - t) / 3.0), 0, 1); env = 0.5 - 0.5 * np.cos(np.pi * env)
        for j, f in enumerate(c):
            for dt in (-0.35, 0.35): pad[lo:hi] += env * np.sin(2 * np.pi * (f + dt) * t + j) * (0.5 if j < 3 else 0.3)
    pad *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.08 * tt)
    g = np.full(N, 1.0); g[: int(title_end * SR)] = 2.4; g[int(outro_start * SR):] = 2.4
    k = int(1.5 * SR); window = 2 * k + 1
    # A box filter can be evaluated with cumulative sums in O(N) time.
    padded = np.pad(g, (k, k), mode="edge")
    sums = np.concatenate(([0.0], np.cumsum(padded, dtype=np.float64)))
    g = (sums[window:] - sums[:-window]) / window
    fade = np.clip(np.minimum(tt / 2.0, (total - tt) / 3.5), 0, 1)
    return (pad / max(np.sqrt(np.mean(pad ** 2)), 1e-9) * voice_rms * 10 ** (-24 / 20) * g * fade).astype(np.float32)

def mix(total, voice_items, title_end, outro_start):
    N = int(np.ceil(total * SR)); v = np.zeros(N, np.float32)
    for t0, s in voice_items:
        i = int(round(t0 * SR)); seg = s[: max(0, N - i)]; v[i: i + len(seg)] += seg
    act = np.abs(v) > 0.02; rms = float(np.sqrt(np.mean(v[act] ** 2))) if act.any() else 0.08
    m = v + ambient_pad(total, title_end, outro_start, rms); pk = float(np.max(np.abs(m)))
    if pk > 0.9: m *= 0.9 / pk
    return m, v
