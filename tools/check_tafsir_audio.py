#!/usr/bin/env python3
"""Sanity-check a finished surah's tafsir audio.

Speech rate is stable for one voice, so an ayah whose audio is much shorter or
longer than its text implies usually means a lost or doubled sentence part.
Nothing here proves the words are right; it catches files that are obviously
truncated or stitched twice.

    python3 tools/check_tafsir_audio.py 78 79
"""
import json
import os
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")
AUDIO = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/audio/tafsir")


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True,
    ).stdout.strip()
    return float(out) if out else 0.0


def main(numbers):
    for n in numbers:
        surah = json.load(open(os.path.join(DATA, f"{n:03d}.json"), encoding="utf-8"))
        rates, rows = [], []
        # The Muyassar groups short ayat: only the first ayah of a group has audio.
        prev_f, expected = None, []
        for a in surah["ayahs"]:
            if a.get("f") != prev_f:
                expected.append(a)
                prev_f = a.get("f")
        for a in expected:
            p = os.path.join(AUDIO, f"{n:03d}", f"{a['i']:03d}.ogg")
            chars = len(a.get("f") or "")
            if not os.path.exists(p):
                rows.append((a["i"], chars, None, None))
                continue
            d = duration(p)
            rate = chars / d if d else 0
            rows.append((a["i"], chars, d, rate))
            if chars > 20 and rate:
                rates.append(rate)
        if not rates:
            print(f"surah {n}: no audio yet")
            continue
        med = statistics.median(rates)
        missing = [r[0] for r in rows if r[2] is None]
        bad = [r for r in rows if r[3] and r[1] > 20 and (r[3] < med * 0.75 or r[3] > med * 1.35)]
        print(f"surah {n}: {len(rows) - len(missing)}/{len(rows)} ayat, median {med:.1f} chars/s"
              + (f", missing {missing}" if missing else "")
              + (f", suspicious {[(b[0], round(b[3], 1)) for b in bad]}" if bad else ", rates consistent"))


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [78])
