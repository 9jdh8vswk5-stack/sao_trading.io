"""Job queue, history and resume state.

Every job is stored as JSON in the config folder (jobs.json), written
atomically, so the queue and history survive closing the app. A job that was
mid-script or mid-render when the app closed is marked "interrupted" on the
next start and can be run again; finished voice chunks are reused from the
pipeline cache, so resuming does not redo them.
"""
import json, os, time, uuid
from dataclasses import dataclass, field, asdict

STATUSES = ("queued", "script", "ready", "rendering", "done", "failed", "cancelled", "interrupted")
ACTIVE = ("script", "rendering")
RETRYABLE = ("failed", "cancelled", "interrupted")

def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")

@dataclass
class Job:
    title: str = "Untitled video"
    source_path: str = ""
    paste_text: str = ""
    audio_path: str = ""
    mode: str = "write"            # write | verbatim | audio
    language: str = "en"
    voice: str = "kokoro"          # kokoro | gemini
    minutes: float = 5.0
    kicker: str = ""
    focus: str = ""
    disclaimer: str = ""
    captions: bool = True
    lecturer_mode: bool = False
    lecturer_style: str = "cinematic"  # cinematic | panel
    lip_sync: bool = True
    channel_intro: bool = True
    output_dir: str = ""
    script_path: str = ""
    status: str = "queued"
    stage: str = ""
    progress: float = 0.0
    error: str = ""
    outputs: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created: str = field(default_factory=_now)
    updated: str = field(default_factory=_now)

    @property
    def label(self):
        icon = {"queued": "○", "script": "✎", "ready": "●", "rendering": "▶",
                "done": "✓", "failed": "✗", "cancelled": "■", "interrupted": "↻"}.get(self.status, "○")
        extra = ""
        if self.status in ACTIVE and self.stage:
            extra = f" — {self.stage} ({int(self.progress * 100)}%)"
        elif self.status in RETRYABLE and self.error:
            extra = f" — {self.error[:60]}"
        return f"{icon} {self.title}{extra}"

class JobStore:
    """JSON-backed list of jobs with atomic saves."""

    def __init__(self, path):
        self.path = path
        self.jobs = []
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.jobs = [Job(**{k: v for k, v in d.items() if k in Job.__dataclass_fields__})
                         for d in data if isinstance(d, dict)]
        except Exception:
            self.jobs = []
        return self.jobs

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump([asdict(j) for j in self.jobs], f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def add(self, job):
        self.jobs.append(job)
        self.save()
        return job

    def get(self, job_id):
        return next((j for j in self.jobs if j.id == job_id), None)

    def update(self, job, **kw):
        for k, v in kw.items():
            setattr(job, k, v)
        job.updated = _now()
        self.save()
        return job

    def remove(self, job_id):
        self.jobs = [j for j in self.jobs if j.id != job_id]
        self.save()

    def clear_done(self):
        self.jobs = [j for j in self.jobs if j.status != "done"]
        self.save()

    def recover_interrupted(self):
        """Jobs left active by a closed/crashed app become resumable."""
        changed = []
        for j in self.jobs:
            if j.status in ACTIVE:
                j.status = "interrupted"
                j.error = "App closed during " + (j.stage or "work")
                j.updated = _now()
                changed.append(j)
        if changed:
            self.save()
        return changed

    def next_queued(self):
        return next((j for j in self.jobs if j.status == "queued"), None)

    def requeue_retryable(self):
        n = 0
        for j in self.jobs:
            if j.status in RETRYABLE:
                j.status, j.error, j.progress, j.stage = "queued", "", 0.0, ""
                j.updated = _now()
                n += 1
        if n:
            self.save()
        return n

    def summary(self):
        counts = {}
        for j in self.jobs:
            counts[j.status] = counts.get(j.status, 0) + 1
        return counts
