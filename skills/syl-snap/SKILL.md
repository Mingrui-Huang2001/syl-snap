---
name: syl-snap
description: Achieve millisecond-level word-by-word audio-to-subtitle alignment and perceptual onset calibration for cinematic videos, lyric MVs, rap/fast-delivery tracks, and beat-synced narration/reports. Style-agnostic: outputs a verified single-source-of-truth timeline (SRT / JSON / downstream renderer handoff) without prescribing visual typography or styling. Use whenever subtitles, kinetic text, or visual cues must lock tightly to exact spoken/sung word onsets.
---

# SylSnap (`syl-snap`) — Millisecond Audio-to-Word Subtitle Alignment

Lock every word, phrase split, and visual cue to the exact acoustic onset of speech or vocals—independent of visual style. Whether the final piece is a cinematic film, lyric MV, or beat-synced narration, **this skill owns timing accuracy only**; fonts, colors, layout, and motion aesthetics stay in the project's own style layer.

---

## 1. Hard Red Lines

- **Style-agnostic**: Never hardcode project-specific fonts, color palettes, brand assets, or layout coordinates inside alignment logic. Consume visual styling from a separate project config or downstream NLE/renderer.
- **Non-destructive**: Never overwrite source audio/video or existing NLE project drafts. Always write outputs to a dedicated output folder or cloned draft copy.
- **Single source of truth**: Maintain one canonical millisecond timeline (e.g., `timeline.json` / structured `CUES`) and derive every export (sentence SRT, split-word SRT, alpha video, or NLE track) from it—never hand-edit timestamps in two places.
- **16 kHz mono input for ASR**: Always resample audio to **16 kHz mono PCM WAV** before passing it to Whisper-family models. Passing 48 kHz raw arrays without resampling silently warps timestamps.

---

## 2. Alignment Pipeline

### Step 1: Audio Prep & Optional Vocal Isolation
1. Extract a clean **16 kHz mono PCM WAV** from the master video/audio via `ffmpeg` (`-vn -ac 1 -ar 16000 -c:a pcm_s16le`).
2. If an isolated instrumental/beat track is available and vocals are buried in a dense mix, optionally perform phase/gain-matched beat subtraction to inspect vocal energy bursts alongside the mix.

### Step 2: Script-Guided Word-Level Timestamps
1. Obtain the **finalized authoritative transcript or lyrics** first.
2. Run offline `faster-whisper` with `word_timestamps=True`, `vad_filter=False`, and `beam_size=5`, passing the full finalized text as `initial_prompt`. This anchors proper nouns, bilingual code-switching, and fast linked syllables.
3. **Offline stability**: Once model weights are cached locally, set `HF_HUB_OFFLINE=1` and `local_files_only=True` (CPU `compute_type="int8"`) to prevent network stalls.

### Step 3: Structural Cross-Check & Seam Verification
1. **Repeated-section symmetry**: For songs or structured pieces with repeating sections (e.g., Chorus/Hook 1 vs. 2), compute the section period delta `Δt` and cross-check every word onset against its twin to immediately catch single-pass ASR drift or dropped syllables.
2. **Overlapping seam spot-checks**: For fast-delivery, tongue-twister, or heavily linked passages, slice 6–10 s audio segments with 1–2 s overlap (`seam_*.mp3`) to audit tricky transitions without losing context.

### Step 4: Perceptual Onset Calibration ("No Lag, No Early Jump")
Balance two competing perceptual failures: showing a word **after** it finishes feels sluggish, while showing a word **before** vocal phonation even starts feels jarring ("early jump / 抢跑"). Calibrate `t_in` based on the renderer's entrance style:

- **Hard-cut / instant typewriter reveals (0 fade-in, e.g., pixel MV / crisp pop-in)**: Use a tight **`0.00–0.04 s`** (0–1 frame at 30 fps) lead to lock directly onto the consonant/vocal attack—**never** blindly apply a 0.10–0.15 s shift, which causes visible early jump before the syllable begins.
- **Animated / faded entrances (fade-in 0.06–0.15 s)**: Shift `t_in` earlier by roughly **`0.06–0.12 s`** (matching the fade-in ramp so full legibility lands right on vocal onset, not before phonation).
- **ASR vowel-tail drift only**: Only pull specific phrase-final or slurred words earlier (`0.15–0.30 s`) when playback inspection confirms ASR actually anchored late on the vowel tail rather than the onset.
- **Snappy reveal budget**: Keep entrance opacity fade-in **`≤ 0.06 s`** (1–2 frames) whenever crisp sync is required.
- **Boundary sanity**: Clamp `t_in ≥ 0`, enforce `t_in < t_out` with a minimum readable duration, and prevent accidental same-track overlaps after shifting.

---

## 3. Canonical Timeline & Verification Gate

Represent the verified timeline as a flat, tool-agnostic structure per cue:
- `t0`, `t1` (seconds, 2–3 decimal precision)
- `full` (complete sentence/line)
- `spans` (ordered list of `(text, t_reveal)` for word-by-word or beat-split reveals)

### Deliverables (derive from the same timeline)
1. **Standard sentence `.srt`** + **split-word/kinetic `.srt`** (UTF-8 with BOM `utf-8-sig` for cross-NLE compatibility).
2. **Reference preview `.mp4`**: Burn the timed text onto the source video/audio for rapid ear-and-eye verification before final styling. Use two-pass muxing (`libx264` `yuv420p` + royalty-free `libmp3lame` MP3 audio, **not** `aac`, plus `-movflags +faststart`) so the preview plays with audio directly inside VS Code / Electron built-in players; when exporting a final external/mobile release `.mp4` (iOS / social platforms), also derive a `-c:v copy` + `AAC-LC` (`48 kHz`) + `+faststart` release copy so Apple iOS native players play audio properly.
3. *(Optional)* **Transparent overlay `.mov` (ProRes 4444 `yuva444p10le`) or NLE draft copy**:
   - If rendering glow/shadow on an alpha track, blur **only the L-channel alpha mask** and composite pure RGB color—never draw semi-transparent dark backing boxes.
   - **Alpha cleanliness check**: Composite one stacked/multi-line frame onto a bright grey background (`#DCE1E8`) and verify zero dark boxes or grey fringes.

### Done Criteria
- Every cue and word reveal passes a playback check against the master audio (no audible lag on opening consonants or phrase-final accents).
- All exported formats share identical millisecond timestamps from the single canonical timeline.
- No source media or original NLE drafts were modified in place.
