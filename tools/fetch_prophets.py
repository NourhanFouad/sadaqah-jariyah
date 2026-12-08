#!/usr/bin/env python3
"""Build the قصص الأنبياء data files from Ibn Kathir.

Two published books are used, both from Arabic Wikisource under CC BY-SA:

  * البداية والنهاية  — the full history; its prophet chapters are the long ones.
  * قصص الأنبياء      — the stand-alone compilation, used where البداية والنهاية has
                        no chapter of its own (Yusuf, Lut, Yaqub) and for the
                        chapters the compilation carries in fuller form.

For each prophet the longer, chapter-level text is used; the source book, volume
and page link travel with every section so the page can show them.

Rules:
  * The narrative is the source's own words. The cleaner strips wiki markup
    only; it never rewrites, shortens or paraphrases a sentence.
  * Quranic quotations are kept exactly as the source prints them, inside the
    source's own braces, and flagged so the page can style them apart.
  * A quotation is linked to a surah page only when its normalised text occurs
    in exactly one ayah of the site's own Quran data. Otherwise it stays plain.
  * Harun has no chapter of his own in either book. His page is assembled from
    the passages where Ibn Kathir mentions him inside Musa's story, verbatim
    and in order, and says so on the page.

Output: src/SadaqahJariyah/wwwroot/data/prophets/*.json plus index.json
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/prophets")
QURAN = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/quran")
SEARCH = os.path.join(ROOT, "src/SadaqahJariyah/wwwroot/data/search-quran.json")
CACHE = "/tmp/prophets_raw"
UA = {"User-Agent": "SadaqahJariyahSite/1.0 (Quran study site; contact: nourhanfouad@users.noreply.github.com)"}

WIKI = "https://ar.wikisource.org/wiki/"

# The stand-alone compilation, read whole (one API call per volume).
QISAS = [
    ("1", "قصص الأنبياء — الجزء الأول", "قصص الأنبياء لابن كثير/الجزء الأول"),
    ("2", "قصص الأنبياء — الجزء الثاني", "قصص الأنبياء لابن كثير/الجزء الثاني"),
]

# البداية والنهاية, chapter by chapter. title -> prophet id, in reading order.
BIDAYA = [
    ("البداية والنهاية/الجزء الأول/باب خلق آدم عليه السلام", "adam"),
    ("البداية والنهاية/الجزء الأول/احتجاج آدم وموسى عليهما السلام", "adam"),
    ("البداية والنهاية/الجزء الأول/الأحاديث الواردة في خلق آدم", "adam"),
    ("البداية والنهاية/الجزء الأول/وفاة آدم ووصيته إلى ابنه شيث", "adam"),
    ("البداية والنهاية/الجزء الأول/إدريس عليه السلام", "idris"),
    ("البداية والنهاية/الجزء الأول/قصة نوح عليه السلام", "nuh"),
    ("البداية والنهاية/الجزء الأول/ذكر شيء من أخبار نوح عليه السلام", "nuh"),
    ("البداية والنهاية/الجزء الأول/صومه عليه السلام", "nuh"),
    ("البداية والنهاية/الجزء الأول/حجه عليه السلام", "nuh"),
    ("البداية والنهاية/الجزء الأول/قصة هود عليه السلام", "hud"),
    ("البداية والنهاية/الجزء الأول/قصة صالح نبي ثمود عليه السلام", "salih"),
    ("البداية والنهاية/الجزء الأول/قصة إبراهيم خليل الرحمن", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/ذكر مناظرة إبراهيم الخليل مع من ادعى الربوبية", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/ذكر مهاجرة إبراهيم بابنه إسماعيل وأمه هاجر", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/ذكر مولد إسماعيل عليه السلام من هاجر", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/ذكر ثناء الله ورسوله الكريم على عبده وخليله إبراهيم", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/صفة إبراهيم عليه السلام", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/وفاة إبراهيم وما قيل في عمره", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/ذكر أولاد إبراهيم الخليل", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/قصة الذبيح", "ibrahim"),
    ("البداية والنهاية/الجزء الأول/قصة مدين قوم شعيب عليه السلام", "shuayb"),
    ("البداية والنهاية/الجزء الأول/إسماعيل عليه السلام", "ismail"),
    ("البداية والنهاية/الجزء الثاني/ذكر بني إسماعيل وما كان من أمور الجاهلية إلى زمان البعثة", "ismail"),
    ("البداية والنهاية/الجزء الأول/إسحاق بن إبراهيم عليهما الصلاة والتسليم", "ishaq"),
    ("البداية والنهاية/الجزء الأول/باب ذرية إبراهيم", "yaqub"),
    ("البداية والنهاية/الجزء الأول/قصة نبي الله أيوب", "ayyub"),
    ("البداية والنهاية/الجزء الأول/قصة ذي الكفل الذي زعم قوم أنه ابن أيوب", "dhulkifl"),
    ("البداية والنهاية/الجزء الأول/قصة يونس", "yunus"),
    ("البداية والنهاية/الجزء الأول/فضل يونس", "yunus"),
    ("البداية والنهاية/الجزء الأول/قصة موسى الكليم", "musa"),
    ("البداية والنهاية/الجزء الأول/قصة عبادتهم العجل في غيبة موسى كليم الله عنهم", "musa"),
    ("البداية والنهاية/الجزء الأول/قصة موسى والخضر عليهما السلام", "musa"),
    ("البداية والنهاية/الجزء الأول/قصة قارون مع موسى عليه السلام", "musa"),
    ("البداية والنهاية/الجزء الأول/باب ذكر فضائل موسى عليه السلام وشمائله وصفاته ووفائه", "musa"),
    ("البداية والنهاية/الجزء الثاني/قصة داود وما كان في أيامه وذكر فضائله وشمائله ودلائل نبوته وإعلامه", "dawud"),
    ("البداية والنهاية/الجزء الثاني/قصة سليمان بن داود عليهما السلام", "sulayman"),
    ("البداية والنهاية/الجزء الأول/ذكر قصتي الخضر وإلياس عليهما السلام", "ilyas"),
    ("البداية والنهاية/الجزء الأول/وأما إلياس عليه السلام", "ilyas"),
    ("البداية والنهاية/الجزء الثاني/قصة اليسع عليه السلام", "alyasa"),
    ("البداية والنهاية/الجزء الثاني/قصة زكريا ويحيى عليهما السلام", "zakariya"),
    ("البداية والنهاية/الجزء الثاني/بيان سبب قتل يحيى عليه السلام", "yahya"),
    ("البداية والنهاية/الجزء الثاني/قصة عيسى بن مريم عبد الله ورسوله وابن أمته عليه من الله أفضل الصلاة والسلام", "isa"),
    ("البداية والنهاية/الجزء الثاني/ميلاد العبد الرسول عيسى بن مريم العذراء البتول", "isa"),
    ("البداية والنهاية/الجزء الثاني/ذكر منشأ عيسى بن مريم عليهما السلام", "isa"),
    ("البداية والنهاية/الجزء الثاني/ذكر رفع عيسى عليه السلام إلى السماء", "isa"),
    ("البداية والنهاية/الجزء الثاني/ذكر صفة عيسى عليه السلام وشمائله وفضائله", "isa"),
    ("البداية والنهاية/الجزء الثاني/فصل اختلاف أصحاب المسيح في رفع عيسى إلى السماء.", "isa"),
    # الجزء السادس: أبواب «القول فيما أوتي ...» من دلائل النبوة، وفيه زيادات على القصص
    ("البداية والنهاية/الجزء السادس/القول فيما أعطي إدريس عليه السلام", "idris"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي نوح عليه السلام", "nuh"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي هود عليه السلام", "hud"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي صالح عليه السلام", "salih"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي إبراهيم الخليل عليه السلام", "ibrahim"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي موسى عليه السلام", "musa"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي داود عليه السلام", "dawud"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي سليمان بن داود عليه السلام", "sulayman"),
    ("البداية والنهاية/الجزء السادس/القول فيما أوتي عيسى بن مريم عليه السلام", "isa"),
    ("البداية والنهاية/الجزء التاسع/الكلام على ما يتعلق برأس يحيى بن زكريا عليهما السلام", "yahya"),
]

# تاريخ الطبري (تاريخ الرسل والملوك), read by section.
TABARI = [
    ("تاريخ الطبري/الجزء الأول", "57", "إلياس واليسع عليهما السلام", "alyasa"),
    ("تاريخ الطبري/الجزء الأول", "57", "إلياس واليسع عليهما السلام", "ilyas"),
]

# Prophets the two books fold into another prophet's story. Their page carries the
# passages where Ibn Kathir names them, verbatim, each labelled with the chapter it
# came from, so the page never pretends to be a chapter the book does not have.
MENTIONS = {
    "yaqub": ("yusuf", ["يعقوب", "إسرائيل"]),
}

BOOK_BIDAYA = "البداية والنهاية لابن كثير"
BOOK_TABARI = "تاريخ الطبري (تاريخ الرسل والملوك)"
BOOK_DURR = "الدر المنثور في التفسير بالمأثور — جلال الدين السيوطي"

# Tafsir pages: keep only the paragraphs that name the prophet (verbatim, with isnads).
TAFSIR_MENTIONS = [
    ("الدر المنثور/سورة الأنبياء", ["الكفل"], "dhulkifl", "ما ورد في ذي الكفل — سورة الأنبياء"),
    ("الدر المنثور/سورة الأنبياء", ["اليسع"], "alyasa", "ما ورد في اليسع — سورة الأنبياء"),
    ("الدر المنثور/سورة الأنبياء", ["إدريس"], "idris", "ما ورد في إدريس — سورة الأنبياء"),
    ("الدر المنثور/سورة الأنبياء", ["يحيى", "زكريا"], "yahya", "ما ورد في يحيى وزكريا — سورة الأنبياء"),
]
BOOK_QISAS = "قصص الأنبياء لابن كثير"

# Quran order. `match` routes a section of the stand-alone compilation to a prophet.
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
    ("harun", "هارون", []),
    ("dawud", "داود", ["داود"]),
    ("sulayman", "سليمان", ["سليمان بن داود"]),
    ("ilyas", "إلياس", ["الخضر وإلياس"]),
    ("alyasa", "اليسع", ["اليسع"]),
    ("zakariya", "زكريا", ["زكريا ويحيى"]),
    ("yahya", "يحيى", ["قتل يحيى"]),
    ("isa", "عيسى", ["عيسى بن مريم", "ميلاد العبد الرسول", "حقيقة عيسى", "منشأ عيسى", "نزول الكتب الأربعة",
                     "خبر المائدة", "رفع عيسى", "صفة عيسى", "أصحاب المسيح", "بناء بيت لحم"]),
]

OTHER_KEYS = ["أمم أهلكوا", "أصحاب الرس", "قوم يس", "خراب بيت المقدس", "عمارة بيت المقدس",
              "أنبياء بني إسرائيل", "منزه عن الولد", "حزقيل", "شمويل", "دانيال", "العزير"]
OTHER = "other"


def api(params):
    query = urllib.parse.urlencode(params)
    url = "https://ar.wikisource.org/w/api.php?" + query
    last = None
    for attempt in range(5):
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read().decode("utf-8")
            return json.loads(body)
        except Exception as exc:  # network hiccup or 429
            last = exc
            time.sleep(4 * (attempt + 1))
    raise SystemExit("wikisource api failed: %s" % last)


def fetch_wikitext(page, cache_name):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return open(path, encoding="utf-8").read()
    data = api({"action": "parse", "page": page, "prop": "wikitext", "format": "json", "formatversion": "2"})
    text = data["parse"]["wikitext"]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    time.sleep(0.4)
    return text


def fetch_section(page, index, cache_name):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return open(path, encoding="utf-8").read()
    data = api({"action": "parse", "page": page, "section": index, "prop": "wikitext",
                "format": "json", "formatversion": "2"})
    text = data["parse"]["wikitext"]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    time.sleep(0.4)
    return text


def page_url(page):
    return WIKI + urllib.parse.quote(page.replace(" ", "_"))


def split_sections(wikitext):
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


def route_qisas(heading, previous):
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

    bidaya = {}   # pid -> [section]
    for page, pid in BIDAYA:
        cache = "bidaya_%s.wiki" % re.sub(r"[^\w]+", "_", page.split("/")[-1])[:60]
        wikitext = fetch_wikitext(page, cache)
        paras = paragraphs(wikitext)
        if not paras:
            print("  ! empty:", page)
            continue
        bidaya.setdefault(pid, []).append({
            "book": BOOK_BIDAYA,
            "volume": page.split("/")[1],
            "heading": page.split("/")[-1],
            "url": page_url(page),
            "paras": mark_quotes(paras, ayahs, surah_names),
        })

    for page, index, heading, pid in TABARI:
        cache = "tabari_%s_%s.wiki" % (re.sub(r"[^\w]+", "_", page.split("/")[-1])[:30], index)
        wikitext = fetch_section(page, index, cache)
        paras = paragraphs(wikitext)
        if not paras:
            print("  ! empty tabari:", page, index)
            continue
        bidaya.setdefault(pid, []).append({
            "book": BOOK_TABARI,
            "volume": page.split("/")[-1],
            "heading": heading,
            "url": page_url(page),
            "paras": mark_quotes(paras, ayahs, surah_names),
        })

    for page, needles, pid, heading in TAFSIR_MENTIONS:
        cache = "tafsir_%s.wiki" % re.sub(r"[^\w]+", "_", page.split("/")[-1])[:30]
        wikitext = fetch_wikitext(page, cache)
        paras = [t for t in paragraphs(wikitext) if any(n in t for n in needles)]
        if not paras:
            print("  ! empty tafsir:", page, needles)
            continue
        bidaya.setdefault(pid, []).append({
            "book": BOOK_DURR,
            "volume": page.split("/")[-1],
            "heading": heading,
            "url": page_url(page),
            "paras": mark_quotes(paras, ayahs, surah_names),
        })

    qisas = {}    # pid -> [section]
    unrouted = []
    for volume_id, volume_name, page in QISAS:
        wikitext = fetch_wikitext(page, "v%s_full.wiki" % volume_id)
        previous = None
        for heading, body in split_sections(wikitext):
            paras = paragraphs(body)
            if not paras:
                continue
            pid = route_qisas(heading, previous)
            previous = pid
            section = {
                "book": BOOK_QISAS,
                "volume": volume_name,
                "heading": heading,
                "url": page_url(page),
                "paras": mark_quotes(paras, ayahs, surah_names),
            }
            if pid == OTHER:
                unrouted.append({"book": BOOK_QISAS, "volume": volume_name, "heading": heading,
                                 "paras": len(paras)})
            else:
                qisas.setdefault(pid, []).append(section)

    def section_text(sec):
        return " ".join(seg["t"] for para in sec["paras"] for seg in para)

    def merge(pid):
        """Both books, near-duplicate chapters collapsed to the longer copy.

        The two books overlap (قصص الأنبياء is compiled from البداية والنهاية), so a
        chapter that appears in both is kept once, in its longer form.
        """
        picked = []
        for sec in bidaya.get(pid, []) + qisas.get(pid, []):
            words = set(normalise(section_text(sec))[:1200].split())
            dup = None
            for i, kept in enumerate(picked):
                kwords = set(normalise(section_text(kept))[:1200].split())
                if not words or not kwords:
                    continue
                overlap = len(words & kwords) / len(words | kwords)
                if overlap > 0.45:
                    dup = i
                    break
            if dup is None:
                picked.append(sec)
            elif len(section_text(sec)) > len(section_text(picked[dup])):
                picked[dup] = sec
        return picked

    os.makedirs(OUT, exist_ok=True)
    index = []
    for order, (pid, name, _keys) in enumerate(PROPHETS, start=1):
        sections = merge(pid)
        assembled = False
        mentions = MENTIONS.get(pid)
        if mentions:
            source_pid, needles = mentions
            extra = []
            for sec in merge(source_pid):
                keep = [p for p in sec["paras"]
                        if any(n in seg["t"] for p in [p] for seg in p for n in needles)]
                if keep:
                    extra.append({"book": sec["book"], "volume": sec["volume"],
                                  "heading": "ذكره في: " + sec["heading"],
                                  "url": sec["url"], "paras": keep})
            sections = sections + extra
            assembled = True

        if pid == "harun" and not sections:
            # No chapter of his own in either book: collect the passages where Ibn
            # Kathir mentions him inside Musa's story, verbatim and in order.
            picked = []
            for sec in merge("musa"):
                keep = [p for p in sec["paras"] if any("هارون" in seg["t"] for seg in p)]
                if keep:
                    picked.append({"book": sec["book"], "volume": sec["volume"],
                                   "heading": "ذكره في: " + sec["heading"],
                                   "url": sec["url"], "paras": keep})
            sections = picked
            assembled = True

        chars = sum(len(seg["t"]) for sec in sections for para in sec["paras"] for seg in para)
        quotes = sum(1 for sec in sections for para in sec["paras"] for seg in para if seg.get("q"))
        linked = sum(1 for sec in sections for para in sec["paras"] for seg in para
                     if seg.get("q") and "s" in seg)
        doc = {"id": pid, "name": name, "order": order, "sections": sections,
               "chars": chars, "quotes": quotes, "linkedQuotes": linked, "assembled": assembled}
        with open(os.path.join(OUT, "%s.json" % pid), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
        index.append({"id": pid, "name": name, "order": order,
                      "sections": len(sections), "chars": chars, "quotes": quotes,
                      "linkedQuotes": linked, "assembled": assembled})
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, "unrouted.json"), "w", encoding="utf-8") as fh:
        json.dump(unrouted, fh, ensure_ascii=False, indent=1)

    for row in index:
        print("%2d %-10s sections=%-2d chars=%-7d quotes=%-3d linked=%-3d %s" %
              (row["order"], row["id"], row["sections"], row["chars"], row["quotes"],
               row["linkedQuotes"], "assembled" if row["assembled"] else ""))
    print("total chars:", sum(r["chars"] for r in index))
    print("unrouted sections:", len(unrouted))


if __name__ == "__main__":
    main()
