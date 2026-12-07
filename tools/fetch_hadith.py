#!/usr/bin/env python3
"""
Builds the curated hadith data for the site.

Sources (fetched live, nothing typed by hand):
  * Text + grading : fawazahmed0/hadith-api (CDN: cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1),
                     Arabic editions derived from sunnah.com. Every hadith carries
                     its book, its number and the scholar grades recorded there.
  * Sharh          : msh3ban74/mishkat-data, the classical commentaries digitised
                     from shamela.ws and aligned hadith-by-hadith:
                       Tirmidhi -> تحفة الأحوذي (المباركفوري)
                       Abu Dawud -> عون المعبود (العظيم آبادي)
                       Nasa'i / Ibn Majah -> حاشية السندي

Selection rule: only hadith whose source record carries an explicit grade of
"Sahih" (or "Hasan Sahih") from a named scholar. The hadith text, the grade and
the sharh are copied verbatim; only the topic labels are ours.

A sharh is kept only when its text actually contains the hadith it is attached
to (checked by n-gram overlap), so a mis-aligned commentary is dropped instead
of shown against the wrong hadith.

Usage:  python3 tools/fetch_hadith.py <output-dir>
"""
import gzip
import io
import json
import os
import re
import sys
import unicodedata
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/SadaqahJariyah/wwwroot/data"
UA = {"User-Agent": "sadaqah-jariyah-build/1.0"}
CDN = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions"
MISH = "https://raw.githubusercontent.com/msh3ban74/mishkat-data/main"

BOOKS = {
    "tirmidhi": {"ar": "سنن الترمذي", "slug": "tirmidhi", "sharh": "sharh_tirmidhi.json.gz",
                 "sharh_name": "تحفة الأحوذي — المباركفوري"},
    "abudawud": {"ar": "سنن أبي داود", "slug": "abudawud", "sharh": "sharh_abudawud.json.gz",
                 "sharh_name": "عون المعبود — العظيم آبادي"},
    "nasai": {"ar": "سنن النسائي", "slug": "nasai", "sharh": "sharh_nasai.json.gz",
              "sharh_name": "حاشية السندي على النسائي — السندي"},
    "ibnmajah": {"ar": "سنن ابن ماجه", "slug": "ibnmajah", "sharh": "sharh_ibnmajah.json.gz",
                 "sharh_name": "حاشية السندي على ابن ماجه — السندي"},
}

# Topic -> keywords searched inside the hadith text (normalised, no diacritics).
TOPICS = [
    ("النية والإخلاص", ["النيات", "النية", "نوى"]),
    ("الصلاة", ["الصلوات", "الصلاه", "صلاه"]),
    ("الطهارة", ["طهور", "الوضوء", "وضوء"]),
    ("الصدقة", ["الصدقه", "صدقه", "يتصدق"]),
    ("بر الوالدين", ["الوالدين", "الوالده", "امه", "ابيه"]),
    ("صلة الرحم", ["الرحم", "ارحام"]),
    ("حسن الخلق", ["الخلق", "حسن الخلق", "الحياء"]),
    ("العلم", ["العلم", "العالم", "يتعلم"]),
    ("الذكر والدعاء", ["الذكر", "ذكر", "الدعاء", "دعا"]),
    ("الصبر والاحتساب", ["الصبر", "صبر", "يحتسب"]),
    ("الاستغفار والتوبة", ["استغفر", "التوبه", "تائب"]),
    ("القرآن", ["القران", "القران الكريم", "سوره"]),
    ("الأمانة والصدق", ["الامانه", "الصدق", "الكذب"]),
    ("حق الجار", ["الجار", "جار"]),
    ("اليتيم والضعيف", ["اليتيم", "المسكين", "الضعيف"]),
    ("الجنة والنار", ["الجنه", "النار"]),
    ("الزهد والورع", ["الزهد", "الدنيا"]),
    ("الأخوّة والمسلم", ["المسلم", "اخيه", "المؤمن"]),
]

MIN_LEN = 40
MAX_LEN = 900
PER_TOPIC = 3

DIAC = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u08D3-\u08FF]")
ISNAD = {"حدثنا", "حدثنى", "اخبرنا", "اخبرنى", "قال", "عن", "ان", "انه", "سمعت", "قالت",
         "رسول", "الله", "صلى", "عليه", "وسلم", "رضى", "عنه", "عنها", "بن", "ابن", "ابى",
         "ابو", "نا", "ثنا", "وهو", "فقال", "يقول"}


def fetch(url, timeout=180):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def norm(text):
    t = DIAC.sub("", text)
    t = t.replace("\u0623", "\u0627").replace("\u0625", "\u0627").replace("\u0622", "\u0627")
    t = t.replace("\u0649", "\u064A").replace("\u0629", "\u0647")
    t = "".join(c for c in t if not unicodedata.category(c).startswith("M"))
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def grams(text, n=4):
    words = [w for w in norm(text).split() if len(w) > 2]
    out = set()
    for i in range(len(words) - n + 1):
        g = words[i:i + n]
        if sum(1 for w in g if w in ISNAD) >= 2:
            continue
        out.add(" ".join(g))
    return out


def grade_is_sahih(grades):
    for g in grades or []:
        val = (g.get("grade") or "").strip().lower()
        if val in ("sahih", "hasan sahih", "sahih hasan"):
            return True
    return False


def main():
    os.makedirs(OUT, exist_ok=True)
    books_data = {}
    for key in BOOKS:
        print("fetching", key, "...")
        d = json.loads(fetch(f"{CDN}/ara-{key}.min.json"))
        books_data[key] = d
        print("  ", len(d["hadiths"]), "hadith")

    sharh = {}
    for key, meta in BOOKS.items():
        try:
            raw = fetch(f"{MISH}/{meta['sharh']}")
            d = json.loads(gzip.open(io.BytesIO(raw), "rt", encoding="utf-8").read())
            sharh[key] = {int(e["num"]): e["sharh"] for e in d["entries"]}
            print(f"  sharh {key}: {len(sharh[key])} entries | {d.get('source')}")
        except Exception as exc:
            print(f"  sharh {key} unavailable: {exc}")
            sharh[key] = {}

    items = []
    used = set()
    for topic, keys in TOPICS:
        taken = 0
        for key, meta in BOOKS.items():
            if taken >= PER_TOPIC:
                break
            for h in books_data[key]["hadiths"]:
                if taken >= PER_TOPIC:
                    break
                if not grade_is_sahih(h.get("grades")):
                    continue
                text = (h.get("text") or "").strip()
                if not (MIN_LEN <= len(text) <= MAX_LEN):
                    continue
                ntext = norm(text)
                if not any(norm(k) in ntext for k in keys):
                    continue
                uid = f"{key}-{h['hadithnumber']}"
                if uid in used:
                    continue
                # sharh alignment check
                s_text, s_ref = None, None
                cand = sharh.get(key, {}).get(int(h["hadithnumber"]))
                if cand:
                    hg = grams(text)
                    sg = norm(cand)
                    hits = sum(1 for g in list(hg)[:120] if g in sg)
                    if hits >= 2:
                        s_text = cand.strip()
                        s_ref = meta["sharh_name"]
                used.add(uid)
                taken += 1
                items.append(
                    {
                        "id": uid,
                        "book": key,
                        "bookAr": meta["ar"],
                        "number": int(h["hadithnumber"]),
                        "topic": topic,
                        "text": text,
                        "grades": [{"scholar": g.get("name", ""), "grade": g.get("grade", "")}
                                   for g in h.get("grades") or []],
                        "sharh": ({"text": s_text, "source": s_ref} if s_text else None),
                        "url": f"https://sunnah.com/{meta['slug']}:{h['hadithnumber']}",
                    }
                )

    doc = {
        "topics": [t for t, _ in TOPICS],
        "items": items,
        "sources": {
            "text": {
                "title": "نصوص الأحاديث وتصنيفاتها",
                "provider": "fawazahmed0/hadith-api (نسخة منقولة من sunnah.com)",
                "url": "https://github.com/fawazahmed0/hadith-api",
                "note": "كل حديث مصحوب برابط صفحته على sunnah.com",
            },
            "sharh": {
                "title": "شروح الأحاديث",
                "provider": "msh3ban74/mishkat-data (نصوص المكتبة الشاملة)",
                "url": "https://github.com/msh3ban74/mishkat-data",
                "books": {k: v["sharh_name"] for k, v in BOOKS.items()},
            },
            "rule": "لا يُعرض حديث بغير تصنيف صريح من عالم مسمّى في المصدر، ولا شرح إلا إذا طابق نص الحديث.",
        },
        "stats": {
            "total": len(items),
            "with_sharh": sum(1 for i in items if i["sharh"]),
            "topics": len(TOPICS),
        },
    }
    with open(os.path.join(OUT, "hadith.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(doc["stats"], ensure_ascii=False))
    for i in items[:5]:
        print(" -", i["bookAr"], i["number"], i["topic"], "| sharh:", bool(i["sharh"]), "|", i["text"][:60])


if __name__ == "__main__":
    main()
