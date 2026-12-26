import base64, json, re, time, difflib
from . import audio as A, scenes as S

LANG_NAME = {"en": "English", "my": "Burmese (Myanmar Unicode, not Zawgyi)"}

def make_client(api_key):
    if not api_key: raise RuntimeError("Please enter your Gemini API key first.")
    from google import genai
    return genai.Client(api_key=api_key)

TEMPLATE_DOC = """Scene templates (choose one per scene; vary them; never invent other fields):
- "bigword": {"word": "<=16 chars, the key idea", "sub": "short line", "kicker": "small label", "color": "teal|green|red|amber", "items": [optional ONE callout {"head": "...", "color": "amber"}]}
- "cards": {"heading": "...", "items": [1-3 x {"head": "<=40 chars", "body": "<=50 chars", "color": "teal|green|red|amber"}], "footer": "optional takeaway"}
- "chips": {"heading": "...", "items": [up to 4 x {"head": "<=24 chars"}], "footer": "one callout sentence"}
- "compare": {"left_label": "...", "right_label": "...", "items": [left {"head","body"}, right {"head","body"}], "bars_left": "steady|spike|falling|none", "bars_right": "steady|spike|falling|none", "strike_right": true|false}
- "flow": {"heading": "...", "items": [2-3 steps {"head": "<=30 chars", "body": "..."}], "footer": "optional"}
- "chart": {"heading": "...", "shape": "rise|fall|volatile|recovery", "marks": [up to 2 x {"label": "<=30 chars", "color": "green|red|amber"}], "chart_label": "Illustrative - not real data"}
- "list": {"heading": "...", "items": [up to 4 x {"head": "<=40 chars", "body": "..."}], "footer": "optional"}
Every on-screen text must be SHORT. Colors: green = good/gain, red = risk/loss/wrong, amber = caution, teal = neutral."""

RULES = """Rules:
- Do not invent facts, figures, quotes, dates or claims that are not in the source. Opinions in the source are attributed ("the author argues").
- Charts are illustrative only and never carry made-up numbers.
- Each narration chunk is one natural spoken phrase, at most 25 words, written to be heard (no markdown, no bullet symbols, no stage directions).
- Return ONLY valid JSON, no commentary, no code fences."""

_SCHEMA_TOP = """JSON shape:
{"title": "...", "kicker": "optional small label e.g. CHAPTER 5", "subtitle": "optional",
 "closing": ["up to 3 short closing lines"], "disclaimer": "optional one-line disclaimer, only if the topic needs it (finance, health, legal)",
 "scenes": [ {"template": "...", ...template fields..., %s}, ... ]}"""
SCHEMA_DOC = _SCHEMA_TOP % '"chunks": ["spoken phrase", "..."]'
SCHEMA_DOC_RANGE = _SCHEMA_TOP % '"chunk_range": [1, 4]'

def _parse_json(txt):
    t = (txt or "").strip(); t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    a, b = t.find("{"), t.rfind("}")
    if a < 0 or b <= a: raise ValueError("The AI did not return JSON.")
    return json.loads(t[a: b + 1])

def words(chunks): return sum(len(c.split()) for c in chunks)

def split_transcript(text, max_words=25):
    """Local, lossless split of the user's own text into speakable chunks."""
    text = re.sub(r"\s+", " ", text).strip()
    sents = [x.strip() for x in re.split(r"(?<=[.!?…။])\s+", text) if x.strip()]
    out = []
    for s in sents:
        if len(s.split()) <= max_words: out.append(s); continue
        parts = [p.strip() for p in re.split(r"(?<=[,;:–—])\s+", s) if p.strip()]; cur = ""
        for p in parts:
            if cur and len((cur + " " + p).split()) > max_words: out.append(cur); cur = p
            else: cur = (cur + " " + p).strip()
        if cur: out.append(cur)
    final = []
    for c in out:
        w = c.split()
        while len(w) > max_words + 8: final.append(" ".join(w[:max_words])); w = w[max_words:]
        final.append(" ".join(w))
    return final

def _generate(client, model, prompt):
    r = client.models.generate_content(model=model, contents=prompt, config={"response_mime_type": "application/json", "temperature": 0.4})
    return r.text

def create_script(client, model, source, mode, minutes, language, title="", kicker="", focus="", log=print):
    lang = LANG_NAME.get(language, "English"); source = source[:600000]
    if mode == "write":
        target = int(minutes * 150)
        prompt = (f"You turn source material into a narrated educational explainer video script for a dark cinematic animated-graphics style.\n"
                  f"Language of narration and on-screen text: {lang}.\nTarget narration length: about {target} words in total (acceptable {int(target*0.85)}-{int(target*1.15)}), "
                  f"split into scenes of roughly 40-90 words each.\n"
                  f"Write the narration in your OWN words (do not copy sentences from the source).\n"
                  f"{('Focus only on: ' + focus + chr(10)) if focus else ''}{('Use this title: ' + title + chr(10)) if title else ''}"
                  f"{('Use this kicker: ' + kicker + chr(10)) if kicker else ''}\n{TEMPLATE_DOC}\n\n{SCHEMA_DOC}\n\n{RULES}\n\nSOURCE:\n{source}")
        last = None
        for attempt in range(2):
            p = prompt if attempt == 0 else prompt + f"\n\nYour previous draft had {last} words. Rewrite it to land near {target} words."
            sc = _parse_json(_generate(client, model, p)); scenes = [x for x in (S.clean_scene(s) for s in sc.get("scenes", [])) if x]
            n = words([c for s in scenes for c in s["chunks"]]); last = n
            log(f"Script draft {attempt + 1}: {n} words, {len(scenes)} scenes (target about {target}).")
            if scenes and 0.8 * target <= n <= 1.25 * target: break
        if not scenes: raise RuntimeError("The AI returned no usable scenes. Try again.")
        sc["scenes"] = scenes
        if title: sc["title"] = title
        if kicker: sc["kicker"] = kicker
        return sc
    # verbatim / audio: we split the text ourselves so the wording is never changed
    chunks = split_transcript(source)
    if not chunks: raise RuntimeError("No text found to narrate.")
    numbered = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(chunks))
    prompt = (f"Below are numbered spoken chunks from a script, in order. Group CONSECUTIVE chunks into scenes for a dark cinematic animated explainer video "
              f"(each scene covers about 30-90 words) and design the on-screen visuals for each scene. Language of on-screen text: {lang}.\n"
              f"Do NOT rewrite the chunks. For each scene give \"chunk_range\": [first, last] (1-based, inclusive); scenes must cover every chunk exactly once, in order.\n"
              f"{('Use this title: ' + title + chr(10)) if title else ''}{('Use this kicker: ' + kicker + chr(10)) if kicker else ''}\n"
              f"{TEMPLATE_DOC}\n\n{SCHEMA_DOC_RANGE}\n\n{RULES}\n\nCHUNKS:\n{numbered}")
    sc = _parse_json(_generate(client, model, prompt)); raw = [x for x in sc.get("scenes", []) if isinstance(x, dict)]
    spans = []
    for x in raw:
        try: a, b = x["chunk_range"]; spans.append((int(a), int(b), x))
        except Exception: pass
    spans.sort(key=lambda z: z[0]); n = len(chunks); res = []; cur = 1
    for a, b, x in spans:
        a = max(a, cur); b = min(max(b, a), n)
        if a > n or a < cur: continue
        x = dict(x); x["chunks"] = chunks[a - 1: b]; res.append(x); cur = b + 1
    if cur <= n:                       # repair: anything left over joins the last scene (or makes one)
        rest = chunks[cur - 1:]
        if res: res[-1]["chunks"] = res[-1]["chunks"] + rest
        else: res.append({"template": "cards", "heading": title or "", "items": [], "chunks": rest})
    scenes = [x for x in (S.clean_scene(s) for s in res) if x]
    log(f"Script: {len(chunks)} chunks in {len(scenes)} scenes; your wording is unchanged.")
    sc["scenes"] = scenes
    if title: sc["title"] = title
    if kicker: sc["kicker"] = kicker
    return sc

def tts_gemini(client, model, voice, style, text, log=print, tries=4):
    legacy = False
    for attempt in range(tries):
        try:
            if not legacy:
                cfg = {"response_modalities": ["AUDIO"], "speech_config": {"voice_config": {"voice": voice}}}
                contents = [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}]
            else:
                cfg = {"response_modalities": ["AUDIO"], "speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": voice}}}}
                contents = text
            r = client.models.generate_content(model=model, contents=contents, config=cfg)
            data = r.candidates[0].content.parts[0].inline_data.data
            if isinstance(data, str): data = base64.b64decode(data)
            return A.decode_audio_bytes(data)
        except Exception as e:
            msg = str(e)
            if not legacy and any(k in msg for k in ("speech_metadata", "Unknown name", "Invalid JSON payload", "voice_config")):
                legacy = True; log("Switching to the older Gemini TTS request format."); continue
            if any(k in msg for k in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "500")) and attempt < tries - 1:
                wait = 3 * 2 ** attempt; log(f"Gemini is busy ({msg[:60]}...). Waiting {wait}s and retrying."); time.sleep(wait); continue
            raise
