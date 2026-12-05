"""Offline speech-to-text for saved speaking responses.

Uses faster-whisper (an open-source re-implementation of OpenAI's Whisper)
with the "small.en" English model, running entirely on this Mac's CPU.
Nothing is sent over the internet once the model has been downloaded.

Usage:
  .venv/bin/python transcribe.py --download-model        # one-time model download
  .venv/bin/python transcribe.py sessions/<session>      # transcribe anything missing
  .venv/bin/python transcribe.py sessions/<session> --force   # redo all
"""
import json
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL_NAME = "small.en"
MODEL_DIR = HERE / "models"
PAUSE_SECONDS = 1.0  # a gap between words longer than this counts as a pause

_model = None
_model_lock = threading.Lock()


def get_model():
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8",
                                  download_root=str(MODEL_DIR))
        return _model


def load_wav(path: Path):
    """Read a 16-bit PCM WAV into 16 kHz mono float32 (what Whisper expects)."""
    import wave
    import numpy as np
    with wave.open(str(path), "rb") as w:
        rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError(f"Expected 16-bit WAV, got {8 * width}-bit")
    a = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    if rate != 16000 and len(a):
        n = int(len(a) * 16000 / rate)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return a


FILLER_PROMPT = "Umm, let me think, like, hmm... Okay, uh, so I would say, you know, it's, er, um, good."
FILLERS = {"um", "umm", "uh", "uhh", "er", "erm", "ah", "hmm", "mm"}


def _run(model, audio, prompt):
    segments, info = model.transcribe(
        audio, language="en", beam_size=5, word_timestamps=True,
        vad_filter=False, condition_on_previous_text=False, initial_prompt=prompt)
    seg_out, words = [], []
    for s in segments:
        seg_out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
        for w in (s.words or []):
            words.append({"start": w.start, "end": w.end, "word": w.word})
    return seg_out, words, info


def _core_words(words):
    return [w for w in words if w["word"].strip(" ,.!?-").lower() not in FILLERS]


def transcribe_file(audio_path: Path) -> dict:
    """Transcribe one response.wav and write transcript.txt + transcript.json beside it.

    Two passes: (1) "verbatim" asks Whisper to keep fillers like um/uh; (2) "safe" uses
    Whisper's defaults. Pass 1 occasionally skips the start of a recording, so it is only
    used when it covers the same speech as pass 2; otherwise pass 2 is used and fillers
    may be missing (the transcript says which one was used).
    """
    audio_path = Path(audio_path)
    model = get_model()
    audio = load_wav(audio_path)
    v_seg, v_words, info = _run(model, audio, FILLER_PROMPT)
    s_seg, s_words, _ = _run(model, audio, None)
    v_core, s_core = _core_words(v_words), _core_words(s_words)
    v_first = v_core[0]["start"] if v_core else 1e9
    s_first = s_core[0]["start"] if s_core else 1e9
    verbatim_ok = len(v_core) >= 0.9 * len(s_core) and v_first <= s_first + 2.0
    seg_out, words = (v_seg, v_words) if verbatim_ok else (s_seg, s_words)
    mode = ("verbatim (fillers such as um/uh kept)" if verbatim_ok else
            "standard (the filler-keeping pass missed part of the speech, so fillers may be missing)")

    text = " ".join(s["text"] for s in seg_out).strip()
    duration = round(info.duration, 1)
    n_words = len(text.split())
    speech_start = words[0]["start"] if words else 0.0
    speech_end = words[-1]["end"] if words else 0.0
    pauses = []
    for a, b in zip(words, words[1:]):
        gap = b["start"] - a["end"]
        if gap >= PAUSE_SECONDS:
            pauses.append({"at": round(a["end"], 1), "length": round(gap, 1)})
    speaking_span = max(speech_end - speech_start, 0.001)
    stats = {
        "model": f"faster-whisper {MODEL_NAME}",
        "recording_seconds": duration,
        "first_word_at_seconds": round(speech_start, 1),
        "last_word_at_seconds": round(speech_end, 1),
        "silence_at_end_seconds": round(max(duration - speech_end, 0), 1),
        "transcript_mode": mode,
        "word_count": n_words,
        "filler_words": sum(1 for w in words if w["word"].strip(" ,.!?-").lower() in FILLERS),
        "words_per_minute": round(n_words / speaking_span * 60) if words else 0,
        "pauses_over_1s": len(pauses),
        "longest_pause_seconds": max((p["length"] for p in pauses), default=0),
    }
    try:
        import voice_analysis
        voice = voice_analysis.analyse(audio)
    except Exception as e:  # tone measures are extra; never lose the transcript over them
        voice = {"voice_note": f"could not measure ({e})"}
    out_dir = audio_path.parent
    (out_dir / "transcript.json").write_text(json.dumps(
        {"text": text, "stats": stats, "voice": voice, "pauses": pauses, "segments": seg_out}, indent=2, default=float))
    lines = [
        "# Automatic transcript (faster-whisper small.en, offline)",
        f"# Mode: {mode}",
        "# Machine transcription: may miss some fillers, smooth over small grammar slips,",
        "# and mishear names. Listen to response.wav when in doubt.",
        "",
        text or "[no speech detected]",
        "",
        "--- delivery statistics (from word timings) ---",
    ]
    lines += [f"{k}: {v}" for k, v in stats.items()]
    if pauses:
        lines.append("pauses (start second: length): " +
                     ", ".join(f"{p['at']}s: {p['length']}s" for p in pauses))
    lines += ["", "--- voice and tone (measured from the audio; rough indicators) ---"]
    lines += [f"{k}: {v}" for k, v in voice.items()]
    (out_dir / "transcript.txt").write_text("\n".join(lines) + "\n")
    return stats


def transcribe_session(session_dir: Path, force=False, log=print):
    done = 0
    for wav in sorted(Path(session_dir).glob("**/response.wav")):
        if not force and (wav.parent / "transcript.txt").exists():
            continue
        log(f"Transcribing {wav.relative_to(session_dir)} ...")
        stats = transcribe_file(wav)
        log(f"  {stats['word_count']} words, {stats['words_per_minute']} wpm")
        done += 1
    return done


def main(argv):
    if "--download-model" in argv:
        get_model()
        print(f"Model '{MODEL_NAME}' is ready in {MODEL_DIR}")
        return
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return
    for p in paths:
        n = transcribe_session(Path(p), force="--force" in argv)
        print(f"{p}: transcribed {n} recording(s)")
        try:  # refresh the session summary so it includes the new transcripts
            import server
            server.write_summary(Path(p).resolve())
        except Exception as e:  # summary is a convenience; never fail on it
            print("(could not refresh SESSION.md:", e, ")")


if __name__ == "__main__":
    main(sys.argv[1:])
