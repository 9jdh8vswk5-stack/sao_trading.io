"""Unit tests for the queue/history store, key protection and voice cache.

Run: python tests/test_jobs.py   (no display, voice model or API key needed)
"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from vs_app import jobs as J, pipeline, secrets_store
from vs_app.settings import Settings

def test_job_store_roundtrip_and_queue():
    path = os.path.join(tempfile.mkdtemp(), "jobs.json")
    store = J.JobStore(path)
    a = store.add(J.Job(title="Chapter 1", source_path="a.pdf"))
    b = store.add(J.Job(title="Chapter 2", source_path="b.pdf"))
    assert store.next_queued().id == a.id
    store.update(a, status="done", progress=1.0, outputs={"mp4": "a.mp4"})
    assert store.next_queued().id == b.id
    again = J.JobStore(path)                      # survives restart
    assert [j.title for j in again.jobs] == ["Chapter 1", "Chapter 2"]
    assert again.jobs[0].status == "done" and again.jobs[0].outputs["mp4"] == "a.mp4"
    again.clear_done()
    assert [j.title for j in again.jobs] == ["Chapter 2"]
    print("job store roundtrip + queue order OK")

def test_interrupted_recovery_and_retry():
    path = os.path.join(tempfile.mkdtemp(), "jobs.json")
    store = J.JobStore(path)
    j = store.add(J.Job(title="Chapter 3", status="rendering", stage="Voice 41/52", progress=0.24))
    f = store.add(J.Job(title="Chapter 4", status="failed", error="boom"))
    recovered = J.JobStore(path).recover_interrupted()
    assert [x.id for x in recovered] == [j.id]
    store2 = J.JobStore(path)
    assert store2.get(j.id).status == "interrupted"
    assert store2.requeue_retryable() == 2        # interrupted + failed
    assert all(x.status == "queued" and not x.error for x in store2.jobs)
    print("interrupted recovery + retry OK")

def test_settings_never_writes_plain_key_when_protected():
    tmp = tempfile.mkdtemp(); os.environ["APPDATA"] = tmp
    real_protect, real_unprotect = secrets_store.protect, secrets_store.unprotect
    secrets_store.protect = lambda s: "DPAPI-BLOB" if s else None
    secrets_store.unprotect = lambda b: "secret-key" if b == "DPAPI-BLOB" else ""
    try:
        # settings module imported the same module object, so patching works
        s = Settings(); s.gemini_api_key = "secret-key"; s.remember_key = True; s.save()
        raw = open(Settings.path(), encoding="utf-8").read()
        assert "secret-key" not in raw and "DPAPI-BLOB" in raw, raw
        assert Settings.load().gemini_api_key == "secret-key"
        s.remember_key = False; s.save()
        raw = open(Settings.path(), encoding="utf-8").read()
        assert "secret-key" not in raw and "DPAPI-BLOB" not in raw
    finally:
        secrets_store.protect, secrets_store.unprotect = real_protect, real_unprotect
    print("settings key protection OK")

def test_voice_cache_reuse_and_retry():
    cache = tempfile.mkdtemp()
    calls = {"n": 0}
    def flaky(text):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("temporary voice failure")
        return np.ones(2400, dtype=np.float32) * 0.1
    a, cached = pipeline.synth_with_cache(flaky, "Hello.", cache, "k1", log=lambda m: None)
    assert not cached and calls["n"] == 2 and len(a) == 2400   # retried once, then cached
    def must_not_run(text):
        raise AssertionError("synth ran despite cache")
    a2, cached2 = pipeline.synth_with_cache(must_not_run, "Hello.", cache, "k1", log=lambda m: None)
    assert cached2 and np.allclose(a, a2)                       # resume reuses the chunk
    def always_fail(text):
        raise RuntimeError("nope")
    try:
        pipeline.synth_with_cache(always_fail, "Bye.", cache, "k2", log=lambda m: None, attempts=2)
        raise AssertionError("expected failure")
    except RuntimeError as e:
        assert "after 2 tries" in str(e)
    print("voice cache reuse + retry OK")

def test_cache_key_changes_with_voice():
    s = Settings()
    k1 = pipeline.voice_cache_key(s, "Hello.")
    s.tts_voice = "Other"
    assert pipeline.voice_cache_key(s, "Hello.") != k1
    assert pipeline.voice_cache_key(s, "Hello!") != pipeline.voice_cache_key(s, "Hello.")
    print("voice cache key OK")

if __name__ == "__main__":
    test_job_store_roundtrip_and_queue()
    test_interrupted_recovery_and_retry()
    test_settings_never_writes_plain_key_when_protected()
    test_voice_cache_reuse_and_retry()
    test_cache_key_changes_with_voice()
    print("ALL JOB TESTS PASSED")
