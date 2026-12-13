"""Credits for named Commons files (request/info.txt, one file name per line) -> out/info.json."""
import json, os, re, time, urllib.parse, urllib.request
UA = "WorldOnRailsCredits/1.0 (credit lines for Commons files) python-urllib/3"
API = "https://commons.wikimedia.org/w/api.php?"
def strip(s): return re.sub(r"<[^>]+>", "", s or "").strip()
names = [l.strip() for l in open("request/info.txt", encoding="utf-8") if l.strip() and not l.startswith("#")]
out = {}
for i in range(0, len(names), 40):
    p = dict(action="query", prop="imageinfo", iiprop="size|extmetadata", titles="|".join("File:" + n for n in names[i:i+40]),
             iiextmetadatafilter="LicenseShortName|Artist|Credit|DateTimeOriginal|ImageDescription|UsageTerms", format="json", formatversion="2")
    time.sleep(0.5)
    j = json.loads(urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(p), headers={"User-Agent": UA}), timeout=60).read())
    for pg in j["query"]["pages"]:
        ii = (pg.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {})
        out[pg["title"][5:]] = {"missing": "missing" in pg, "w": ii.get("width"), "h": ii.get("height"), "dur": round(ii.get("duration") or 0),
            **{k: strip(m.get(k, {}).get("value"))[:200] for k in ("LicenseShortName", "Artist", "Credit", "DateTimeOriginal", "ImageDescription")}}
os.makedirs("out", exist_ok=True)
json.dump(out, open("out/info.json", "w"), indent=1, ensure_ascii=False)
print(len(out))
