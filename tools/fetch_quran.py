#!/usr/bin/env python3
"""
Builds the Quran data files for the site.

Sources (all fetched live at build time, nothing typed by hand):
  * Text      : Tanzil.net Uthmani text  (https://tanzil.net/download/)
                -> Creative Commons Attribution 3.0, attribution required
  * Metadata  : Tanzil quran-data.xml (surah names, revelation place, ayah counts)
  * Tafsir    : التفسير الميسر, King Fahad Quran Complex, via AlQuran Cloud
                (api.alquran.cloud, edition ar.muyassar)

The text and the tafsir are joined by (surah, ayah) number only; each is kept
verbatim. The script prints a SHA-256 of the Tanzil file it used so the exact
input can be re-checked later.

Usage:  python3 tools/fetch_quran.py <output-dir>
"""
import hashlib
import json
import os
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/SadaqahJariyah/wwwroot/data"
UA = {"User-Agent": "sadaqah-jariyah-build/1.0 (+static site build script)"}
TANZIL_TXT = "https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&agree=true"
TANZIL_META = "https://tanzil.net/res/text/metadata/quran-data.xml"
TAFSIR_API = "https://api.alquran.cloud/v1/quran/ar.muyassar"

DIACRITICS = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u08D3-\u08FF]")


def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def normalize(text):
    """Search normalization: strip harakat, unify alef/ya/ta-marbuta forms."""
    t = DIACRITICS.sub("", text)
    t = t.replace("\u0623", "\u0627").replace("\u0625", "\u0627").replace("\u0622", "\u0627")
    t = t.replace("\u0649", "\u064A").replace("\u0629", "\u0647")
    t = "".join(c for c in t if not unicodedata.category(c).startswith("M"))
    return re.sub(r"\s+", " ", t).strip()


def main():
    os.makedirs(os.path.join(OUT, "quran"), exist_ok=True)

    print("fetching Tanzil Uthmani text ...")
    raw = fetch(TANZIL_TXT)
    text_sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8-sig")

    ayat = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) >= 3:
            ayat[(int(parts[0]), int(parts[1]))] = "|".join(parts[2:]).strip()
    print(f"  {len(ayat)} ayat parsed, sha256={text_sha[:16]}...")

    print("fetching Tanzil surah metadata ...")
    try:
        root = ET.fromstring(fetch(TANZIL_META))
        meta = []
        for s in root.findall(".//sura"):
            meta.append(
                {
                    "number": int(s.get("index")),
                    "name": s.get("name"),
                    "tname": s.get("tname"),
                    "ename": s.get("ename"),
                    "type": "مكية" if s.get("type") == "Meccan" else "مدنية",
                    "count": int(s.get("ayas")),
                }
            )
        meta_source = TANZIL_META
    except Exception as exc:
        print("  metadata fetch failed, falling back to AlQuran Cloud:", exc)
        data = json.loads(fetch("https://api.alquran.cloud/v1/surah"))["data"]
        meta = [
            {
                "number": s["number"],
                "name": s["name"],
                "tname": s["name"],
                "ename": s["englishName"],
                "type": "مكية" if s["revelationType"] == "Meccan" else "مدنية",
                "count": s["numberOfAyahs"],
            }
            for s in data
        ]
        meta_source = "https://api.alquran.cloud/v1/surah"
    print(f"  {len(meta)} surahs from {meta_source}")

    print("fetching Tafsir al-Muyassar ...")
    taf = json.loads(fetch(TAFSIR_API))["data"]
    tafsir = {}
    for s in taf["surahs"]:
        for a in s["ayahs"]:
            tafsir[(s["number"], a["numberInSurah"])] = a["text"].strip()
    print(f"  {len(tafsir)} tafsir entries, edition: {taf['edition']['name']}")

    index, search, missing = [], [], []
    total = 0
    for m in sorted(meta, key=lambda x: x["number"]):
        n = m["number"]
        ayahs = []
        for i in range(1, m["count"] + 1):
            t = ayat.get((n, i))
            if not t:
                raise SystemExit(f"missing Quran text at {n}:{i}")
            f = tafsir.get((n, i), "")
            if not f:
                missing.append(f"{n}:{i}")
            ayahs.append({"i": i, "t": t, "f": f})
            search.append({"k": "q", "s": n, "a": i, "x": normalize(t)})
            total += 1
        doc = {
            "number": n,
            "name": m["name"],
            "englishName": m["ename"],
            "type": m["type"],
            "count": len(ayahs),
            "ayahs": ayahs,
        }
        with open(os.path.join(OUT, "quran", f"{n:03d}.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
        index.append(
            {"number": n, "name": m["name"], "englishName": m["ename"], "type": m["type"], "count": len(ayahs)}
        )

    with open(os.path.join(OUT, "quran-index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "search-quran.json"), "w", encoding="utf-8") as fh:
        json.dump(search, fh, ensure_ascii=False, separators=(",", ":"))

    sources = {
        "quran": {
            "title": "النص القرآني بالرسم العثماني",
            "provider": "Tanzil.net",
            "url": "https://tanzil.net/download/",
            "license": "Tanzil Quran text, Creative Commons Attribution 3.0 — يُنسب النص إلى مشروع تنزيل",
            "file": "quran-uthmani (txt)",
            "sha256": text_sha,
            "note": "النص منسوخ حرفيًا من ملف تنزيل مشروع تنزيل دون أي تعديل.",
        },
        "tafsir": {
            "title": "التفسير الميسر",
            "provider": "مجمع الملك فهد لطباعة المصحف الشريف",
            "url": "https://qurancomplex.gov.sa/",
            "api": TAFSIR_API,
            "edition": taf["edition"]["name"],
        },
        "meta": {"source": meta_source},
        "stats": {"surahs": len(index), "ayahs": total, "ayahs_without_tafsir": len(missing)},
    }
    with open(os.path.join(OUT, "source-quran.json"), "w", encoding="utf-8") as fh:
        json.dump(sources, fh, ensure_ascii=False, indent=2)

    print(f"done: {len(index)} surahs, {total} ayat, tafsir missing for {len(missing)} ayat")
    if missing:
        print("  first missing:", missing[:5])


if __name__ == "__main__":
    main()
