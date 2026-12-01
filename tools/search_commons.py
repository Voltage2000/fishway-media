"""Find and download freely licensed videos from Wikimedia Commons (runs on GitHub Actions).

Reads search terms from fetch/commons_queries.json, keeps only licences that allow
commercial reuse WITHOUT share-alike (CC0, public domain, CC BY), downloads a 720p
version of each match into library/footage/commons/, and logs title, author, licence
and page URL in library/LICENSES.csv. CC BY clips need a credit line when used.
"""
import csv
import datetime
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "FISHWAY-asset-bot/1.0 (https://github.com/Voltage2000/fishway-media)"}
# CC BY-SA does not match this pattern on purpose (share-alike is excluded).
OK_LICENCES = re.compile(r"^(cc0|public domain|pd|cc by \d)", re.I)
QUERIES = "fetch/commons_queries.json"
OUT = "library/footage/commons"
LOG = "library/LICENSES.csv"
PER_QUERY = 6
MAX_BYTES = 60_000_000


def api(**params):
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def clean(html):
    return re.sub("<[^>]+>", "", html or "").strip()


def fetch_one(title, writer, seen):
    """Download one Commons file if its licence is allowed. Returns 1 if saved, else 0."""
    info = api(action="query", titles=title, prop="videoinfo",
               viprop="url|size|extmetadata|derivatives")
    page = next(iter(info["query"]["pages"].values()))
    vi = (page.get("videoinfo") or [{}])[0]
    meta = vi.get("extmetadata", {})
    licence = clean(meta.get("LicenseShortName", {}).get("value"))
    if not OK_LICENCES.match(licence):
        print("skip licence:", licence, title)
        return 0

    derivs = vi.get("derivatives", [])
    pick = next((d for d in derivs if "720p" in d.get("transcodekey", "")), None) \
        or next((d for d in derivs if "480p" in d.get("transcodekey", "")), None)
    src = pick["src"] if pick else vi["url"]

    base = re.sub(r"[^A-Za-z0-9._-]+", "_", title.replace("File:", ""))[:80]
    ext = ".webm" if src.endswith(".webm") else os.path.splitext(src)[1]
    dest_name = os.path.splitext(base)[0] + ext
    if dest_name in seen:
        return 0

    data = urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=180).read()
    if len(data) > MAX_BYTES:
        print("skip size:", title)
        return 0
    dest = os.path.join(OUT, dest_name)
    with open(dest, "wb") as out:
        out.write(data)
    seen.add(dest_name)
    writer.writerow([dest, vi.get("descriptionurl", ""), licence,
                     clean(meta.get("Artist", {}).get("value")),
                     datetime.datetime.utcnow().isoformat(timespec="seconds"), src])
    print("OK", dest, licence)
    return 1


def main():
    queries = json.load(open(QUERIES))
    os.makedirs(OUT, exist_ok=True)
    new_log = not os.path.exists(LOG)
    seen = set(os.listdir(OUT))
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_log:
            writer.writerow(["file", "source_page", "licence", "creator", "downloaded_utc", "direct_url"])
        for q in queries:
            try:
                hits = api(action="query", list="search", srsearch=f"{q} filetype:video",
                           srnamespace=6, srlimit=30)["query"]["search"]
            except Exception as e:
                print("ERROR search", q, repr(e))
                continue
            got = 0
            for hit in hits:
                if got >= PER_QUERY:
                    break
                try:
                    got += fetch_one(hit["title"], writer, seen)
                except Exception as e:  # one bad file must not stop the run
                    print("ERROR", hit["title"], repr(e))
    json.dump([], open(QUERIES, "w"))


if __name__ == "__main__":
    main()
