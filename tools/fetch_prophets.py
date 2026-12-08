#!/usr/bin/env python3
"""Build the قصص الأنبياء data files from Ibn Kathir's Qisas al-Anbiya.

Source: Arabic Wikisource, two volumes, CC BY-SA.
  vol 1: https://ar.wikisource.org/wiki/قصص_الأنبياء_لابن_كثير/الجزء_الأول
  vol 2: https://ar.wikisource.org/wiki/قصص_الأنبياء_لابن_كثير/الجزء_الثاني

Rules:
  * The narrative is the source's own words. The cleaner strips wiki markup
    only; it never rewrites, shortens or paraphrases a sentence.
  * Quranic quotations are kept exactly as the source prints them, inside the
    source's own braces, and flagged so the page can style them apart.
  * A quotation is linked to a surah page only when its normalised text occurs
    in exactly one ayah of the site's own Quran data. Otherwise it stays plain.

Output: src/SadaqahJariyah/wwwroot/data/prophets/*.json plus index.json
"""

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/prophets")
QURAN = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")
SEARCH = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/search-quran.json")
CACHE = "/tmp/prophets_raw"
UA = {"User-Agent": "SadaqahJariyahSite/1.0 (Quran study site; contact: nourhanfouad@users.noreply.github.com)"}

VOLUMES = [
    ("1", "الجزء الأول", "قصص الأنبياء لابن كثير/الجزء الأول",
     "https://ar.wikisource.org/wiki/%D9%82%D8%B5%D8%B5_%D8%A7%D9%84%D8%A3%D9%86%D8%A8%D9%8A%D8%A7%D8%A1_%D9%84%D8%A7%D8%A8%D9%86_%D9%83%D8%AB%D9%8A%D8%B1/%D8%A7%D9%84%D8%AC%D8%B2%D8%A1_%D8%A7%D9%84%D8%A3%D9%88%D9%84"),
    ("2", "الجزء الثاني", "قصص الأنبياء لابن كثير/الجزء الثاني",
     "https://ar.wikisource.org/wiki/%D9%82%D8%B5%D8%B5_%D8%A7%D9%84%D8%A3%D9%86%D8%A8%D9%8A%D8%A7%D8%A1_%D9%84%D8%A7%D8%A8%D9%86_%D9%83%D8%AB%D9%8A%D8%B1/%D8%A7%D9%84%D8%AC%D8%B2%D8%A1_%D8%A7%D9%84%D8%AB%D8%A7%D9%86%D9%8A"),
]

# Quran order. `match` is the heading keyword(s) that route a source section to
# this prophet; `order` is the position in the list of prophets.
PROPHETS = [
    ("adam", "آدم", ["خلق آدم", "احتجاج آدم", "الأحاديث الواردة في خلق آدم", "ابني آدم", "وفاة آدم"]),
    ("idris", "إدريس", ["إدريس"]),
    ("nuh", "نوح", ["نوح"]),
    ("hud", "هود", ["هود"]),
    ("salih", "صالح", ["صالح"]),
    ("ibrahim", "إبراهيم", ["إبراهيم الخليل", "مناظرة إبراهيم", "هجرة الخليل", "مولد إسماعيل", "مهاجرة إبراهيم",
                            "قصة الذبيح", "مولد إسحاق", "بناية البيت العتيق", "ثناء الله ورسوله", "قصره في الجنة",
                            "صفة إبراهيم", "وفاة إبراهيم", "أولاد إبراهيم"]),
    ("lut", "لوط", ["لوط"]),
    ("shuayb", "شعيب", ["شعيب"]),
    ("ismail", "إسماعيل", ["ذكر إسماعيل عليه السلام"]),
    ("ishaq", "إسحاق", ["إسحاق بن إبراهيم"]),
    ("yaqub", "يعقوب", ["ذرية إبراهيم"]),
    ("yusuf", "يوسف", ["يوسف بن راحيل"]),
    ("ayyub", "أيوب", ["أيوب"]),
    ("dhulkifl", "ذو الكفل", ["ذي الكفل"]),
    ("yunus", "يونس", ["يونس"]),
    ("musa", "موسى", ["كليم الله موسى", "بني إسرائيل بعد هلاك فرعون", "دخول بني إسرائيل التيه", "سؤال الرؤية",
                       "عبادتهم العجل", "حديث آخر بمعنى ما ذكره ابن حبان", "بقرة بني إسرائيل", "موسى والخضر",
                       "حديث الفتون", "بناء قبة الزمان", "قارون مع موسى", "فضائل موسى", "حجه عليه السلام إلى البيت",
                       "وفاته عليه السلام", "نبوة يوشع"]),
    ("harun", "هارون", ["هارون"]),
    ("dawud", "داود", ["داود", "بدء أمر داود"]),
    ("sulayman", "سليمان", ["سليمان بن داود"]),
    ("ilyas", "إلياس", ["الخضر وإلياس"]),
    ("alyasa", "اليسع", ["اليسع"]),
    ("zakariya", "زكريا", ["زكريا ويحيى"]),
    ("yahya", "يحيى", ["قتل يحيى"]),
    ("isa", "عيسى", ["عيسى بن مريم", "ميلاد العبد الرسول", "حقيقة عيسى", "منشأ عيسى", "نزول الكتب الأربعة",
                     "خبر المائدة", "رفع عيسى", "صفة عيسى", "أصحاب المسيح", "بناء بيت لحم"]),
]

# Source sections that are not one prophet's story, or that the book keeps as
# general chapters. They are reported, never dropped silently.
OTHER_KEYS = ["أمم أهلكوا", "أصحاب الرس", "قوم يس", "خراب بيت المقدس", "عمارة بيت المقدس",
              "أنبياء بني إسرائيل", "منزه عن الولد", "حزقيل", "شمويل", "دانيال", "العزير"]
OTHER = "other"


def fetch(volume_id, page):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "v%s_full.wiki" % volume_id)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return open(path, encoding="utf-8").read()
    query = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext",
                                    "format": "json", "formatversion": "2"})
    url = "https://ar.wikisource.org/w/api.php?" + query
    last = None
    for attempt in range(5):
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read().decode("utf-8")
            text = json.loads(body)["parse"]["wikitext"]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            return text
        except Exception as exc:  # network hiccup or 429
            last = exc
            time.sleep(5 * (attempt + 1))
    raise SystemExit("could not fetch %s: %s" % (page, last))


def split_sections(wikitext):
    """Return [(heading, body)] in document order, split on level-2..4 headings."""
    lines = wikitext.split("\n")
    sections, heading, body = [], None, []
    head_re = re.compile(r"^(={2,4})\s*(.*?)\s*\1\s*$")
    for line in lines:
        m = head_re.match(line.strip())
        if m:
            if heading is not None:
                sections.append((heading, "\n".join(body)))
            heading, body = m.group(2), []
        else:
            body.append(line)
    if heading is not None:
        sections.append((heading, "\n".join(body)))
    return sections


def clean_markup(text):
    """Strip wiki markup. Words are never changed."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    prev = None
    while prev != text:  # nested templates, innermost first
        prev = text
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\]", "", text)
    text = re.sub(r"'{2,5}", "", text)
    return text


def paragraphs(body):
    """One non-empty cleaned line per paragraph, in source order."""
    out = []
    for raw in clean_markup(body).split("\n"):
        line = re.sub(r"^[\*#:;]+\s*", "", raw.strip())
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if line.startswith("|") or line.startswith("}"):
            continue
        out.append(line)
    return out


DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u06D6-\u06ED\u0640]")


def normalise(text):
    text = DIACRITICS.sub("", text)
    text = re.sub("[أإآٱ]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    text = re.sub(r"[^\u0621-\u064A\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_ayah_index():
    rows = json.load(open(SEARCH, encoding="utf-8"))
    return [(r["s"], r["a"], normalise(r["x"])) for r in rows]


def load_surah_names():
    names = {}
    for n in range(1, 115):
        path = os.path.join(QURAN, "%03d.json" % n)
        if os.path.exists(path):
            names[n] = json.load(open(path, encoding="utf-8"))["name"]
    return names


QUOTE = re.compile(r"\{([^{}]{6,})\}")


def mark_quotes(paras, ayahs, surah_names):
    """Split each paragraph into plain and Quran-quoted segments, linking a quote
    to a surah page only when it occurs in exactly one ayah."""
    out = []
    for p in paras:
        segments, pos = [], 0
        for m in QUOTE.finditer(p):
            if m.start() > pos:
                segments.append({"t": p[pos:m.start()]})
            quote = m.group(1).strip()
            needle = normalise(quote)
            hits = [s for s in ayahs if needle and needle in s[2]]
            seg = {"t": quote, "q": True}
            if len(hits) == 1:
                seg["s"] = hits[0][0]
                seg["a"] = hits[0][1]
                seg["sn"] = surah_names.get(hits[0][0], "")
            segments.append(seg)
            pos = m.end()
        if pos < len(p):
            segments.append({"t": p[pos:]})
        if not segments:
            segments = [{"t": p}]
        out.append(segments)
    return out


def route(heading, previous):
    """Pick the prophet a source section belongs to.

    The longest matching keyword wins, so "سليمان بن داود" does not fall to
    داود and "ذي الكفل ... ابن أيوب" does not fall to أيوب. A heading that
    matches nothing continues the previous prophet's story, which is how the
    source runs (e.g. "ذكر صومه عليه السلام" inside نوح).
    """
    if heading.strip() == "فصل":
        return OTHER
    for key in OTHER_KEYS:
        if key in heading:
            return OTHER
    best, best_len = None, 0
    for pid, _name, keys in PROPHETS:
        for key in keys:
            if key in heading and len(key) > best_len:
                best, best_len = pid, len(key)
    if best:
        return best
    return previous if previous and previous != OTHER else OTHER


def main():
    ayahs = load_ayah_index()
    surah_names = load_surah_names()
    buckets = {pid: [] for pid, _, _ in PROPHETS}
    buckets[OTHER] = []
    for volume_id, volume_name, page, url in VOLUMES:
        wikitext = fetch(volume_id, page)
        previous = None
        for heading, body in split_sections(wikitext):
            paras = paragraphs(body)
            if not paras:
                continue
            pid = route(heading, previous)
            previous = pid
            print("  v%s %-10s %s" % (volume_id, pid, heading[:60]))
            buckets[pid].append({
                "volume": volume_id,
                "volumeName": volume_name,
                "heading": heading,
                "url": url,
                "paras": mark_quotes(paras, ayahs, surah_names),
            })

    os.makedirs(OUT, exist_ok=True)
    index = []
    for order, (pid, name, _) in enumerate(PROPHETS, start=1):
        sections = buckets[pid]
        chars = sum(len(seg["t"]) for sec in sections for para in sec["paras"] for seg in para)
        quotes = sum(1 for sec in sections for para in sec["paras"] for seg in para if seg.get("q"))
        linked = sum(1 for sec in sections for para in sec["paras"] for seg in para if seg.get("q") and "s" in seg)
        doc = {"id": pid, "name": name, "order": order, "sections": sections,
               "chars": chars, "quotes": quotes, "linkedQuotes": linked}
        with open(os.path.join(OUT, "%s.json" % pid), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
        index.append({"id": pid, "name": name, "order": order,
                      "sections": len(sections), "chars": chars, "quotes": quotes,
                      "linkedQuotes": linked})
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "unrouted.json"), "w", encoding="utf-8") as fh:
        json.dump([{"volume": s["volume"], "heading": s["heading"],
                    "paras": len(s["paras"])} for s in buckets[OTHER]], fh, ensure_ascii=False, indent=1)

    for row in index:
        print("%2d %-10s sections=%-2d chars=%-6d quotes=%-3d linked=%-3d" %
              (row["order"], row["id"], row["sections"], row["chars"], row["quotes"], row["linkedQuotes"]))
    print("unrouted sections:", len(buckets[OTHER]))


if __name__ == "__main__":
    main()
