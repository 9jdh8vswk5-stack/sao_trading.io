import json, os
from dataclasses import dataclass, asdict, field
from . import secrets_store

def config_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    p = os.path.join(base, "VideoStudio")
    os.makedirs(p, exist_ok=True)
    return p

@dataclass
class Settings:
    gemini_api_key: str = ""
    gemini_api_key_protected: str = ""   # Windows DPAPI blob, never the plain key
    remember_key: bool = False
    text_model: str = "gemini-3.8-flash"
    tts_model: str = "gemini-3.8-flash-tts"
    tts_voice: str = "Kore"
    tts_style: str = "calm, clear, documentary narrator"
    tts_provider: str = "kokoro"      # "kokoro" (offline, English) or "gemini"
    kokoro_dir: str = ""
    output_dir: str = ""
    language: str = "en"              # "en" or "my"
    minutes: float = 5.0
    # last-used form values, autosaved so reopening the app restores them
    mode: str = "write"
    title: str = ""
    kicker: str = ""
    focus: str = ""
    disclaimer: str = ""
    captions: bool = True
    lecturer_mode: bool = True   # realistic lecturer character teaches each scene
    lecturer_style: str = "cinematic"  # "cinematic" studio scenes | "panel" framed pose
    lip_sync: bool = True         # mouth movement with narration (Lecturer Mode)
    channel_intro: bool = True    # Kian / Tenet Trading Academy intro (Lecturer Mode)
    preset: str = ""
    lecturer_default_applied: bool = False  # one-time: turn Lecturer Mode ON once
    cinematic_default_applied: bool = False  # one-time: switch style to cinematic

    @staticmethod
    def path():
        return os.path.join(config_dir(), "settings.json")

    @classmethod
    def load(cls):
        s = cls()
        try:
            with open(cls.path(), "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                if hasattr(s, k):
                    setattr(s, k, v)
            # One-time migration: settings saved before Lecturer Mode
            # existed (or autosaved with it off) silently hid Kian.
            # Turn it ON once; the visible checkbox can turn it off
            # again and that choice is then respected forever.
            if not s.lecturer_default_applied:
                s.lecturer_mode = True
                s.lecturer_default_applied = True
            # One-time migration: the framed panel style did not look
            # realistic, so existing users move to Cinematic Studio once;
            # choosing Panel again afterwards is respected forever.
            if not s.cinematic_default_applied:
                s.lecturer_style = "cinematic"
                s.cinematic_default_applied = True
            if s.lecturer_style not in ("cinematic", "panel"):
                s.lecturer_style = "cinematic"
        except Exception:
            s.lecturer_default_applied = True  # fresh install: default ON already
            s.cinematic_default_applied = True
        if not s.gemini_api_key and s.gemini_api_key_protected:
            s.gemini_api_key = secrets_store.unprotect(s.gemini_api_key_protected)
        if not s.kokoro_dir:
            s.kokoro_dir = os.path.join(config_dir(), "kokoro")
        if not s.output_dir:
            s.output_dir = os.path.join(os.path.expanduser("~"), "Videos", "VideoStudio")
        env = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if env and not s.gemini_api_key:
            s.gemini_api_key = env
        return s

    def save(self):
        d = asdict(self)
        if not self.remember_key:
            d["gemini_api_key"] = ""            # never write the key unless the user asked
            d["gemini_api_key_protected"] = ""
        else:
            blob = secrets_store.protect(self.gemini_api_key)
            if blob:
                d["gemini_api_key"] = ""        # DPAPI blob only, no plain key on disk
                d["gemini_api_key_protected"] = blob
            # else: platform has no DPAPI; keep legacy plain storage (UI says so)
        tmp = self.path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=2)
        os.replace(tmp, self.path())
