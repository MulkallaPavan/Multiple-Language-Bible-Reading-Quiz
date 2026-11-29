#!/usr/bin/env python3
"""Download every UECF Bible once and save it as data/<code>.json for the quiz app.
Usage:  python3 build_offline.py            (all languages, resumable)
        python3 build_offline.py hi ta fr   (only these language codes)
Run it next to index.html, then commit the data/ folder to GitHub."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://www.uecf.net/"
LANGS = {c: s for c, s in (l.split("|") for l in """te|bible
bn|bengalibible
gu|gujaratibible
hi|hindibible
sa|sanskritbible
ne|nepalibible
kn|kannadabible
ml|malayalambible
mr|marathibible
or|oriyabible
pa|punjabibible
si|sinhalabible
ta|tamilbible
ur|urdubible
ar|arabicbible
zh|chinesebible
fr|frenchbible
de|germanbible
he|hebrewbible
id|indonesianbible
ja|japanesebible
ko|koreanbible
la|latin
pt|portuguesebible
ru|russianbible
es|spanishbible
el|greek-bible
ace|acehnesebible
af|afrikaansbible
sq|albanianbible
am|amharicbible
bg|bulgarianbible
my|burmesebible
ceb|cebuanobible
hr|croatianbible
cs|czechbible
da|danishbible
nl|dutchbible
fj|fijianbible
fi|finnishbible
hu|hungarianbible
is|icelandicbible
it|italianbible
mn|mongolianbible
no|norwegianbible
fa|persianbible
pl|polishbible
ro|romanianbible
sr|serbianbible
so|somalibible
sv|swedishbible
tl|tagalogbible
th|thaibible
tr|turkishbible
uk|ukrainianbible
vi|vietnamesebible
xh|xhosabible
zu|zulubible""".split("\n"))}
# English and Telugu are already embedded in index.html; remove "te" so it is skipped.
LANGS.pop("te")

BOOKS = ("Genesis,Exodus,Leviticus,Numbers,Deuteronomy,Joshua,Judges,Ruth,1 Samuel,2 Samuel,1 Kings,2 Kings,"
 "1 Chronicles,2 Chronicles,Ezra,Nehemiah,Esther,Job,Psalms,Proverbs,Ecclesiastes,Song of Solomon,Isaiah,"
 "Jeremiah,Lamentations,Ezekiel,Daniel,Hosea,Joel,Amos,Obadiah,Jonah,Micah,Nahum,Habakkuk,Zephaniah,Haggai,"
 "Zechariah,Malachi,Matthew,Mark,Luke,John,Acts,Romans,1 Corinthians,2 Corinthians,Galatians,Ephesians,"
 "Philippians,Colossians,1 Thessalonians,2 Thessalonians,1 Timothy,2 Timothy,Titus,Philemon,Hebrews,James,"
 "1 Peter,2 Peter,1 John,2 John,3 John,Jude,Revelation").split(",")
ALT = {"Psalms": ["psalm"], "Song of Solomon": ["song-of-songs", "songs"], "Revelation": ["revelations"]}

def candidates(name):
    b = name.lower().replace(" ", "-")
    out = [b, b.replace("-", ""), b.replace("-", "_")] + ALT.get(name, [])
    return list(dict.fromkeys(out))

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 bible-quiz-offline-builder"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(1 + attempt)
        except Exception:
            time.sleep(1 + attempt)
    return None

def fetch_book(slug, i, known):
    for bid in ([known[i]] if i in known else candidates(BOOKS[i])):
        j = get(f"{BASE}{slug}/data/books/{bid}.json")
        if j and isinstance(j.get("chapters"), list):
            chs = sorted(j["chapters"], key=lambda c: c.get("n", 0))
            return j.get("name") or BOOKS[i], [[v["t"] for v in sorted(c["verses"], key=lambda v: v.get("n", 0))] for c in chs], bid
    return None

def build(code, slug):
    out = f"data/{code}.json"
    if os.path.exists(out):
        print(f"[skip] {code} already built"); return
    print(f"[start] {code} ({slug})")
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda i: fetch_book(slug, i, {}), range(66)))
    missing = [BOOKS[i] for i, r in enumerate(res) if r is None]
    if len(missing) > 20:
        print(f"[FAIL] {code}: {len(missing)} books not found - nothing saved. Check the slug/book file names."); return
    data = {"n": [r[0] if r else BOOKS[i] for i, r in enumerate(res)],
            "c": [r[1] if r else [] for r in res]}
    os.makedirs("data", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"[done] {code}: {os.path.getsize(out)//1024} KB" + (f", missing: {', '.join(missing)}" if missing else ""))

if __name__ == "__main__":
    want = sys.argv[1:] or list(LANGS)
    for c in want:
        if c in LANGS: build(c, LANGS[c])
        else: print(f"[?] unknown code {c}")
