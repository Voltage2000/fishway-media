"""Download queued assets into the library (runs on GitHub Actions, which has full internet).

How it works:
1. Claude adds entries to fetch/queue.json and pushes.
2. The workflow runs this script: each entry is downloaded to its `dest` path.
3. Every download is logged in library/LICENSES.csv (source page, licence, date).
4. The queue is emptied and the new files are committed back to the repo.

Queue entry fields:
  url          direct file URL, OR a Pixabay/Mixkit video page (the MP4 link is found for you)
  dest         path inside the repo, e.g. library/footage/winter-river-snowfall.mp4
  source_page  page the asset came from (kept for licence proof)
  licence      e.g. "Pixabay Content License", "Mixkit Stock Video Free License", "Own asset"
  creator      optional
"""
import csv
import datetime
import json
import os
import re
import sys
import urllib.request

QUEUE = "fetch/queue.json"
LOG = "library/LICENSES.csv"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def resolve(url):
    """Turn a stock video *page* into a direct MP4 link (largest up to 1080p)."""
    if url.lower().split("?")[0].endswith((".mp4", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".wav", ".mp3")):
        return url
    html = get(url).decode("utf-8", "ignore")
    links = re.findall(r'https://[^"\'\s]+?\.mp4', html)
    if not links:
        raise RuntimeError(f"no MP4 link found on {url}")

    def score(link):  # prefer 1080 > 720 > anything else, never 4K
        for rank, tag in enumerate(["1080", "720", "large", "medium", "360"]):
            if tag in link:
                return rank
        return 9
    links = [l for l in links if "2160" not in l and "4k" not in l.lower()]
    return sorted(set(links), key=score)[0]


def main():
    queue = json.load(open(QUEUE)) if os.path.exists(QUEUE) else []
    if not queue:
        print("queue empty")
        return
    os.makedirs(os.path.dirname(LOG), exist_ok=True)  # git does not keep empty folders
    new_log = not os.path.exists(LOG)
    failed = []
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_log:
            w.writerow(["file", "source_page", "licence", "creator", "downloaded_utc", "direct_url"])
        for item in queue:
            try:
                direct = resolve(item["url"])
                data = get(direct)
                os.makedirs(os.path.dirname(item["dest"]), exist_ok=True)
                open(item["dest"], "wb").write(data)
                w.writerow([item["dest"], item.get("source_page", item["url"]), item.get("licence", ""),
                            item.get("creator", ""), datetime.datetime.utcnow().isoformat(timespec="seconds"),
                            direct])
                print("OK", item["dest"], len(data), "bytes")
            except Exception as e:  # keep going; failed items stay in the queue
                print("FAILED", item.get("dest"), e, file=sys.stderr)
                failed.append({**item, "error": str(e)})
    json.dump(failed, open(QUEUE, "w"), indent=2)


if __name__ == "__main__":
    main()
