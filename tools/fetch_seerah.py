#!/usr/bin/env python3
"""
Builds the seerah section: verbatim chapters of «السيرة الحلبية»
(إنسان العيون في سيرة الأمين المأمون — علي بن برهان الدين الحلبي)
from Arabic Wikisource, in the book's own chronological order.

Nothing is summarised or rewritten: each section is an excerpt of the chapter
text exactly as it appears on Wikisource, cut at a sentence boundary, with a
link to the full chapter. The chapter order comes from the book's index page.

Usage:  python3 tools/fetch_seerah.py <output-dir>
"""
import json
import os
import re
import sys
import urllib.parse
import time
import urllib.error
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/SadaqahJariyah/wwwroot/data"
API = "https://ar.wikisource.org/w/api.php"
BOOK = "السيرة الحلبية"
UA = {"User-Agent": "SadaqahJariyahSiteBuilder/1.0 (one-off static build of a public-domain text; python-urllib)"}
EXCERPT = 3500

ERAS = [
    ("النسب والمولد والنشأة", [1, 2, 3, 5, 7, 8, 9, 11, 12]),
    ("الشباب وزواجه بخديجة", [10, 13, 14, 16, 17]),
    ("البعثة وبدء الوحي", [20, 21, 22, 23]),
    ("الدعوة في مكة", [24, 25, 26, 27, 30, 31, 33]),
    ("الهجرة إلى المدينة", [35, 36]),
    ("المغازي", [42, 49, 56, 57]),
    ("الحديبية وفتح مكة", [60, 61, 65, 68]),
    ("حجة الوداع والوفاة", [136, 159, 160]),
]


def api(**params):
    params.setdefault("format", "json")
    params.setdefault("action", "query")
    url = API + "?" + urllib.parse.urlencode(params)
    delay = 4
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 5:
                raise
            print(f"    429 from Wikisource, waiting {delay}s ...")
            time.sleep(delay)
            delay *= 2


def plain(wikitext):
    t = wikitext
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"^[=*#:;].*$", "", t, flags=re.M)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


def excerpt(text, limit=EXCERPT):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in ("\n", "۔", ".", "،"):
        idx = cut.rfind(sep)
        if idx > limit * 0.6:
            return cut[: idx + 1].strip()
    return cut.strip()


def strip_templates(text):
    return re.sub(r"\{\{[^{}]*\}\}", "", text).strip()


def main():
    os.makedirs(OUT, exist_ok=True)
    index = api(action="parse", page=BOOK, prop="wikitext")["parse"]["wikitext"]["*"]
    order = [m[0] for m in re.findall(r"\[\[(" + BOOK + r"/[^\]|]+)\|([^\]]+)\]\]", index)]
    print(f"{len(order)} chapters in the book index")

    pages = []
    cont = {}
    while True:
        d = api(list="allpages", apprefix=BOOK + "/", aplimit="500", **cont)
        pages += [x["title"] for x in d["query"]["allpages"]]
        if "continue" in d:
            cont = d["continue"]
        else:
            break
    by_label = {}
    for t in pages:
        by_label.setdefault(strip_templates(t.split("/")[-1]), t)
    print(f"{len(pages)} chapter pages on Wikisource")

    wanted = []
    for era, picks in ERAS:
        for i in picks:
            if i >= len(order):
                continue
            label = strip_templates(order[i].split("/")[-1])
            real = by_label.get(label)
            if not real:
                real = order[i] if order[i] in pages else None
            if real:
                wanted.append((era, i, real))
            else:
                print("  unmatched index entry:", label)

    texts = {}
    titles = [w[2] for w in wanted]
    for chunk in [titles[i:i + 25] for i in range(0, len(titles), 25)]:
        d = api(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(chunk))
        for pid, page in d["query"]["pages"].items():
            if "revisions" in page:
                texts[page["title"]] = page["revisions"][0]["slots"]["main"]["*"]

    sections, missing = [], []
    for era, i, title in wanted:
        wt = texts.get(title)
        if not wt:
            missing.append(title)
            continue
        text = plain(wt)
        if len(text) < 200:
            missing.append(title)
            continue
        sections.append({
            "era": era,
            "title": strip_templates(title.split("/")[-1]),
            "text": excerpt(text),
            "chars": len(text),
            "url": "https://ar.wikisource.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
        })
        print(f"  {era} | {strip_templates(title.split('/')[-1])} ({len(text)} chars)")

    eras = []
    for era, _ in ERAS:
        items = [s for s in sections if s["era"] == era]
        if items:
            eras.append({"name": era, "sections": items})

    doc = {
        "title": "السيرة النبوية",
        "book": "السيرة الحلبية — إنسان العيون في سيرة الأمين المأمون",
        "author": "علي بن برهان الدين الحلبي (ت ١٠٤٤هـ)",
        "source": {
            "title": "السيرة الحلبية",
            "provider": "ويكي مصدر العربية (Arabic Wikisource)",
            "url": "https://ar.wikisource.org/wiki/" + urllib.parse.quote(BOOK.replace(" ", "_")),
            "note": "الفصول منسوخة حرفيًا من نص الكتاب على ويكي مصدر، مقتطعة عند حد الجملة مع رابط الفصل الكامل.",
        },
        "eras": eras,
        "stats": {"eras": len(eras), "sections": len(sections), "missing": missing},
    }
    with open(os.path.join(OUT, "seerah.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({k: v for k, v in doc["stats"].items() if k != "missing"}, ensure_ascii=False))
    print("missing:", len(missing))


if __name__ == "__main__":
    main()
