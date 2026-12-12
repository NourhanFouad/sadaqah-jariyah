#!/usr/bin/env python3
"""Generate tafsir audio packs (one Ogg/Opus file per ayah).

The tafsir text is the same Muyassar data the site already ships; this script
only speaks it. Quran recitation is never synthesised anywhere.

    python3 tools/make_tafsir_audio.py --from 78 --to 78 --engine voicetut --voice spk_01_male
"""
import argparse
import time
import json
import os
import re
import subprocess
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/audio/tafsir")


def clean(text: str) -> str:
    """Strip editorial marks the synthesizer trips on.

    The tafsir writes inserted words between dashes ("قل -أيها الرسول-:"), and
    every voice mangled that opening until the dashes were removed.
    """
    text = text.replace("-", " ").replace("\u2013", " ").replace("\u2014", " ")
    text = re.sub(r"[{}\[\]<>«»\"]", " ", text)
    text = re.sub(r"(?<![\u0600-\u06FF])[0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_parts(text: str, limit: int = 55):
    """Split into speakable pieces so one synthesis call stays short."""
    if len(text) <= limit:
        return [text]
    parts, cur = [], ""
    for sentence in re.split(r"(?<=[.!؟])\s+", text):
        if cur and len(cur) + len(sentence) + 1 > limit:
            parts.append(cur)
            cur = sentence
        else:
            cur = (cur + " " + sentence).strip()
    if cur:
        parts.append(cur)
    out = []
    for part in parts:
        # Keep every part short enough that one synthesis finishes well inside a
        # single bash call (~112s). At 1.4 s/char a 40-char part takes ~56s, so it
        # survives the call even when the machine is slow; longer parts get killed
        # and the whole part's work is lost.
        while len(part) > 40:
            out.append(part[:40])
            part = part[40:]
        if part:
            out.append(part)
    return out


def groups(surah):
    """Consecutive ayat that share one tafsir paragraph, as [first, last] pairs."""
    out, start, prev, prev_i = [], None, None, None
    for a in surah["ayahs"]:
        text = a.get("f") or ""
        if text != prev:
            if start is not None:
                out.append([start, prev_i])
            start, prev = a["i"], text
        prev_i = a["i"]
    if start is not None:
        out.append([start, prev_i])
    return out


def ok_wav(path: str) -> bool:
    """A part file left by a killed run can be truncated; never reuse one."""
    try:
        with wave.open(path) as wf:
            return wf.getnframes() > 0
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", type=int, default=1)
    ap.add_argument("--to", dest="end", type=int, default=114)
    ap.add_argument("--engine", default="voicetut", choices=["voicetut", "piper"])
    ap.add_argument("--voice", default="spk_01_male", help="VoiceTut speaker id")
    ap.add_argument("--steps", type=int, default=8, help="VoiceTut sampling steps")
    ap.add_argument("--bitrate", default="24k")
    ap.add_argument("--model", default="/tmp/piper/ar_JO-kareem-medium.onnx")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--budget", type=float, default=0,
                    help="stop cleanly after this many seconds of work")
    ap.add_argument("--ayah-from", dest="ayah_from", type=int, default=1,
                    help="first ayah to voice inside the surah range")
    ap.add_argument("--ayah-to", dest="ayah_to", type=int, default=0,
                    help="last ayah to voice inside the surah range (0 = end)")
    args = ap.parse_args()

    if args.engine == "piper":
        from piper import PiperVoice
        voice = PiperVoice.load(args.model)
    else:
        from voicetut_tts import VoiceTutTTS
        voice = VoiceTutTTS.from_pretrained(device="cpu", dtype="float32")

    started = time.time()
    rate = 0.6  # running average seconds of compute per character
    total_bytes = total_secs = total_chars = 0
    for n in range(args.start, args.end + 1):
        surah = json.load(open(os.path.join(DATA, f"{n:03d}.json"), encoding="utf-8"))
        outdir = os.path.join(OUT, f"{n:03d}")
        os.makedirs(outdir, exist_ok=True)
        sbytes = ssecs = schars = 0
        prev_text = None
        # Voice only the requested ayah window, but never split a commentary
        # group: a group that overlaps the window is voiced whole, on its first
        # ayah, so the paragraph is heard as the source wrote it.
        wanted = set()
        for first, last in groups(surah):
            if last < args.ayah_from:
                continue
            if args.ayah_to and first > args.ayah_to:
                continue
            wanted.add(first)
        for ayah in surah["ayahs"]:
            text = clean(ayah.get("f") or "")
            if not text:
                continue
            # The Muyassar explains short ayat in groups: consecutive ayat carry the
            # same tafsir text. Voice it once, on the first ayah of the group, so the
            # listener does not hear the same paragraph repeated ayah after ayah.
            if text == prev_text and not args.force:
                continue
            prev_text = text
            if ayah["i"] not in wanted:
                continue
            dst = os.path.join(outdir, f"{ayah['i']:03d}.ogg")
            if os.path.exists(dst) and not args.force:
                sbytes += os.path.getsize(dst)
                continue
            partdir = os.path.join(OUT, ".parts", "v2", f"{n:03d}")
            os.makedirs(partdir, exist_ok=True)
            parts = split_parts(text)
            part_files = []
            for i, part in enumerate(parts):
                pf = os.path.join(partdir, f"{ayah['i']:03d}_{i:02d}.wav")
                part_files.append(pf)
                if os.path.exists(pf):
                    if ok_wav(pf):
                        continue
                    os.unlink(pf)
                if args.budget and (time.time() - started) + len(part) * rate * 1.05 > args.budget:
                    print(f"budget reached after {round(time.time() - started)}s "
                          f"({rate:.2f} s/char, next part {len(part)} chars)", flush=True)
                    return
                if args.engine == "piper":
                    with wave.open(pf, "wb") as wf:
                        voice.synthesize_wav(part, wf)
                else:
                    t0 = time.time()
                    voice.synthesize(part, speaker=args.voice, num_step=args.steps, output=pf)
                    dt = time.time() - t0
                    if len(part) >= 10:
                        rate = 0.7 * rate + 0.3 * (dt / len(part))
            if not all(os.path.exists(pf) for pf in part_files):
                continue  # cut off mid-ayah: the cached parts resume next run
            lst = os.path.join(partdir, f"{ayah['i']:03d}.txt")
            with open(lst, "w") as fh:
                for pf in part_files:
                    fh.write(f"file '{pf}'\n")
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                 "-i", lst, "-c:a", "libopus", "-b:a", args.bitrate, "-ac", "1", dst],
                check=True,
            )
            for pf in part_files:
                with wave.open(pf) as wf:
                    ssecs += wf.getnframes() / wf.getframerate()
                os.unlink(pf)
            os.unlink(lst)
            sbytes += os.path.getsize(dst)
            schars += len(text)
        total_bytes += sbytes
        total_secs += ssecs
        total_chars += schars
        print(f"surah {n:3d}: {schars:6d} chars  {ssecs:7.1f}s  {sbytes/1024/1024:6.2f} MB", flush=True)
    print(f"TOTAL: {total_chars} chars  {total_secs/60:.1f} min  {total_bytes/1024/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
