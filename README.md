# SylSnap (`syl-snap`)

**Millisecond-level audio-to-word subtitle alignment & perceptual onset calibration for AI coding agents.**

[简体中文](README.zh-CN.md)

---

## Why SylSnap?

Raw speech-to-text timestamps (including Whisper `word_timestamps`) frequently land in the **middle of a vowel**—especially on phrase-final words, fast rap delivery, or linked syllables. Combined with standard fade-in animations, viewers perceive subtitles as lagging half a beat behind the voice.

**SylSnap** is a **style-agnostic Agent Skill** that locks every word, split cue, and visual trigger to the exact acoustic onset of speech or vocals—without prescribing any visual typography, colors, or layout. Your unique visual aesthetic stays completely separate in your own project or NLE.

![SylSnap Perceptual Onset Calibration (Before vs. After)](assets/onset-comparison.png)

## Core Pipeline

1. **16 kHz Mono Audio Prep**: Resamples master audio to 16 kHz mono PCM WAV (preventing silent timestamp scaling bugs) with optional phase/gain-matched beat subtraction for dense mixes.
2. **Script-Guided Offline Word Timestamps**: Anchors `faster-whisper` (`word_timestamps=True`, `vad_filter=False`) with your finalized transcript/lyrics as `initial_prompt`, running reliably offline (`HF_HUB_OFFLINE=1`, `local_files_only=True`).
3. **Structural Symmetry & Seam Verification**: Cross-checks repeated sections (e.g., Chorus/Hook 1 vs. 2) via period delta `Δt` and audits dense passages with 6–10 s overlapping audio seams.
4. **Perceptual Onset Calibration ("Attack Anticipation")**:
   - Global onset lead: `0.10–0.15 s` (2–4 frames) to hit the opening consonant/attack
   - Phrase-final & linked accents: `0.20–0.40 s` lead
   - Snappy reveal budget: entrance fade-in `≤ 0.06 s` (1–2 frames)
5. **Single Source of Truth**: Maintains one canonical millisecond timeline and derives standard SRT, split-word SRT, reference preview MP4, and optional transparent ProRes 4444 MOV (with pure L-channel alpha blur and bright-grey cleanliness verification).

## Install as an Agent Skill

Copy [`skills/syl-snap/`](skills/syl-snap/) into your agent's skills directory:

- **Antigravity**: `~/.gemini/config/plugins/<your-plugin>/skills/syl-snap/`
- **Devin**: `%APPDATA%\Devin\skills\syl-snap\` (Windows) or `~/.config/devin/skills/syl-snap/`
- **Claude Code / Cursor / Codex**: Drop `skills/syl-snap/SKILL.md` into your workspace or global skills folder.

## Standalone Reference Script

Even without an AI agent, you can run the minimal style-agnostic aligner directly:

```bash
pip install faster-whisper
python examples/syl_snap_align.py input.mp4 --script transcript.txt --lead 0.12 --out-dir ./out
```

It extracts a 16 kHz mono WAV, runs script-guided `faster-whisper` word alignment, applies perceptual onset lead calibration, and writes both `timeline.json` (single source of truth) and `aligned.srt`.

## License

[MIT](LICENSE) © 2026 Mingrui Huang
