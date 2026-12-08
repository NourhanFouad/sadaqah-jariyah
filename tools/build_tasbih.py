#!/usr/bin/env python3
"""Build the tasbih counter's dhikr list from the site's own adhkar data.

The counter must never invent religious text. Each entry below is a dhikr whose
wording is found verbatim inside a text of data/adhkar.json (Hisn al-Muslim);
the script keeps the full source text, the chapter it sits in, and the count the
book itself states for it. An entry whose phrase is not found is dropped, not
written from memory.

    python3 tools/build_tasbih.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/adhkar.json")
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/tasbih.json")

# (phrase to count, count as the book states it or None, word proving the count)
CURATED = [
    ("سُبْحانَ الله وبحمده", 100, "مائة مرة"),
    ("أستغفر الله وأتوب إليه", 100, "مائة مرة"),
    ("سُبْحانَ الله والحَمْدُ لله ولا إله إلا الله والله أكبر", None, None),
    ("حسبي الله لا إله إلا هو عليه توكلت وهو رب العرش العظيم", 7, "سبع مرات"),
    ("سبحان ربي العظيم", 3, "ثلاث مرات"),
    ("سبحان ربي الأعلى", 3, "ثلاث مرات"),
    ("لا إله إلا أنت سبحانك إني كنت من الظالمين", None, None),
    ("سبحان ذي الجبروت والملكوت والكبرياء والعظمة", None, None),
]


def norm(text: str) -> str:
    return re.sub(r"[\u064B-\u0652\u0670\u06D6-\u06ED]", "", text)


def main() -> None:
    data = json.load(open(SRC, encoding="utf-8"))
    corpus = []
    for section in data["sections"]:
        for item in section["items"]:
            for raw in item.get("texts", []):
                corpus.append((re.sub(r"\s+", " ", raw).strip(), item.get("cat", ""), section["name"]))

    items, dropped = [], []
    for phrase, count, proof in CURATED:
        needle = norm(phrase)
        hit = next((c for c in corpus if needle in norm(c[0])), None)
        if hit is None:
            dropped.append(phrase)
            continue
        text, chapter, section = hit
        if proof and proof not in text:
            count = None
        items.append({
            "phrase": phrase,
            "count": count,
            "source": text,
            "chapter": chapter,
            "section": section,
        })

    out = {
        "sources": {
            "book": data["sources"]["adhkar"],
            "note": "كل ذكر هنا مأخوذ حرفيًا من نص «حصن المسلم» كما هو في صفحة الأذكار، ومعه بابه والعدد الذي ذكره الكتاب.",
        },
        "items": items,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print("wrote", OUT, "with", len(items), "adhkar; dropped", dropped)
    for it in items:
        print("  %-55s count=%s  chapter=%s" % (it["phrase"][:55], it["count"], it["chapter"][:40]))


if __name__ == "__main__":
    main()
