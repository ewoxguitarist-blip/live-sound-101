"""Download free-license photos for each query in photos/queries.txt.
Source 1: Unsplash (Unsplash License: free commercial use, no attribution required). Premium/Plus photos are skipped.
Source 2: Openverse, filtered to CC0 and public-domain only.
Writes photos/<source>/<query-slug>/<id>.jpg and photos/manifest.json with credits and source links."""
import json, os, re, time, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (live-sound-101 photo fetch)", "Accept": "application/json"}
PER_QUERY = 8
os.makedirs("photos", exist_ok=True)
man_path = "photos/manifest.json"
manifest = json.load(open(man_path)) if os.path.exists(man_path) else []
have = {m["file"] for m in manifest}
log = []

def get(url, headers=UA, timeout=30):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

for q in [l.strip() for l in open("photos/queries.txt") if l.strip()]:
    got = 0
    try:
        data = json.loads(get("https://unsplash.com/napi/search/photos?" + urllib.parse.urlencode({"query": q, "per_page": 20})))
        for p in data.get("results", []):
            if got >= PER_QUERY: break
            if p.get("premium") or p.get("plus"): continue
            raw = (p.get("urls") or {}).get("raw")
            if not raw: continue
            f = f"photos/unsplash/{slug(q)}/{p['id']}.jpg"
            if f in have: got += 1; continue
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, "wb").write(get(raw + ("&" if "?" in raw else "?") + "w=2000&q=80&fm=jpg&fit=max", headers={"User-Agent": UA["User-Agent"]}))
            manifest.append({"file": f, "query": q, "source": "Unsplash", "license": "Unsplash License",
                             "id": p["id"], "alt": p.get("alt_description") or p.get("description"),
                             "photographer": (p.get("user") or {}).get("name"),
                             "page": (p.get("links") or {}).get("html")})
            got += 1; time.sleep(0.3)
        log.append(f"unsplash ok: {q}: {got}")
    except Exception as e:
        log.append(f"unsplash FAIL: {q}: {e!r}")
    if got >= 4: continue
    try:
        data = json.loads(get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,pdm", "page_size": 20, "mature": "false"})))
        for p in data.get("results", []):
            if got >= PER_QUERY: break
            url = p.get("url")
            if not url: continue
            f = f"photos/openverse/{slug(q)}/{p['id']}.jpg"
            if f in have: got += 1; continue
            try:
                b = get(url, headers={"User-Agent": UA["User-Agent"]})
            except Exception as e:
                log.append(f"openverse dl fail {url}: {e!r}"); continue
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, "wb").write(b)
            manifest.append({"file": f, "query": q, "source": "Openverse/" + str(p.get("source")), "license": p.get("license"),
                             "id": p["id"], "alt": p.get("title"), "photographer": p.get("creator"), "page": p.get("foreign_landing_url")})
            got += 1; time.sleep(0.3)
        log.append(f"openverse ok: {q}: total {got}")
    except Exception as e:
        log.append(f"openverse FAIL: {q}: {e!r}")

json.dump(manifest, open(man_path, "w"), indent=1)
open("photos/fetch_log.txt", "w").write("\n".join(log) + "\n")
print("\n".join(log))
