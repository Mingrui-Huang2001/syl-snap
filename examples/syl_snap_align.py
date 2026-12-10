#!/usr/bin/env python3
"""
SylSnap Minimal Reference Aligner (Style-Agnostic)
--------------------------------------------------
Extracts 16 kHz mono PCM WAV via ffmpeg, runs script-guided faster-whisper
word-level alignment, applies mode-aware perceptual onset calibration ("No Lag,
No Early Jump"), and exports both a canonical timeline.json and an SRT file.

Requirements:
    pip install faster-whisper
    ffmpeg available in PATH

Usage:
    python examples/syl_snap_align.py input.mp4 --script lyrics.txt --out-dir ./out
"""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


def extract_16k_mono_wav(media_path: Path, wav_out: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(media_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        str(wav_out),
    ]
    subprocess.run(cmd, check=True)


def fmt_srt_time(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1_000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def align_audio(
    wav_path: Path,
    prompt_text: str,
    model_size: str = "small",
    language: str | None = None,
    lead_sec: float = 0.02,
    min_dur_sec: float = 0.08,
    offline: bool = False,
) -> list[dict]:
    if offline:
        os.environ["HF_HUB_OFFLINE"] = "1"

    from faster_whisper import WhisperModel

    model = WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8",
        local_files_only=offline,
    )
    segments, _ = model.transcribe(
        str(wav_path),
        language=language,
        initial_prompt=prompt_text or None,
        word_timestamps=True,
        vad_filter=False,
        beam_size=5,
    )

    cues: list[dict] = []
    for seg in segments:
        words = seg.words or []
        spans = []
        for idx, w in enumerate(words):
            t_in = max(0.0, round(w.start - lead_sec, 3))
            t_out = round(max(t_in + min_dur_sec, w.end - lead_sec * 0.5), 3)
            # Prevent same-track overlap with previous word
            if spans and t_in < spans[-1]["t_in"]:
                t_in = spans[-1]["t_in"]
            spans.append({
                "text": w.word.strip(),
                "t_in": t_in,
                "t_out": t_out,
                "raw_start": round(w.start, 3),
                "raw_end": round(w.end, 3),
            })

        if not spans:
            continue

        cues.append({
            "t0": spans[0]["t_in"],
            "t1": max(spans[-1]["t_out"], spans[0]["t_in"] + min_dur_sec),
            "full": seg.text.strip(),
            "spans": spans,
        })

    # Clamp adjacent cue boundaries to prevent overlap
    for i in range(len(cues) - 1):
        if cues[i]["t1"] > cues[i + 1]["t0"]:
            cues[i]["t1"] = max(cues[i]["t0"] + min_dur_sec, cues[i + 1]["t0"])
    return cues


def export_outputs(cues: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "timeline.json").write_text(
        json.dumps(cues, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    srt_lines = []
    for idx, cue in enumerate(cues, 1):
        srt_lines.append(
            f"{idx}\n{fmt_srt_time(cue['t0'])} --> {fmt_srt_time(cue['t1'])}\n{cue['full']}\n"
        )
    (out_dir / "aligned.srt").write_text("\n".join(srt_lines), encoding="utf-8-sig")


def main() -> None:
    ap = argparse.ArgumentParser(description="SylSnap minimal word-level audio aligner")
    ap.add_argument("media", type=Path, help="Input audio or video file")
    ap.add_argument("--script", type=Path, default=None, help="Finalized transcript/lyrics file")
    ap.add_argument("--out-dir", type=Path, default=Path("./syl_snap_out"), help="Output directory")
    ap.add_argument("--model", default="small", help="faster-whisper model size (default: small)")
    ap.add_argument("--lang", default=None, help="Language code, e.g. zh or en (default: auto)")
    ap.add_argument(
        "--mode",
        choices=["hard", "fade"],
        default="hard",
        help="Entrance style preset: 'hard' (0.02s lead, zero early jump) or 'fade' (0.08s lead for faded entrances)",
    )
    ap.add_argument(
        "--lead",
        type=float,
        default=None,
        help="Explicit perceptual onset lead in seconds (overrides --mode preset)",
    )
    ap.add_argument("--offline", action="store_true", help="Force local cached model only")
    args = ap.parse_args()

    lead_sec = args.lead if args.lead is not None else (0.02 if args.mode == "hard" else 0.08)
    prompt_text = args.script.read_text(encoding="utf-8").strip() if args.script else ""

    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "audio_16k.wav"
        extract_16k_mono_wav(args.media, wav_path)
        cues = align_audio(
            wav_path,
            prompt_text=prompt_text,
            model_size=args.model,
            language=args.lang,
            lead_sec=lead_sec,
            offline=args.offline,
        )

    export_outputs(cues, args.out_dir)
    print(f"Done: {len(cues)} cues -> {args.out_dir / 'timeline.json'} & {args.out_dir / 'aligned.srt'}")


if __name__ == "__main__":
    main()
