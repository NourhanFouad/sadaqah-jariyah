#!/usr/bin/env python3
"""Write wwwroot/data/tafsir-audio.json from the ogg files on disk.

The site only offers a play button for an ayah whose tafsir audio actually
exists, so the page needs a cheap index instead of probing for 404s.

    python3 tools/build_tafsir_manifest.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/audio/tafsir")
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/tafsir-audio.json")


def main() -> None:
    index = {}
    for name in sorted(os.listdir(AUDIO)):
        d = os.path.join(AUDIO, name)
        if not (os.path.isdir(d) and re.fullmatch(r"\d{3}", name)):
            continue
        ayat = sorted(
            int(m.group(1))
            for f in os.listdir(d)
            if (m := re.fullmatch(r"(\d{3})\.ogg", f)) and os.path.getsize(os.path.join(d, f)) > 0
        )
        if ayat:
            index[str(int(name))] = ayat
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    total = sum(len(v) for v in index.values())
    print(f"wrote {OUT}: {len(index)} surahs, {total} ayat")


if __name__ == "__main__":
    main()
