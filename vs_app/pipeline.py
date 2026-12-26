import hashlib, os, re, shutil, subprocess, tempfile, threading, time
import numpy as np, soundfile as sf
from . import audio as A, engine as E, scenes as S, gemini_client as G, lecturer as LEC, lipsync as LIP

TITLE, OUTRO = 5.0, 7.0
def mmss(x): return f"{int(x // 60)}:{int(x % 60):02d}"
def slug(s): return re.sub(r"[^A-Za-z0-9_-]+", "_", s).strip("_")[:60] or "video"

def voice_cache_key(settings, text, lecturer_style=""):
    # Style is part of the key so a style switch never reuses a stale
    # job's cached chunks under the wrong lecturer look.
    parts = [settings.tts_provider, settings.language, settings.tts_model,
             settings.tts_voice, settings.tts_style, lecturer_style, text]
    return hashlib.sha256("\x00".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:24]

def synth_with_cache(synth, text, cache_dir, key, log=print, attempts=3, cancel=None):
    """Synthesize one chunk, reusing a cached copy when present.

    This is what makes resume/retry cheap: chunks finished before a crash,
    cancel or failure are loaded from disk instead of re-synthesized, and a
    failing chunk is retried on its own. Returns (audio, from_cache).
    """
    path = os.path.join(cache_dir, key + ".npy") if cache_dir else None
    if path and os.path.exists(path):
        try:
            a = np.load(path)
            if a.dtype == np.float32 and a.ndim == 1 and len(a) > 0 and np.isfinite(a).all():
                return a.copy(), True
        except Exception:
            pass  # corrupt cache entry: fall through and re-synthesize
    last = None
    for attempt in range(1, attempts + 1):
        if cancel is not None and cancel.is_set():
            raise InterruptedError("Cancelled")
        try:
            a = np.asarray(synth(text), dtype=np.float32).copy()
            if a.ndim != 1 or len(a) == 0 or not np.isfinite(a).all():
                raise RuntimeError("voice returned empty or invalid audio")
            break
        except InterruptedError:
            raise
        except Exception as e:
            last = e
            if attempt < attempts:
                log(f"Voice chunk failed ({type(e).__name__}: {e}); retry {attempt}/{attempts - 1}...")
                time.sleep(min(2.0 * attempt, 5.0))
    else:
        raise RuntimeError(f"Voice chunk failed after {attempts} tries: {last}")
    if path:
        try:
            os.makedirs(cache_dir, exist_ok=True)
            tmp = path + ".tmp.npy"
            np.save(tmp, a)
            os.replace(tmp, path)
        except Exception:
            pass  # cache is an optimisation; never fail the render for it
    return a, False

def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        r = PdfReader(path); parts = []
        for pg in r.pages:
            try: parts.append(pg.extract_text() or "")
            except Exception: parts.append("")
        txt = "\n".join(parts)
        if len(txt.strip()) < 50: raise RuntimeError("This PDF has no readable text (it may be a scan). Try a text version of the chapter.")
        return txt
    with open(path, "r", encoding="utf-8", errors="replace") as f: return f.read()

def _pause(text, last_in_scene, last_overall):
    if last_overall: return 0.0
    if last_in_scene: return 0.8
    return 0.45 if text.rstrip().endswith((".", "!", "?", "…", "။", ")", '"', "”")) else 0.3

def build_video(settings, script, out_dir, captions=True, disclaimer="", user_audio=None, client=None,
                log=print, progress=lambda f, m="": None, cancel=None, keep_temp=False, cache_dir=None,
                lecturer_mode=None, lip_sync=None, channel_intro=None, lecturer_style=None):
    if lecturer_mode is None:
        lecturer_mode = bool(getattr(settings, "lecturer_mode", False))
    if lip_sync is None:
        lip_sync = bool(getattr(settings, "lip_sync", True))
    if channel_intro is None:
        channel_intro = bool(getattr(settings, "channel_intro", True))
    if lecturer_style is None:
        lecturer_style = getattr(settings, "lecturer_style", "cinematic")
    lecturer_style = LEC.normalize_style(lecturer_style)
    # Channel intro only makes sense with the lecturer on screen; classic
    # mode is completely unaffected.
    intro_on = bool(lecturer_mode and channel_intro)
    if cache_dir is None:
        cache_dir = os.path.join(out_dir, ".vs_cache", "voice")
    cancel = cancel or threading.Event(); os.makedirs(out_dir, exist_ok=True)
    work = tempfile.mkdtemp(prefix="work_", dir=out_dir); ff = A.ffmpeg_exe()
    try:
        scs = [x for x in (S.clean_scene(s) for s in script.get("scenes", [])) if x]
        if not scs: raise RuntimeError("The script has no scenes.")
        segs = []                                           # (key, text, scene index)
        for si, sc in enumerate(scs):
            for ci, c in enumerate(sc["chunks"]): segs.append((f"s{si}c{ci}", c, si))
        ST, AD, voice_items = {}, {}, []
        intro_len = 0.0          # seconds of channel intro before the title card
        # ---------- voice ----------
        if user_audio:
            log("Reading your audio and finding the pauses between sentences...")
            x = A.load_any_audio(user_audio, work); tmpwav = os.path.join(work, "u.wav"); sf.write(tmpwav, x, A.SR)
            iv, dur = A.speech_intervals(tmpwav); al, exact = A.align_chunks([c for _, c, _ in segs], iv, dur)
            if intro_on:
                intro_len = 3.5   # silent intro card; own audio cannot speak it
                log(f"Channel intro ON: {LEC.CHANNEL_NAME} with {LEC.LECTURER_NAME} (silent card, own-audio mode).")
            for (k, _, _), (s0, d0) in zip(segs, al): ST[k] = intro_len + TITLE + s0; AD[k] = max(0.4, d0)
            voice_items = [(intro_len + TITLE, x)]
            log("Timing matched exactly: %d speech parts = %d sentences." % (len(iv), len(segs)) if exact else
                f"WARNING: found {len(iv)} speech parts but your script has {len(segs)} sentences, so timing is APPROXIMATE. "
                f"Leave a clear 0.5 s pause between sentences in the recording for exact timing.")
            last_end = intro_len + TITLE + len(x) / A.SR
        else:
            provider = settings.tts_provider
            if provider == "kokoro":
                if settings.language != "en": raise RuntimeError("The offline voice is English only. Choose the Gemini voice for Burmese.")
                from .kokoro_tts import KokoroVoice
                log("Loading the offline English voice..."); voice = KokoroVoice(settings.kokoro_dir, log); synth = voice.synth
            else:
                client = client or G.make_client(settings.gemini_api_key)
                synth = lambda t: G.tts_gemini(client, settings.tts_model, settings.tts_voice, settings.tts_style, t, log)
            cur = TITLE; cached = 0
            if intro_on:
                # Intro narration is just one more voice chunk through the
                # job's own voice engine + cache, so voice, resume and
                # timing come free and it always matches the chapter voice.
                a, from_cache = synth_with_cache(synth, LEC.INTRO_TEXT, cache_dir,
                                                 voice_cache_key(settings, LEC.INTRO_TEXT, lecturer_style),
                                                 log=log, cancel=cancel)
                n = int(0.01 * A.SR)
                if len(a) > 2 * n: a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
                ST["intro"] = 0.4; AD["intro"] = len(a) / A.SR
                voice_items.append((0.4, a))
                intro_len = 0.4 + AD["intro"] + 0.7
                log(f"Channel intro ON: {LEC.CHANNEL_NAME} with {LEC.LECTURER_NAME} "
                    f"({intro_len:.1f}s, {'cached voice' if from_cache else 'new voice'}).")
            cur = intro_len + TITLE
            for i, (k, text, si) in enumerate(segs):
                if cancel.is_set(): raise InterruptedError("Cancelled")
                a, from_cache = synth_with_cache(synth, text, cache_dir,
                                                 voice_cache_key(settings, text, lecturer_style), log=log, cancel=cancel)
                cached += 1 if from_cache else 0
                n = int(0.01 * A.SR)
                if len(a) > 2 * n: a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
                ST[k] = cur; AD[k] = len(a) / A.SR; voice_items.append((cur, a))
                last_in_scene = (i == len(segs) - 1) or segs[i + 1][2] != si
                cur += AD[k] + _pause(text, last_in_scene, i == len(segs) - 1)
                progress(0.30 * (i + 1) / len(segs), f"Voice {i + 1}/{len(segs)}" + (" (cached)" if from_cache else ""))
            if cached: log(f"Reused {cached}/{len(segs)} voice chunks from cache (resume).")
            last_end = ST[segs[-1][0]] + AD[segs[-1][0]]
        # ---------- timeline ----------
        firsts = [next(k for k, _, s in segs if s == si) for si in range(len(scs))]
        B = ([0.0, intro_len - 0.3] if intro_len else [0.0]) + \
            [intro_len + TITLE - 0.3] + [ST[k] - 0.3 for k in firsts[1:]] + [last_end + 1.0]
        B.append(B[-1] + OUTRO); total = B[-1]
        for i in range(1, len(B)):
            if B[i] <= B[i - 1] + 0.7: B[i] = B[i - 1] + 0.7
        total = B[-1]
        plans = None
        if lecturer_mode:
            plans = LEC.plan_script(script, scs)
            if intro_len:
                plans = [LEC.intro_plan()] + plans
                script["channel_intro"] = {"lecturer": LEC.LECTURER_NAME,
                                           "channel": LEC.CHANNEL_NAME,
                                           "tagline": LEC.TAGLINE, "text": LEC.INTRO_TEXT}
            for orig, clean in zip(script.get("scenes", []), scs):
                if isinstance(orig, dict) and "lecturer" in clean:
                    orig["lecturer"] = clean["lecturer"]
            script["lecturer_style"] = lecturer_style
            log(f"Lecturer Mode ON ({lecturer_style} style): " + ", ".join(p["template"] for p in plans))
        caps = ([(ST["intro"], ST["intro"] + AD["intro"], LEC.INTRO_TEXT)]
                if "intro" in ST else []) + [(ST[k], ST[k] + AD[k], t) for k, t, _ in segs]
        E.set_context(ST=ST, AD=AD, B=B,
                      KINDS=(["intro"] if intro_len else []) + ["title"] + ["scene"] * len(scs) + ["outro"],
                      captions=captions, CAPS=caps, LECTURER=plans, LECTURER_STYLE=lecturer_style)
        sc_els = ([[]] if intro_len else []) + [S.title_scene(script)]
        for si, sc in enumerate(scs): sc_els.append(S.build(sc, [k for k, _, s in segs if s == si]))
        sc_els.append(S.outro_scene(script, disclaimer)); E.set_context(SC=sc_els)
        progress(0.30, "Mixing narration and background audio...")
        log("Mixing narration and background audio...")
        mixed, voice_only = A.mix(total, voice_items, B[1], B[-2])
        envelope = None
        if lecturer_mode and lip_sync:
            envelope = LIP.mouth_envelope(voice_only, A.SR, E.FPS, total)
            script["lip_sync"] = {"version": LIP.VERSION, "mode": "amplitude"}
            log("Lip sync ON: mouth movement follows the narration (untick to render still poses).")
        E.set_context(LIP_SYNC=envelope)
        mixwav = os.path.join(work, "mix.wav"); sf.write(mixwav, mixed, A.SR)
        log(f"Narration ends at {mmss(last_end)}; total video length will be {mmss(total)}.")
        # ---------- render ----------
        n = len(sc_els); files = []
        for si in range(n):
            if cancel.is_set(): raise InterruptedError("Cancelled")
            path = os.path.join(work, f"scene_{si:02d}.mp4"); files.append(path)
            E.render_scene(si, path, ff, cancel, lambda f, si=si: progress(0.30 + 0.60 * (si + f) / n, f"Rendering scene {si + 1}/{n}"))
        if cancel.is_set(): raise InterruptedError("Cancelled")
        # ---------- assemble ----------
        progress(0.92, "Assembling the video...")
        with open(os.path.join(work, "list.txt"), "w") as f:
            for p in files: f.write(f"file '{os.path.basename(p)}'\n")
        title = script.get("title") or "video"; base = os.path.join(out_dir, slug(title))
        mp4 = base + ".mp4"; kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        r = subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-i", "mix.wav", "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                            "-movflags", "+faststart", mp4], cwd=work, capture_output=True, text=True, **kw)
        if r.returncode or not os.path.exists(mp4): raise RuntimeError("FFmpeg could not assemble the video: " + r.stderr[-400:])
        sf.write(base + "_narration.wav", voice_only, A.SR)
        def ts(x): return "%02d:%02d:%06.3f" % (int(x // 3600), int(x % 3600 // 60), x % 60)
        with open(base + ".srt", "w", encoding="utf-8") as f:
            srt_items = ([("intro", LEC.INTRO_TEXT)] if "intro" in ST else []) + [(k, t) for k, t, _ in segs]
            for i, (k, t) in enumerate(srt_items, 1): f.write(f"{i}\n{ts(ST[k]).replace('.', ',')} --> {ts(ST[k] + AD[k]).replace('.', ',')}\n{t}\n\n")
        import json
        with open(base + "_script.json", "w", encoding="utf-8") as f: json.dump(script, f, ensure_ascii=False, indent=2)
        info = subprocess.run([ff, "-i", mp4], capture_output=True, text=True, **kw).stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info); real = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
        ok = ("h264" in info) and ("aac" in info) and abs(real - total) < 1.0
        log(f"Done: {os.path.basename(mp4)} | {mmss(real)} | {E.W}x{E.H} | H.264 + AAC | check {'OK' if ok else 'FAILED - see log'}")
        progress(1.0, "Finished")
        return dict(mp4=mp4, srt=base + ".srt", wav=base + "_narration.wav", script=base + "_script.json", seconds=real, ok=ok)
    finally:
        if not keep_temp: shutil.rmtree(work, ignore_errors=True)
