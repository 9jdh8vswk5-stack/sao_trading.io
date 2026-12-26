# Video Studio (Windows desktop app)

Turns a book chapter, a text, or your own recording into a narrated explainer video in one locked look:
**Dark Cinematic Explainer (DCE-1)**. Gemini designs the script and scenes; the app renders the MP4 on your PC.

## Install (about 10 minutes, one time)
1. Install **Python 3.10, 3.11 or 3.12** from https://www.python.org/downloads/ . In the installer tick **"Add python.exe to PATH"**.
2. Unzip this folder anywhere (for example `C:\VideoStudioApp`).
3. Double-click **install_windows.bat** and wait until it says "Finished".
4. Double-click **run_app.bat** to open the app.
5. Get a Gemini API key at https://aistudio.google.com/ and paste it into the app (box 3).

Optional: double-click **self_test_windows.bat**. It builds a 1-minute test video with the offline voice (no key needed) and tells you if your PC can run the app.

## Lecturer Mode (realistic character) — Kian
**Lecturer Mode is ON by default.** When you open the app you should immediately see **Kian**
in the Preview panel on the right, a **"🎓 Lecturer Mode: ON (Kian)"** button under the
preview, and a startup log line like `lecturer character assets: 24/24 found ✓`.
If you do not see Kian, press that 🎓 button (or tick **🎓 Lecturer Mode** in step 2, or pick
the **"🎓 Lecturer chapter — Kian character (recommended)"** preset in step 1).
**Lecturer style** (step 2, under the Lecturer Mode tick box): **🎬 Cinematic Studio**
is the new default — Kian stands inside a realistic dark studio beside a glass board,
and the chapter title, board lines and chart levels are overlaid on the board (no gray
photo panel). Existing users are switched to Cinematic once automatically; choose
**Panel — framed pose photo (old style)** any time to go back, and that choice is
remembered. The style is carried by queue/batch jobs and recorded in the script JSON
(`lecturer_style`). The Preview panel shows the cinematic scene immediately on open.
Then **Kian** of
**Tenet Trading Academy** ("Plan the trade. Trade the plan.") — spiky black hair, navy suit,
white open-collar shirt, pocket square, watch — teaches
every scene beside a dark board: opening, concept, chart example (candlesticks with
Resistance / Support / Invalidation levels), common-mistake warning, the rule, summary and closing.
Poses change with the scene (welcome, explaining/tablet, pointing at the chart, warning palm,
counting the rule, summary thumbs-up, closing wave), board lines and captions are timed to
the narration, and the preview panel shows the lecturer layout before you render. The choice is
remembered, carried by queue/batch jobs, and recorded per scene in the script JSON
(`lecturer: {template, pose, board_lines}`).
**Lip sync (mouth movement)** is on by default with Lecturer Mode: his mouth opens on the
narration's loudness and closes in pauses, computed offline from the voice track (no model
download). Untick **Lip sync (mouth movement)** in step 2 for still poses. The choice is
remembered and carried by queue/batch jobs; the log prints `Lip sync ON: ...` when active.
**Channel intro** is on by default with Lecturer Mode: every video starts with the Tenet Trading
Academy intro card while Kian says "Welcome to Tenet Trading Academy. I'm Kian. Plan the trade.
Trade the plan." in the same voice as the chapter (synthesized and cached like any voice chunk,
so resume reuses it; in own-audio mode it is a silent card). Captions and the SRT include the
intro and everything after it is offset. Untick **Channel intro** in step 2 to skip it. His name
plate reads "KIAN · TENET TRADING ACADEMY" in every lecturer scene.
Honest limits: this is amplitude-driven mouth movement, not phoneme-perfect lip sync — the
jaw/lower lip move subtly with speech energy, so it reads as talking, not as exact visemes.
Scenes are still images of the same character (`vs_app/assets/lecturer/`, cinematic
studio scenes by default, gray-background pose photos for Panel style, original
reference-sheet poses as fallbacks) with a slow zoom and mouth warp; board text is an
overlay on the glass board, not part of the photo. Charts are illustrative, not real data.

## What's new in this upgrade
- **Dark cinematic UI** in four steps (Material, Video, Gemini, Make) with a queue sidebar and a live preview panel (title card, caption sample, script stats, output checklist).
- **Queue & batch:** "Add current to queue" or "Add chapters (batch)" to line up many chapters, then "Run queue" makes them one by one. The queue and history are saved, so they survive closing the app.
- **Resume & retry:** finished voice chunks are cached in each output folder (`.vs_cache`). If a render fails, is cancelled, or the app closes, press "Retry failed / resume" and finished chunks are reused instead of re-synthesized. A failing voice chunk is retried on its own first.
- **Autosave:** your last settings (mode, language, voice, minutes, title, label, focus, disclaimer, captions, preset, output folder) are restored on reopen.
- **Presets** for day-trading chapters, quick/deep explainers and Burmese, plus a one-sentence **voice preview**.
- **Progress** shows stage, elapsed time and estimated time left; errors name the job and stay in the queue for retry.
- **API key:** when remembered on Windows, the key is encrypted with DPAPI for your Windows account instead of stored as plain text.

## Using it
1. **Your material:** pick a PDF/TXT chapter (or paste text). Choose one of:
   - *Write the narration from my source (in new words)*: Gemini writes the narration. Best for book chapters.
   - *Narrate my text exactly as written*: your wording is never changed; Gemini only designs the visuals.
   - *Use my own audio + its transcript*: paste the exact transcript. The app times the graphics to your pauses.
2. **The video:** language, voice, target length (minutes), optional title and label (e.g. CHAPTER 5), optional focus ("Chapter 5 only"), and the Lecturer Mode tick box.
3. Press **1. Create script**. A `script.json` appears in your output folder. Press **Edit script file** to change any text, then save.
4. Press **2. Make video**. You get the MP4, an SRT caption file, the narration WAV and the script.

## Length
Speech runs at about 150 words per minute including pauses, plus 12 seconds of title and closing cards.
5 minutes is about 750 words; 10 minutes is about 1,500 words. The app prints the real length before and after rendering.
Rendering time depends on your PC: on one slow CPU core a 3.7 minute video took about 1.5 minutes to render plus about 2 minutes for the offline voice.

## Voices
- **Offline English voice**: free, runs on your PC. The first use downloads about 350 MB once.
- **Gemini voice**: uses your API key, supports many languages including Burmese. Model names are editable under Advanced because they change.

## Burmese (experimental)
- Burmese narration: choose Language = Burmese and Voice = Gemini.
- Burmese on-screen text and captions use "Myanmar Text" from Windows. This is NOT verified: check a finished video for broken letters.
  If it looks wrong, untick "Burn captions" and use the SRT file instead.

## Your API key
It stays on your PC. It is saved only if you tick "Remember", and on Windows it is then encrypted with DPAPI (tied to your Windows account) inside `%APPDATA%\VideoStudio\settings.json` - the plain key is not written to disk. Older plain-text entries are replaced the next time settings save.
You can instead set a Windows environment variable `GEMINI_API_KEY`. Never share the key or paste it into chats.

## Limits and honesty
- Output is 1280x720, 24 fps, 16:9 only.
- Scene layout is limited to seven templates (big word, cards, chips, compare, flow, chart, list). That keeps the look consistent.
- Own-audio timing is exact only when the recording has a clear pause between every sentence. Otherwise the app says the timing is approximate.
- PDFs that are scans (images) cannot be read. Use a text version.
- You are responsible for having the right to use the book. The app writes narration in new words by default, but publishing a book's content may need the author's permission.
- Gemini usage may cost money or hit limits depending on your plan.

## Troubleshooting
- "Python not found": reinstall Python and tick "Add to PATH".
- Install errors for `kokoro-onnx`: use Python 3.11 or 3.12, or use only the Gemini voice and remove those two lines from requirements.txt.
- Gemini errors: open Advanced and check the model names against Google's current list.
- Errors are saved to `%APPDATA%\VideoStudio\last_error.log`.

## What was tested
Tested on Linux in a virtual display: the full pipeline with all seven scene types, the offline voice, a fake Gemini that mimics the SDK, own-audio alignment, and the window itself.
Lecturer Mode tested on Linux: planner template/pose selection, 1920x1080 frame rendering for every
template, settings/job flag round-trips (tests/test_lecturer.py), and a full sample render through
the pipeline with a fake voice. The lecturer pose assets ship as .jpg plus .jpg.b64 text twins
(the app reads either) so they survive text-only sync tools.
Upgrade tested on Linux: queue/history store, interrupted-job recovery and retry, voice-chunk cache reuse and retry, settings key-protection logic (with DPAPI simulated), and the new window driving a two-job queue with a fake Gemini/render.
NOT tested: the real Gemini API calls (no key was available), the Windows batch files, Windows-specific parts (FFmpeg binary, fonts, `os.startfile`, real DPAPI encryption), and Burmese rendering.


## Updating / "I pulled but there is no character" checklist
Run these in the app folder (the folder containing `run_app.bat`), in Command Prompt:
1. `git pull`, then `git log --oneline -1` — must show the Cinematic Studio Mode commit (newer than `fdc42d0e`). If it shows an older commit, run `git pull` **in this folder** and check for errors; pulling in a different folder does not update the app you launch.
2. `dir vs_app\assets\lecturer` — you should see `cinematic_concept.jpg.b64`, `cinematic_chart.jpg.b64`, `welcome.jpg.b64`, `channel_intro.jpg.b64` and friends (`.jpg.b64` text files are normal; the app decodes them).
3. Double-click **run_app.bat**. The window title/header shows the version (`2026.12.26 · Lecturer Mode (Kian)`) and the log at the bottom prints `lecturer character assets: 24/24 found ✓` plus whether Lecturer Mode is ON or OFF.
4. Kian should be visible in the Preview panel before you create any script. If the preview says "Lecturer Mode OFF", press the **🎓 Turn Lecturer Mode ON** button under Preview.
5. Still no character? Double-click **run_app_debug.bat** (same app with a console window) and screenshot the whole window including the bottom log — that shows the version, asset count, and Lecturer Mode state.
