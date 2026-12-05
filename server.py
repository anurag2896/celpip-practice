"""Local server for the CELPIP practice app.

Serves the web interface on http://127.0.0.1:8642 and saves every response
to the "sessions" folder next to this file. Only reachable from this Mac.
"""
import json
import mimetypes
import os
import time
import queue
import re
import sys
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

import scoring

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
SESSIONS = HERE / "sessions"
PROFILES = HERE / "profiles.json"   # who is practising, and each person's target level
DEFAULT_PROFILES = {"default": "practice-1", "profiles": [
    {"id": "practice-1", "name": "Practice 1", "target_level": "10-11"},
    {"id": "practice-2", "name": "Practice 2", "target_level": "10-11"}]}
SELFTEST = HERE / "selftest"   # scratch folder for the System check page (not a practice session)
PORT = 8642
SAFE = re.compile(r"^[A-Za-z0-9_.-]+$")

# ---------------------------------------------------------------- transcription
_jobs: "queue.Queue[Path]" = queue.Queue()
_status = {}  # str(wav path) -> "queued" | "running" | "done" | "error: ..."
_transcriber = {"available": None, "error": None}


def transcriber_available():
    if _transcriber["available"] is None:
        try:
            import faster_whisper  # noqa: F401
            _transcriber["available"] = (HERE / "models").exists()
            if not _transcriber["available"]:
                _transcriber["error"] = "Whisper model not downloaded yet (run setup.sh)."
        except Exception as e:  # not installed
            _transcriber["available"] = False
            _transcriber["error"] = f"faster-whisper not installed ({e}). Run setup.sh."
    return _transcriber["available"]


def queue_transcription(wav: Path):
    if not transcriber_available():
        return
    _status[str(wav)] = "queued"
    _jobs.put(wav)


def _worker():
    import transcribe
    while True:
        wav = _jobs.get()
        try:
            _status[str(wav)] = "running"
            transcribe.transcribe_file(wav)
            _status[str(wav)] = "done"
            write_summary(wav.parent.parent)
        except Exception as e:
            _status[str(wav)] = f"error: {e}"
            print("Transcription failed for", wav, e, file=sys.stderr)


# ---------------------------------------------------------------- session files
def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_profiles():
    try:
        return json.loads(PROFILES.read_text())
    except Exception:
        return json.loads(json.dumps(DEFAULT_PROFILES))


def get_profile(pid):
    return next((p for p in load_profiles()["profiles"] if p["id"] == pid), None)


def find_session(sid):
    """Sessions live in sessions/<profile>/<session-id>/."""
    if not sid or not SAFE.match(sid):
        return None
    for p in load_profiles()["profiles"]:
        d = SESSIONS / p["id"] / sid
        if (d / "session.json").exists():
            return d
    return None


def load_session(sdir: Path):
    return json.loads((sdir / "session.json").read_text())


def save_session(sdir: Path, data):
    tmp = sdir / "session.json.tmp"
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(sdir / "session.json")


def question_markdown(q: dict) -> str:
    """Plain-text copy of exactly what was shown on screen."""
    out = [f"# {q.get('section', '').title()} – {q.get('task_label', '')}: {q.get('task_name', '')}",
           f"Question ID: {q.get('id', '')}", ""]
    t = q.get("timing", {})
    if t:
        out.append("Timing: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in t.items()))
        out.append("")
    if q.get("prompt"):
        out += ["## Prompt", q["prompt"], ""]
    if q.get("instructions"):
        out += ["## Instructions", q["instructions"], ""]
    if q.get("bullets"):
        out += [f"- {b}" for b in q["bullets"]] + [""]
    for key, title in (("options", "Options"), ("part2_options", "Part 2 – the other person's option")):
        if q.get(key):
            out.append(f"## {title}")
            for o in q[key]:
                out.append(f"**{o.get('label', '')}: {o.get('name', '')}**")
                out += [f"- {d}" for d in o.get("details", [])]
                out.append("")
    if q.get("part2_prompt"):
        out += ["## Part 2 prompt", q["part2_prompt"], ""]
    if q.get("image"):
        out += ["## Picture shown", f"File: web/{q['image']}",
                f"Description (for the scorer): {q.get('image_description', '')}", ""]
    if q.get("word_range"):
        out += [f"Expected length: {q['word_range'][0]}-{q['word_range'][1]} words", ""]
    return "\n".join(out)


def session_summary(sdir: Path, s):
    """Return one readable file with every question, response and the scoring guide."""
    lines = [f"# CELPIP practice session {s['id']}", "",
             f"- Mode: {s.get('mode')}",
             f"- Started: {s.get('started_at')}",
             f"- Finished: {s.get('finished_at') or 'not finished'}",
             f"- Responses saved: {len(s.get('items', []))}",
             f"- Test taker: **{(get_profile(s.get('profile')) or {}).get('name', s.get('profile', 'unknown'))}**",
             f"- **Test taker's target: CELPIP {(get_profile(s.get('profile')) or {}).get('target_level', '10-11')}** – score honestly, then explain "
             "for every task exactly what is missing to reach this target (see 'Target level' in the scoring guide).", "",
             "> **To the AI scoring this file (Claude, ChatGPT, or another assistant):** this one file holds",
             "> everything needed. It lists each CELPIP-General practice question and the test taker's response",
             "> (written text, or an automatic transcript of the spoken answer with delivery statistics).",
             "> The official scoring rubric and the scoring procedure are at the end, under \"Scoring guide\".",
             "> Please score every response with that guide, using its output format, and give specific feedback.", ""]
    for it in s.get("items", []):
        d = sdir / it["folder"]
        lines += ["---", "", f"## {it.get('task_label', '')}: {it.get('task_name', '')}  (`{it['folder']}/`)", ""]
        lines.append(f"- Started: {it.get('started_at')}  Ended: {it.get('ended_at')}")
        if it.get("section") == "speaking":
            lines.append(f"- Prep time allowed: {it.get('prep_seconds')} s; response time allowed: "
                         f"{it.get('response_seconds')} s; recorded: {it.get('recorded_seconds')} s")
        else:
            used = it.get('time_used_seconds') or 0
            lines.append(f"- Time allowed: {(it.get('response_seconds') or 0) // 60} min; time used: "
                         f"{used // 60} min {used % 60} s; words: {it.get('word_count')}; "
                         f"ended by: {it.get('ended_by')}")
        if it.get("choice"):
            lines.append(f"- Option chosen: {it['choice']}")
        lines.append("")
        qmd = d / "question.md"
        if qmd.exists():
            qtext = re.sub(r"(?m)^(#+) ", r"###\1 ", qmd.read_text().strip())
            lines += ["### Question", "", qtext, ""]
        if (d / "response.txt").exists():
            lines += ["### Written response", "", (d / "response.txt").read_text().strip(), ""]
        if (d / "response.wav").exists():
            lines += ["### Spoken response", f"Audio: `{it['folder']}/response.wav`", ""]
            if (d / "transcript.txt").exists():
                lines += ["```", (d / "transcript.txt").read_text().strip(), "```", ""]
            else:
                lines += ["(Transcript not made yet – run: .venv/bin/python transcribe.py "
                          f"sessions/{s['id']})", ""]
    guide = HERE / "SCORING.md"
    if guide.exists():
        lines += ["", "---", "", "# Scoring guide (copied from SCORING.md)", "",
                  re.sub(r"(?m)^(#+) ", r"#\1 ", guide.read_text())]
    return "\n".join(lines) + "\n"


def write_summary(sdir: Path):
    try:
        s = load_session(sdir)
    except (OSError, ValueError):
        return
    (sdir / "SESSION.md").write_text(session_summary(sdir, s), encoding="utf-8")


def usage_counts(pid):
    counts = {}
    for sj in (SESSIONS / pid).glob("*/session.json"):
        try:
            for it in json.loads(sj.read_text()).get("items", []):
                counts[it.get("question_id")] = counts.get(it.get("question_id"), 0) + 1
        except Exception:
            pass
    return counts


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "CELPIPPractice/1.0"

    def log_message(self, fmt, *args):  # keep the terminal quiet except errors
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write("%s\n" % (fmt % args))

    # helpers
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path):
        if not path.is_file():
            return self.send_json({"error": "not found"}, 404)
        data = path.read_bytes()
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix in (".md", ".txt"):
            ctype = "text/plain; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def session_dir(self, sid):
        return find_session(sid)

    def profile_param(self, url):
        pid = parse_qs(url.query).get("profile", [""])[0]
        return pid if get_profile(pid) else None

    # routes
    def do_GET(self):
        url = urlparse(self.path)
        parts = [unquote(p) for p in url.path.strip("/").split("/") if p]
        if not parts:
            return self.send_file(WEB / "index.html")
        if parts[0] == "api":
            if parts[1:] == ["questions"]:
                q = json.loads((WEB / "questions.json").read_text())
                pid = self.profile_param(url)
                q["usage"] = usage_counts(pid) if pid else {}
                return self.send_json(q)
            if parts[1:] == ["profiles"]:
                return self.send_json(load_profiles())
            if parts[1:] == ["status"]:
                return self.send_json({"transcriber": transcriber_available(),
                                       "transcriber_error": _transcriber["error"],
                                       "sessions_folder": str(SESSIONS)})
            if parts[1:] == ["sessions"]:
                pid = self.profile_param(url)
                if not pid:
                    return self.send_json({"error": "unknown profile"}, 400)
                out = []
                for sj in sorted((SESSIONS / pid).glob("*/session.json"), reverse=True):
                    try:
                        s = json.loads(sj.read_text())
                        out.append({k: s.get(k) for k in ("id", "mode", "title", "started_at", "finished_at")}
                                   | {"count": len(s.get("items", [])),
                                      "scored": any(scoring.report_for(sj.parent, provider) for provider in scoring.PROVIDERS)})
                    except Exception:
                        pass
                return self.send_json(out)
            if len(parts) == 4 and parts[1] == "sessions" and parts[3] == "scores":
                d = self.session_dir(parts[2])
                return self.send_json(scoring.reports(d)) if d else self.send_json({"error": "no such session"}, 404)
            if len(parts) == 3 and parts[1] == "sessions":
                d = self.session_dir(parts[2])
                if not d:
                    return self.send_json({"error": "no such session"}, 404)
                s = load_session(d)
                for it in s.get("items", []):
                    f = d / it["folder"]
                    it["has_audio"] = (f / "response.wav").exists()
                    it["transcript"] = (f / "transcript.txt").read_text() if (f / "transcript.txt").exists() else None
                    it["transcript_status"] = _status.get(str(f / "response.wav"))
                    it["question"] = json.loads((f / "question.json").read_text()) if (f / "question.json").exists() else None
                    it["text"] = (f / "response.txt").read_text() if (f / "response.txt").exists() else None
                s["scores"] = scoring.reports(d)
                s["path"] = str(d)
                s["profile"] = d.parent.name
                return self.send_json(s)
            return self.send_json({"error": "unknown"}, 404)
        if parts[0] == "sessions" and len(parts) >= 3 and all(SAFE.match(p) for p in parts[1:]):
            return self.send_file(SESSIONS.joinpath(*parts[1:]))
        # static web files
        if all(SAFE.match(p) for p in parts):
            return self.send_file(WEB.joinpath(*parts))
        self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        url = urlparse(self.path)
        parts = [unquote(p) for p in url.path.strip("/").split("/") if p]
        if parts[:2] == ["api", "profiles"] and len(parts) == 3:   # change a profile's target level
            req = json.loads(self.body() or b"{}")
            data = load_profiles()
            prof = next((p for p in data["profiles"] if p["id"] == parts[2]), None)
            if not prof:
                return self.send_json({"error": "unknown profile"}, 404)
            t = str(req.get("target_level", prof["target_level"]))
            if not re.fullmatch(r"\d{1,2}(-\d{1,2})?", t):
                return self.send_json({"error": "bad target"}, 400)
            prof["target_level"] = t
            PROFILES.write_text(json.dumps(data, indent=2))
            for sj in (SESSIONS / prof["id"]).glob("*/session.json"):   # summaries carry the new target
                write_summary(sj.parent)
            return self.send_json(prof)
        if parts[:2] == ["api", "selftest"]:
            return self.selftest(parts[2] if len(parts) > 2 else "")
        if parts[:2] != ["api", "sessions"]:
            return self.send_json({"error": "unknown"}, 404)
        if len(parts) == 2:  # create a session
            req = json.loads(self.body() or b"{}")
            pid = req.get("profile")
            if not get_profile(pid):
                return self.send_json({"error": "choose a profile first"}, 400)
            mode = re.sub(r"[^a-z0-9-]", "", req.get("mode", "practice"))[:30] or "practice"
            stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            sid = f"{stamp}_{mode}"
            d = SESSIONS / pid / sid
            n = 2
            while d.exists():
                sid = f"{stamp}_{mode}-{n}"; d = SESSIONS / pid / sid; n += 1
            d.mkdir(parents=True)
            save_session(d, {"id": sid, "profile": pid, "mode": mode, "title": req.get("title", ""),
                             "started_at": now_iso(), "finished_at": None, "items": []})
            write_summary(d)
            return self.send_json({"id": sid, "path": str(d)})
        d = self.session_dir(parts[2])
        if not d:
            return self.send_json({"error": "no such session"}, 404)
        action = parts[3] if len(parts) > 3 else ""
        if action == "scores" and len(parts) == 5:
            provider = parts[4]
            if provider not in scoring.PROVIDERS:
                return self.send_json({"error": "Unknown scoring provider."}, 404)
            if self.headers.get("Content-Type", "").split(";", 1)[0] != "application/json":
                return self.send_json({"error": "Expected a JSON request."}, 415)
            if not self.headers.get("Content-Length", "").isdigit() or int(self.headers["Content-Length"]) > 8 * scoring.REPORT_LIMIT:
                return self.send_json({"error": "Invalid request size."}, 413)
            try:
                req = json.loads(self.body())
                if not isinstance(req, dict):
                    raise ValueError("Expected a JSON object.")
                if "report" in req:
                    scoring.import_report(d, provider, req["report"])
                else:
                    session = load_session(d)
                    items = [it for it in session.get("items", [])
                             if it["folder"] != "speaking-00-practice"]
                    if any(it.get("section") == "speaking" and (d / it["folder"] / "response.wav").is_file()
                           and not (d / it["folder"] / "transcript.txt").is_file() for it in items):
                        return self.send_json({"error": "Wait for the speaking transcripts or click Transcribe now."}, 409)
                    if not any((d / it["folder"] / name).is_file()
                               for it in items for name in ("response.txt", "transcript.txt")):
                        return self.send_json({"error": "This session has no scored responses yet."}, 409)
                    summary = session_summary(d, session)
                    scoring.start(d, provider, summary)
            except ValueError as error:
                return self.send_json({"error": str(error)}, 400)
            return self.send_json(scoring.reports(d))
        if action == "item":
            req = json.loads(self.body())
            folder = req.get("folder", "")
            if not SAFE.match(folder):
                return self.send_json({"error": "bad folder"}, 400)
            f = d / folder
            f.mkdir(exist_ok=True)
            q = req.pop("question", None) or {}
            text = req.pop("text", None)
            if q:
                (f / "question.md").write_text(question_markdown(q))
                (f / "question.json").write_text(json.dumps(q, indent=2))
            if text is not None:
                (f / "response.txt").write_text(text)
            meta = {k: v for k, v in req.items()}
            meta["question_id"] = q.get("id", meta.get("question_id"))
            meta["saved_at"] = now_iso()
            s = load_session(d)
            items = [i for i in s["items"] if i["folder"] != folder]
            old = next((i for i in s["items"] if i["folder"] == folder), {})
            merged = old | meta
            items.append(merged)
            items.sort(key=lambda i: i["folder"])
            s["items"] = items
            save_session(d, s)
            (f / "meta.json").write_text(json.dumps(merged, indent=2))
            write_summary(d)
            return self.send_json({"ok": True, "path": str(f)})
        if action == "audio":
            folder = parse_qs(url.query).get("folder", [""])[0]
            if not SAFE.match(folder):
                return self.send_json({"error": "bad folder"}, 400)
            f = d / folder
            f.mkdir(exist_ok=True)
            data = self.body()
            if data[:4] != b"RIFF":
                return self.send_json({"error": "expected a WAV file"}, 400)
            (f / "response.wav").write_bytes(data)
            queue_transcription(f / "response.wav")
            write_summary(d)
            return self.send_json({"ok": True, "bytes": len(data), "path": str(f / "response.wav")})
        if action == "reveal":  # show the session folder in Finder (this Mac only)
            import subprocess
            target = d / "SESSION.md"
            subprocess.run(["open", "-R", str(target if target.exists() else d)], check=False)
            return self.send_json({"ok": True})
        if action == "finish":
            s = load_session(d)
            s["finished_at"] = now_iso()
            save_session(d, s)
            write_summary(d)
            return self.send_json({"ok": True})
        if action == "transcribe":
            n = 0
            for wav in d.glob("*/response.wav"):
                if not (wav.parent / "transcript.txt").exists() and _status.get(str(wav)) not in ("queued", "running"):
                    queue_transcription(wav); n += 1
            return self.send_json({"queued": n, "available": transcriber_available(),
                                   "error": _transcriber["error"]})
        self.send_json({"error": "unknown"}, 404)

    do_PUT = do_POST

    def selftest(self, step):
        """System check: prove that files really reach the disk and that transcription runs."""
        SELFTEST.mkdir(exist_ok=True)
        if step == "write":
            data = self.body()
            if data[:4] != b"RIFF":
                return self.send_json({"ok": False, "error": "expected a WAV recording"}, 400)
            f = SELFTEST / "response.wav"
            f.write_bytes(data)
            back = f.read_bytes()  # read it back from disk to confirm
            return self.send_json({"ok": back == data, "bytes": len(back), "path": str(f),
                                   "sessions_folder": str(SESSIONS),
                                   "sessions_writable": os.access(SESSIONS, os.W_OK)})
        if step == "transcribe":
            if not transcriber_available():
                return self.send_json({"ok": False, "error": _transcriber["error"]})
            try:
                import transcribe
                t0 = time.time()
                stats = transcribe.transcribe_file(SELFTEST / "response.wav")
                text = json.loads((SELFTEST / "transcript.json").read_text())["text"]
                return self.send_json({"ok": True, "text": text, "seconds": round(time.time() - t0, 1),
                                       "stats": {k: (float(v) if hasattr(v, "item") else v) for k, v in stats.items()}})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
        return self.send_json({"error": "unknown"}, 404)


def main():
    SESSIONS.mkdir(exist_ok=True)
    if not PROFILES.exists():
        PROFILES.write_text(json.dumps(DEFAULT_PROFILES, indent=2))
    for p in load_profiles()["profiles"]:
        (SESSIONS / p["id"]).mkdir(exist_ok=True)
    threading.Thread(target=_worker, daemon=True).start()
    port = PORT
    for _ in range(10):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            port += 1
    else:
        sys.exit("Could not find a free port.")
    url = f"http://127.0.0.1:{port}/"
    print(f"CELPIP practice app running at {url}")
    print(f"Responses are saved in: {SESSIONS}")
    print("Leave this window open while practising. Close it (or press Ctrl+C) to stop.")
    # Transcribe anything left over from a previous run.
    if transcriber_available():
        for wav in SESSIONS.glob("*/*/*/response.wav"):
            if not (wav.parent / "transcript.txt").exists():
                queue_transcription(wav)
    if "--open" in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
