"""Search Pexels for licensed stock video and download the best matches (runs on GitHub Actions).

Needs the repo secret PEXELS_API_KEY (free key from https://www.pexels.com/api/).
Reads search terms from fetch/pexels_queries.json. For each term it keeps the top
PER_QUERY results, preferring portrait (9:16) clips, and downloads the largest HD file
up to 1920 px tall into library/footage/pexels/. Each file is logged in
library/LICENSES.csv with the Pexels page, videographer and date (Pexels License:
free commercial use, credit appreciated but not required).
"""
import csv
import datetime
import json
import os
import urllib.parse
import urllib.request

KEY = os.environ.get("PEXELS_API_KEY", "")
QUERIES = "fetch/pexels_queries.json"
OUT = "library/footage/pexels"
LOG = "library/LICENSES.csv"
PER_QUERY = 4


def api(path, **params):
    url = "https://api.pexels.com/v1/" + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Authorization": KEY, "User-Agent": "FISHWAY-asset-bot/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def best_file(video):
    """Largest HD mp4 that is at most 1920 px on its long side."""
    files = [f for f in video["video_files"] if f.get("file_type") == "video/mp4" and f.get("height")]
    files = [f for f in files if max(f["width"], f["height"]) <= 1920] or files
    return max(files, key=lambda f: f["width"] * f["height"])


def main():
    if not KEY:
        print("PEXELS_API_KEY secret is not set - skipping Pexels search")
        return
    queries = json.load(open(QUERIES))
    os.makedirs(OUT, exist_ok=True)
    new_log = not os.path.exists(LOG)
    have = set(os.listdir(OUT))
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_log:
            writer.writerow(["file", "source_page", "licence", "creator", "downloaded_utc", "direct_url"])
        for q in queries:
            try:
                res = api("videos/search", query=q, orientation="portrait", per_page=15)
                videos = res["videos"] or api("videos/search", query=q, per_page=15)["videos"]
            except Exception as e:
                print("ERROR search", q, repr(e))
                continue
            for v in videos[:PER_QUERY]:
                name = f"pexels-{v['id']}.mp4"
                if name in have:
                    continue
                try:
                    vf = best_file(v)
                    data = urllib.request.urlopen(
                        urllib.request.Request(vf["link"], headers={"User-Agent": "FISHWAY-asset-bot/1.0"}),
                        timeout=180).read()
                    dest = os.path.join(OUT, name)
                    with open(dest, "wb") as out:
                        out.write(data)
                    have.add(name)
                    writer.writerow([dest, v["url"], "Pexels License", v["user"]["name"],
                                     datetime.datetime.utcnow().isoformat(timespec="seconds"), vf["link"]])
                    print("OK", dest, f"{vf['width']}x{vf['height']}", q)
                except Exception as e:
                    print("ERROR", v.get("url"), repr(e))
    json.dump([], open(QUERIES, "w"))


if __name__ == "__main__":
    main()
