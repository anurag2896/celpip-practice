# CELPIP-General practice: Speaking & Writing

A small app that runs on your Mac and imitates the CELPIP-General **Speaking** and **Writing** sections.
It uses the same tasks and timers as the real test, records your voice, and saves every answer on your computer.
Afterwards you give one file to Claude or ChatGPT to get a score and feedback based on the official CELPIP rubric.

Everything is free and stays on your Mac. Recordings are never uploaded anywhere by the app.

## Starting it

Double-click **`Start CELPIP Practice.command`** in this folder.

- **First time only:** a Terminal window sets things up for a few minutes. It needs internet once, to download Python packages and the speech-to-text model (about 750 MB in total, all kept inside this folder). macOS may ask whether you want to open the file; choose **Open**.
- Your web browser then opens the app at `http://127.0.0.1:8642`.
- **Keep the Terminal window open while you practise.** Close it when you are done.
- When a speaking test starts, the browser asks to use the microphone. Choose **Allow**. If you said no by mistake, click the microphone or lock icon in the address bar and allow it. Also check **System Settings → Privacy & Security → Microphone** and make sure your browser is switched on there.

Chrome, Safari, Edge and Firefox all work.

## Profiles

The first screen asks **who is practising**: **Practice 1** (the default, preselected, so press Enter) or **Practice 2**. Each person has their own:
- practice sessions, recordings and scores (in `sessions/practice-1/` and `sessions/practice-2/`),
- list of past sessions,
- "next unused question" tracking, so one person's practice doesn't use up the other's fresh questions,
- target level (both start at CELPIP 10–11; change it on the home page under Settings).

To switch person, click the name at the top right, or "Switch profile" on the home page. Profiles are stored in `profiles.json`.

## What you can do

- **Writing test:** Task 1 (email, 27 minutes) and Task 2 (survey, 26 minutes).
- **Speaking test:** Tasks 1–8. The real test starts with an unscored practice task; this app leaves it out.
- **Full test:** Writing then Speaking, the same order as the real test.
- **A single task:** any one task, either the next question you haven't done yet or one you pick.
- **Stop at any time:** click **Exit test** (top right). Everything you have answered so far is already saved, and the session appears under Past sessions.
- **System check:** a 1-minute test of the microphone, the voice cue, saving to disk and transcription. Run it before your first test, or if something seems wrong.
- **Past sessions:** replay your recordings, reread your writing, read the automatic transcripts, and see a score once you have one.

There are 19–20 questions per task. The app gives each person questions they haven't used before first.

## How closely it follows the real test

| | Real CELPIP-General | This app |
|---|---|---|
| Speaking task timings | An unscored practice task, then Tasks 1–8 with the prep and speaking times below | Tasks 1–8 only (the unscored practice task is left out) |
| Prep → recording | When prep time ends the screen moves on by itself, you hear "Start speaking now", and recording begins | Same (spoken by your Mac's built-in voice) |
| Skipping | Not possible in speaking | Not possible (only **Exit test**, which ends the session) |
| Task 4 picture | Uses the same picture as Task 3 | Same in full speaking tests |
| Task 5 | Part 1: choose 1 of 2 options in 60 s (no speaking; the left one is used if you don't choose). Part 2: 60 s prep, then 60 s to persuade someone who prefers a third option | Same |
| Writing timings | Task 1: 27 min, Task 2: 26 min, 150–200 words each | Same, with a live word count |
| Writing tools | Timer, word counter and spell-check; you may finish a task early | Same: spell-check can be switched off on the home page; **Next** finishes a task early |
| When time runs out | The answer is saved and the test moves on | Same |

| Speaking task | Prep | Speaking |
|---|---|---|
| 1. Giving Advice | 30 s | 90 s |
| 2. Talking about a Personal Experience | 30 s | 60 s |
| 3. Describing a Scene | 30 s | 60 s |
| 4. Making Predictions | 30 s | 60 s |
| 5. Comparing and Persuading | 60 s choose + 60 s prep | 60 s |
| 6. Dealing with a Difficult Situation | 60 s | 60 s |
| 7. Expressing Opinions | 30 s | 90 s |
| 8. Describing an Unusual Situation | 30 s | 60 s |

**Sources** (official; local copies of the PDFs are kept in `reference/` on the Mac, but not uploaded to GitHub because they are Prometric's copyrighted files):
- *Speaking Pro: Target 9+ Study Pack* (Prometric, 2026): the speaking task table with prep and speaking times, how Task 5 works, and auto-advance with "Start speaking now".
- *Writing Pro: Target 9+ Study Pack* (Prometric, 2026): "27 minutes to complete Task 1 and 26 minutes to complete Task 2".
- *CELPIP Guidebook for Test Takers* (July 2026): Speaking 15 minutes and Writing 53 minutes; the test includes a personal timer, word counter and spell-check.
- celpip.ca, *Test Format & Scoring* (celpip.ca/test-format-scoring): the official task names and the score levels.
- *CELPIP Performance Standards* (Prometric, 2023): the scoring dimensions. See `SCORING.md`.

One detail is **not** stated in those official documents:
- **The 150–200 word range.** It is shown in the task instructions of practice tests and quoted by many prep sites, not in the PDFs above.

## Where your answers are saved

In the `sessions/` folder, with one folder per person. Each practice session gets its own folder, named with the date and time it started:

```
sessions/
  practice-1/
  practice-2/
  └─ 2026-11-28_09-15-02_full-test/
    SESSION.md                         ← everything in one file: questions, answers, transcripts, rubric
    session.json                       ← timings and details (for programs)
    writing-1-email/
      question.md                      ← exactly what was on screen
      response.txt                     ← your writing (saved every 5 seconds while you type)
      meta.json                        ← start/end time, time used, word count, how it ended
    speaking-01-giving-advice/
      question.md
      response.wav                     ← your recording
      transcript.txt                   ← automatic transcript + speaking speed and pauses
      meta.json
    ...
```

Folder types are `full-test`, `speaking-test`, `writing-test`, or `single-<task>` (for example `single-advice`).

## Getting a score and feedback

Open **Past sessions → Open** to compare independent Claude and ChatGPT reports.
Use **Score with Claude** or **Score with ChatGPT** once the transcripts are ready.
Automatic scoring uses the installed, signed-in Claude Code or Codex client and
sends the session text to that provider. Each report applies the same rubric in
`SCORING.md`, including per-task levels, feedback and the gap to the profile target.
Speaking scores use transcripts and delivery measurements, so listenability is provisional.

You can also attach `SESSION.md` in either chat app and ask for scoring using the
embedded guide. Paste the finished report into its matching column. Reports are
saved as `SCORE-claude.md` and `SCORE-chatgpt.md` in the session folder. The existing
Claude Code filename, `SCORE.md`, still loads in the Claude column.

## About the transcripts (how accurate they are)

Speech is turned into text **on your Mac, offline**, using *faster-whisper* with OpenAI's open-source Whisper `small.en` model.

- On clear speech it is usually about 90–95% word-accurate or better. In my tests with a computer voice, a full 60-second answer and a short answer full of "um"s and "uh"s both came back word for word.
- It can mishear names and unusual words. With a strong accent or a noisy room it makes more mistakes.
- **Fillers ("um", "uh") are kept.** Each recording is transcribed twice: once asking Whisper to keep fillers, and once with normal settings as a safety check. The filler version is used unless it skipped part of your answer (this happened in testing with a recording that started mid-sentence). In that case the normal version is used and the transcript says fillers may be missing. Each transcript also gives a filler count, plus pause counts and speaking speed.
- It may quietly fix a small grammar slip, so the transcript can look a little better than what you said.
- **Tone of voice is measured from the audio.** Each transcript ends with a "voice and tone" block. It shows how much your pitch rises and falls (lively or flat), whether your voice gets flatter or quieter towards the end, and how steady the volume is. The scorer uses this, together with whether your *wording* suits the listener, to comment on tone in every speaking task. These are rough automatic measurements: they cannot judge pronunciation, so Listenability is still marked provisional.
- Transcripts appear about 10–20 seconds after each recording, and missing ones are made automatically the next time the app starts. You can also run `.venv/bin/python transcribe.py sessions/<session-folder>` in Terminal.

## The questions and pictures

There are 214 questions in all, 19–20 per task.
- The first 4–5 per task were written for this app in the CELPIP style.
- The rest were added later with ChatGPT.
- None are meant to be copied from official or commercial practice tests.

Pictures:
- The photo-style pictures (`web/images/*.jpg`) were added with ChatGPT. Their source and licence weren't recorded, so treat them as **for personal practice only** and don't publish them.
- The original simple drawings (`*.svg`, made by `tools/make_images.py`) are CC0, which means free to reuse.
- The written description of each picture is saved with the session, so the scorer knows what you were looking at.

To add questions, edit `web/questions.json`.

## Files in this folder

| File | What it is |
|---|---|
| `Start CELPIP Practice.command` | Double-click to start |
| `setup.sh` | One-time setup (run automatically by the start file) |
| `server.py` | The small local server that saves files to disk |
| `transcribe.py` | Offline speech-to-text |
| `voice_analysis.py` | Measures tone of voice (pitch variation, fading) from each recording |
| `web/` | The app's pages, questions and pictures |
| `SCORING.md` | The scoring guide, based on the official CELPIP performance standards |
| `reference/` | The official CELPIP PDFs used as sources |
| `profiles.json` | The two profiles and each person's target level |
| `sessions/` | Your saved practice sessions |
| `selftest/` | The last System check recording (overwritten each time) |
| `.venv/`, `.tools/`, `models/` | The Python environment and speech model (re-created by `setup.sh`; safe to delete) |
