"""Tone-of-voice measurements for a speaking response (runs offline, numpy only).

Text-only scorers (Claude, ChatGPT) cannot hear the recording, so this measures the
parts of "tone" that live in the sound itself:
  - pitch variety: lively, expressive speech moves up and down; a flat voice sounds monotone
  - loudness: overall level and how steady it is
  - fading: whether the voice gets quieter or flatter at the end of sentences/the response
These are rough acoustic indicators, not a judgement of pronunciation.
"""
import numpy as np

RATE = 16000
FRAME = int(0.05 * RATE)   # 50 ms windows (long enough for low voices)
HOP = int(0.01 * RATE)     # every 10 ms


def _frames(a):
    n = 1 + max(0, (len(a) - FRAME) // HOP)
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    return a[idx] * np.hanning(FRAME)


def _pitch(frame, fmin=70, fmax=400, threshold=0.15):
    """YIN pitch estimate (de Cheveigne & Kawahara, 2002) in Hz, or None if not clearly voiced."""
    x = frame - frame.mean()
    W = len(x) // 2
    tmax = int(RATE / fmin)
    # difference function d(tau) for tau = 0..tmax
    d = np.array([np.sum((x[:W] - x[t:t + W]) ** 2) for t in range(tmax + 1)])
    cmnd = np.ones_like(d)
    cs = np.cumsum(d[1:])
    cmnd[1:] = d[1:] * np.arange(1, tmax + 1) / np.maximum(cs, 1e-12)
    tmin = int(RATE / fmax)
    below = np.where(cmnd[tmin:] < threshold)[0]
    if not len(below):
        return None
    t = tmin + below[0]
    while t + 1 <= tmax and cmnd[t + 1] < cmnd[t]:   # walk down to the local minimum
        t += 1
    if 0 < t < tmax:                                  # parabolic interpolation for sub-sample accuracy
        a, b, c = cmnd[t - 1], cmnd[t], cmnd[t + 1]
        denom = a - 2 * b + c
        t = t + 0.5 * (a - c) / denom if denom else t
    return RATE / t


def analyse(audio):
    """audio: float32 mono at 16 kHz. Returns a dict of tone-of-voice statistics."""
    if len(audio) < RATE:
        return {}
    fr = _frames(audio)
    rms = np.sqrt((fr ** 2).mean(axis=1)) + 1e-9
    db = 20 * np.log10(rms)
    floor = np.percentile(db, 10)
    speech = db > max(floor + 12, db.max() - 40)          # frames clearly above background noise
    pitches = np.full(len(fr), np.nan)
    for i in np.where(speech)[0]:
        p = _pitch(fr[i])
        if p:
            pitches[i] = p
    voiced = ~np.isnan(pitches)
    if voiced.sum() < 50:
        return {"voice_note": "too little clear voice to measure"}
    median = float(np.median(pitches[voiced]))
    semis = 12 * np.log2(pitches / median)                 # semitones around the speaker's own middle
    semis[np.abs(semis) > 9] = np.nan                      # drop likely octave errors
    st = semis[~np.isnan(semis)]
    p10, p90 = np.percentile(st, [10, 90])
    spread = float(np.std(st))
    # compare the first and last thirds of the speaking time
    idx = np.where(speech)[0]
    third = max(1, len(idx) // 3)
    first, last = idx[:third], idx[-third:]
    vol_change = float(db[last].mean() - db[first].mean())
    def pspread(ix):
        v = semis[ix]; v = v[~np.isnan(v)]
        return float(np.std(v)) if len(v) > 20 else None
    ps_first, ps_last = pspread(first), pspread(last)
    # Thresholds are rough. On test tones with a known contour this measure reads large
    # swings about 25% low, so the bands are set lower than raw textbook values.
    if spread < 1.2:
        lively = "flat (monotone): little rise and fall"
    elif spread < 2.2:
        lively = "some variation: could be more expressive"
    else:
        lively = "lively and expressive"
    fade = None
    if ps_first and ps_last:
        fade = ("voice gets noticeably flatter towards the end" if ps_last < 0.75 * ps_first
                else "liveliness holds to the end")
    return {
        "median_pitch_hz": round(median),
        "pitch_variation_semitones": round(spread, 1),
        "pitch_range_semitones_p10_p90": round(float(p90 - p10), 1),
        "pitch_liveliness": lively,
        "volume_change_start_to_end_db": round(vol_change, 1),
        "pitch_variation_first_third": round(ps_first, 1) if ps_first is not None else None,
        "end_of_response": fade,
        "pitch_variation_last_third": round(ps_last, 1) if ps_last is not None else None,
        "voiced_share_of_recording": round(float(voiced.mean()), 2),
    }
