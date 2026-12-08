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


QURAN = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")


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


def main() -> None:
    index = {}
    for name in sorted(os.listdir(AUDIO)):
        d = os.path.join(AUDIO, name)
        if not (os.path.isdir(d) and re.fullmatch(r"\d{3}", name)):
            continue
        with open(os.path.join(QURAN, name + ".json"), encoding="utf-8") as fh:
            surah = json.load(fh)
        spans = []
        for first, last in groups(surah):
            f = os.path.join(d, "%03d.ogg" % first)
            if os.path.exists(f) and os.path.getsize(f) > 0:
                spans.append([first, last])
        if spans:
            index[str(int(name))] = spans
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    total = sum(len(v) for v in index.values())
    print(f"wrote {OUT}: {len(index)} surahs, {total} ayat")


if __name__ == "__main__":
    main()
