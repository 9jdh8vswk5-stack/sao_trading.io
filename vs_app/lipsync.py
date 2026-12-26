"""Amplitude-driven mouth movement ("lip sync") for Lecturer Mode.

Offline and cheap: the narration's loudness envelope drives a subtle
vertical warp of the lecturer's lower lip / jaw plus a soft darkening of
the mouth opening. The mouth opens on speech energy and closes in pauses.
This is NOT phoneme-perfect lip sync (no Wav2Lip-style model); it is a
conservative, realistic talking movement that never distorts the face.

Mouth centres below are normalized (x, y) in each pose image, located on
the actual asset files and verified visually. Radii are normalized too.
"""
import numpy as np
from PIL import Image

VERSION = 1  # bump when the warp/envelope changes (cache/script annotation)

# pose -> (cx, cy, rx, ry), normalized to the pose image size
MOUTH_ROI = {
    # gesture poses, 960x640
    "welcome":       (0.501, 0.391, 0.046, 0.038),
    "explaining":    (0.484, 0.430, 0.046, 0.038),
    "tablet":        (0.525, 0.428, 0.046, 0.038),
    "pointing":      (0.350, 0.428, 0.046, 0.038),
    "pointing_left": (0.651, 0.428, 0.046, 0.038),
    "warning":       (0.524, 0.446, 0.046, 0.038),
    "counting":      (0.477, 0.472, 0.046, 0.038),
    "summary":       (0.542, 0.460, 0.046, 0.038),
    "closing":       (0.538, 0.468, 0.046, 0.038),
    # reference-sheet fallback poses (portrait close-ups, front is full body)
    "front":           (0.688, 0.137, 0.075, 0.020),
    "natural":         (0.605, 0.540, 0.095, 0.048),
    "speaking":        (0.565, 0.535, 0.095, 0.048),
    "thinking":        (0.545, 0.400, 0.095, 0.048),
    "confident":       (0.570, 0.360, 0.095, 0.048),
    "confident_fist":  (0.605, 0.495, 0.095, 0.048),
}

# Cinematic Studio scenes (1920x1280, Kian integrated in the studio):
# scene key -> (cx, cy, rx, ry) normalized to the scene image, located on
# the actual assets and verified with marker overlays.
CINEMATIC_MOUTH_ROI = {
    "opening":        (0.741, 0.282, 0.022, 0.022),
    "concept":        (0.728, 0.307, 0.022, 0.022),
    "chart":          (0.740, 0.286, 0.020, 0.022),
    "warning":        (0.746, 0.294, 0.022, 0.022),
    "rule":           (0.690, 0.299, 0.022, 0.022),
    "concept_tablet": (0.720, 0.296, 0.022, 0.022),
    "summary":        (0.694, 0.295, 0.022, 0.022),
    "closing":        (0.718, 0.290, 0.022, 0.022),
}

def mouth_envelope(samples, sr, fps=24, duration=None):
    """Per-frame mouth openness 0..1 from narration audio.

    RMS in ~40 ms windows stepped at 1/fps, noise-gated against the
    clip's own loud level, then attack/release smoothed so the mouth
    opens fast on syllables and closes gently in pauses.
    """
    x = np.asarray(samples, dtype=np.float64).ravel()
    if duration is None:
        duration = len(x) / float(sr) if sr else 0.0
    n_frames = max(1, int(np.ceil(duration * fps)))
    if len(x) == 0 or sr <= 0:
        return np.zeros(n_frames, dtype=np.float32)
    win = max(1, int(0.04 * sr))
    hop = sr / float(fps)
    # cumulative energy for O(1) window RMS
    energy = np.concatenate(([0.0], np.cumsum(x * x)))
    rms = np.empty(n_frames)
    for i in range(n_frames):
        c = int(round((i + 0.5) * hop))
        a, b = max(0, c - win // 2), min(len(x), c + win // 2)
        rms[i] = np.sqrt(max(energy[b] - energy[a], 0.0) / max(1, b - a))
    ref = np.percentile(rms, 95) if n_frames > 4 else rms.max()
    if ref <= 1e-6:
        return np.zeros(n_frames, dtype=np.float32)
    level = rms / ref
    # gate: below ~12% of loud level is a pause; full open near 75%
    target = np.clip((level - 0.12) / 0.63, 0.0, 1.0) ** 0.8
    out = np.zeros(n_frames)
    cur = 0.0
    for i, t in enumerate(target):
        cur += (t - cur) * (0.55 if t > cur else 0.28)  # attack / release
        out[i] = cur
    return out.astype(np.float32)

def openness_at(envelope, t, fps=24):
    if envelope is None or len(envelope) == 0:
        return 0.0
    i = int(t * fps)
    return float(envelope[min(max(i, 0), len(envelope) - 1)])

def warp_mouth(img, cx, cy, rx, ry, openness):
    """Subtly open the mouth in a PIL RGB image; returns a new image.

    cx/cy/rx/ry are in pixels. Rows below the mouth centre are pulled
    down (jaw drop) with an elliptical feather, and the mouth opening
    darkens slightly. Amplitude is capped at ~0.5*ry so teeth/face are
    never grotesquely stretched. Pixels outside the ROI are untouched.
    """
    o = float(max(0.0, min(1.0, openness)))
    if o < 0.02 or rx < 2 or ry < 2:
        return img.copy()
    arr = np.asarray(img).astype(np.float32)
    h, w = arr.shape[:2]
    x0, x1 = max(0, int(cx - rx * 1.6)), min(w, int(cx + rx * 1.6) + 1)
    y0, y1 = max(0, int(cy - ry * 1.2)), min(h, int(cy + ry * 2.6) + 1)
    if x1 - x0 < 3 or y1 - y0 < 3:
        return img.copy()
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / rx
    # jaw profile: 0 above the lips, peak just below centre, fading to chin
    below = np.clip((yy - cy) / (ry * 2.2), 0.0, 1.0)
    profile = np.sin(np.clip(below, 0, 1) * np.pi * 0.62) ** 1.5
    profile = np.where(yy < cy - ry * 0.35, 0.0, profile)
    feather = np.exp(-(dx ** 2) * 1.15)
    amp = 0.44 * ry * o
    src_y = yy - amp * feather * profile  # sample from above -> region moves down
    # bilinear sample of the ROI from src_y (same x)
    sy = np.clip(src_y, 0, h - 1.001)
    y_lo = np.floor(sy).astype(int)
    frac = (sy - y_lo)[..., None]
    cols = np.arange(x0, x1)[None, :]
    region = arr[y_lo, cols] * (1 - frac) + arr[y_lo + 1, cols] * frac
    # soft dark mouth opening at the lip line
    dy = (yy - (cy + ry * 0.16 * o)) / (ry * 0.42)
    mouth_mask = np.exp(-((dx / 0.72) ** 2) - dy ** 2)
    region *= (1.0 - 0.34 * o * mouth_mask[..., None])
    # blend only inside an elliptical feather so edges never show
    blend = np.clip(np.exp(-(dx ** 2) * 0.55 - (((yy - cy) / (ry * 2.0)) ** 2) * 0.8), 0, 1)
    blend = np.where(yy < cy - ry * 0.9, blend * np.clip((yy - (cy - ry * 1.2)) / (ry * 0.3 + 1e-6), 0, 1), blend)
    out = arr.copy()
    out[y0:y1, x0:x1] = arr[y0:y1, x0:x1] * (1 - blend[..., None]) + region * blend[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
