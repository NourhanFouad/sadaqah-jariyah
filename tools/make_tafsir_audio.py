#!/usr/bin/env python3
"""Generate tafsir audio packs (one Ogg/Opus file per ayah) with Piper.

The tafsir text comes from the same Muyassar data the site already ships; this
script only speaks it. Quran recitation is never synthesised anywhere.

    python3 tools/make_tafsir_audio.py --from 103 --to 114
"""
import argparse, json, os, re, subprocess, sys, tempfile, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/audio/tafsir")


DASHES = re.compile(r"[\u2013\u2014\u2212]|\s-\s|\s-(?=\S)|(?<=\S)-\s")


def clean(text: str) -> str:
    """Strip the editorial dashes the tafsir uses around inserted words.

    The synthesizer trips on them: "قل -أيها الرسول-:" came out as "لا رسول"
    in every voice until the dashes were removed.
    """
    text = text.replace("-", " ").replace("\u2013", " ").replace("\u2014", " ")
    # Editorial brackets and stray digits are not speech.
    text = re.sub(r"[{}\[\]<>«»\"]", " ", text)
    text = re.sub(r"(?<![\u0600-\u06FF])[0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", type=int, default=1)
    ap.add_argument("--to", dest="end", type=int, default=114)
    ap.add_argument("--bitrate", default="24k")
    ap.add_argument("--engine", default="voicetut", choices=["voicetut", "piper"])
    ap.add_argument("--voice", default="spk_01_male", help="VoiceTut speaker id")
    ap.add_argument("--model", default="/tmp/piper/ar_JO-kareem-medium.onnx")
    ap.add_argument("--steps", type=int, default=8, help="VoiceTut sampling steps")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.engine == "piper":
        from piper import PiperVoice
        voice = PiperVoice.load(args.model)
    else:
        from voicetut_tts import VoiceTutTTS
        voice = VoiceTutTTS.from_pretrained(device="cpu", dtype="float32")

    total_bytes = total_secs = total_chars = 0
    for n in range(args.start, args.end + 1):
        src = os.path.join(DATA, f"{n:03d}.json")
        surah = json.load(open(src, encoding="utf-8"))
        outdir = os.path.join(OUT, f"{n:03d}")
        os.makedirs(outdir, exist_ok=True)
        sbytes = ssecs = schars = 0
        for ayah in surah["ayahs"]:
            text = clean(ayah.get("f") or "")
            if not text:
                continue
            dst = os.path.join(outdir, f"{ayah['i']:03d}.ogg")
            if os.path.exists(dst) and not args.force:
                sbytes += os.path.getsize(dst)
                continue
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                wav_path = tmp.name
            try:
                if args.engine == "piper":
                    with wave.open(wav_path, "wb") as wf:
                        voice.synthesize_wav(text, wf)
                else:
                    voice.synthesize(text, speaker=args.voice, num_step=args.steps, output=wav_path)
                subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path,
                     "-c:a", "libopus", "-b:a", args.bitrate, "-ac", "1", dst],
                    check=True,
                )
                with wave.open(wav_path) as wf:
                    ssecs += wf.getnframes() / wf.getframerate()
            finally:
                os.unlink(wav_path)
            sbytes += os.path.getsize(dst)
            schars += len(text)
        total_bytes += sbytes
        total_secs += ssecs
        total_chars += schars
        print(f"surah {n:3d}: {schars:6d} chars  {ssecs:7.1f}s  {sbytes/1024/1024:6.2f} MB", flush=True)
    print(f"TOTAL: {total_chars} chars  {total_secs/60:.1f} min  {total_bytes/1024/1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
