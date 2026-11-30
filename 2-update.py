"""Refresh data.json from the public Asmar YouTube channel. Keeps the old file if anything looks wrong."""
import json, re, subprocess, sys, html, datetime, urllib.request
CH = "UCaFVLbMDsxj2kH5wAHNNtqA"
SKIP = {"PLtnweW1PQ1B0c_ZVpmC-bj-jxGf3OQfV0"}
BAD = ("[Private video]", "[Deleted video]")

def ytdlp(url):
    out = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--no-warnings", url],
                         capture_output=True, text=True, timeout=240)
    if out.returncode != 0 or "{" not in out.stdout:
        raise RuntimeError(out.stderr[-300:])
    return json.loads(out.stdout[out.stdout.index("{"):])

def main():
    try:
        old = json.load(open("data.json", encoding="utf8"))
    except Exception:
        old = None
    try:
        pls = {}
        for e in ytdlp(f"https://www.youtube.com/channel/{CH}/playlists")["entries"]:
            if e["id"] in SKIP or not e.get("title"):
                continue
            d = ytdlp("https://www.youtube.com/playlist?list=" + e["id"])
            vids = [[v["id"], v["title"]] for v in d.get("entries", [])
                    if v.get("id") and v.get("title") and v["title"] not in BAD]
            pls[e["id"]] = {"title": e["title"], "videos": vids}
        req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={CH}",
                                     headers={"User-Agent": "Mozilla/5.0"})
        x = urllib.request.urlopen(req, timeout=30).read().decode()
        latest = [[re.search(r"<yt:videoId>(.*?)<", t).group(1),
                   html.unescape(re.search(r"<title>(.*?)</title>", t).group(1)),
                   re.search(r"<published>(.*?)<", t).group(1)[:10]]
                  for t in re.findall(r"<entry>(.*?)</entry>", x, re.S)]
    except Exception as ex:
        print("fetch failed, keeping old data:", ex); return 0
    total = sum(len(p["videos"]) for p in pls.values())
    if old:
        ot = sum(len(p["videos"]) for p in old["playlists"].values())
        if len(pls) < 0.8 * len(old["playlists"]) or total < 0.8 * ot or not latest:
            print(f"suspicious result ({len(pls)} lists, {total} videos vs {len(old['playlists'])}, {ot}); keeping old data"); return 0
    new = {"channel": CH, "generated": datetime.date.today().isoformat(),
           "playlists": pls, "latest": latest}
    json.dump(new, open("data.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    print(f"ok: {len(pls)} playlists, {total} videos, {len(latest)} latest")
    return 0
sys.exit(main())
