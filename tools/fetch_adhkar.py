#!/usr/bin/env python3
"""
Builds the adhkar / dua data for the site.

Sources:
  * أذكار : «حصن المسلم من أذكار الكتاب والسنة» — سعيد بن علي بن وهف القحطاني,
            JSON edition rn0x/hisn_almuslim_json (text + the book's own takhrij
            footnote for each dhikr). Copied verbatim, reference kept.
  * أدعية قرآنية : selected ayah references only. The text is read from the
            Quran data already built from Tanzil, never typed here.

Usage:  python3 tools/fetch_adhkar.py <output-dir>
"""
import json
import os
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/SadaqahJariyah/wwwroot/data"
HISN = "https://raw.githubusercontent.com/rn0x/hisn_almuslim_json/main/hisn_almuslim.json"
UA = {"User-Agent": "sadaqah-jariyah-build/1.0"}

# Only references: the wording comes from the Quran files.
QURAN_DUAS = [
    (2, 201), (2, 250), (2, 286), (3, 8), (3, 16), (3, 26), (3, 53), (3, 147),
    (3, 191), (3, 193), (7, 23), (7, 47), (7, 89), (10, 85), (14, 40), (14, 41),
    (17, 24), (17, 80), (18, 10), (20, 25), (20, 114), (21, 83), (21, 87),
    (23, 97), (23, 118), (25, 65), (25, 74), (26, 83), (27, 19), (28, 16),
    (28, 24), (37, 100), (40, 7), (40, 8), (46, 15), (59, 10), (60, 4),
    (66, 8), (71, 28),
]

GROUPS = [
    ("أذكار الصباح والمساء", ["الصباح", "المساء", "النوم", "الاستيقاظ"]),
    ("أذكار الصلاة", ["الأذان", "الوضوء", "الصلاة", "السجود", "الركوع", "التشهد", "الاستفتاح", "القنوت"]),
    ("أذكار اليوم والليلة", ["الخلاء", "الثوب", "الطعام", "البيت", "السفر", "المرض", "المطر", "الريح", "الهلال"]),
    ("أدعية جامعة", ["دعاء", "استخارة", "هم", "حزن", "كرب", "فرج"]),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    raw = urllib.request.urlopen(urllib.request.Request(HISN, headers=UA), timeout=90).read()
    book = json.loads(raw)
    print(f"{len(book)} chapters in Hisn al-Muslim")

    items = []
    for chapter, entry in book.items():
        if chapter in ("المقدمة",):
            continue
        texts = [t for t in entry.get("text", []) if t and t.strip()]
        if not texts:
            continue
        notes = [n for n in entry.get("footnote", []) if n and n.strip()]
        items.append({"cat": chapter, "texts": texts, "ref": notes})

    # group the chapters into browsable sections, keeping the book's own order
    sections = []
    used = set()
    for name, keys in GROUPS:
        cats = [i for i in items if i["cat"] not in used and any(k in i["cat"] for k in keys)]
        for c in cats:
            used.add(c["cat"])
        if cats:
            sections.append({"name": name, "items": cats})
    rest = [i for i in items if i["cat"] not in used]
    if rest:
        sections.append({"name": "أذكار أخرى", "items": rest})

    # Quranic duas, text read from the built Quran files
    duas = []
    for s, a in QURAN_DUAS:
        path = os.path.join(OUT, "quran", f"{s:03d}.json")
        doc = json.load(open(path, encoding="utf-8"))
        ayah = next((x for x in doc["ayahs"] if x["i"] == a), None)
        if not ayah:
            print("  missing ayah", s, a)
            continue
        duas.append({"s": s, "a": a, "text": ayah["t"], "surah": doc["name"]})

    doc = {
        "sections": sections,
        "quranDuas": duas,
        "sources": {
            "adhkar": {
                "title": "حصن المسلم من أذكار الكتاب والسنة",
                "author": "سعيد بن علي بن وهف القحطاني",
                "provider": "rn0x/hisn_almuslim_json",
                "url": "https://github.com/rn0x/hisn_almuslim_json",
                "note": "الأذكار منسوخة حرفيًا مع تخريج الكتاب كما ورد في الأصل.",
            },
            "quranDuas": {
                "title": "أدعية من القرآن الكريم",
                "provider": "Tanzil.net (نفس نص المصحف في الموقع)",
                "url": "https://tanzil.net/download/",
            },
        },
        "stats": {
            "sections": len(sections),
            "chapters": len(items),
            "quranDuas": len(duas),
        },
    }
    with open(os.path.join(OUT, "adhkar.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(doc["stats"], ensure_ascii=False))
    for s in sections:
        print(" -", s["name"], len(s["items"]))


if __name__ == "__main__":
    main()
