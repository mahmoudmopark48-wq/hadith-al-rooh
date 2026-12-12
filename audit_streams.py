#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص لغة المسار الأصلي للحلقات التي لم تُكتشف لغتها عبر الترجمات (30)
+ عيّنة تحقق من حلقات مصنّفة عربية"""
import re, io, json, time, ssl, urllib.request, urllib.error

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
HOST = "https://yt.chocolatemoo53.com"
CTX = ssl._create_unverified_context()  # شهادة الخادم غير موثقة عند Python

# الحلقات التي بلا ترجمات (لغتها غير معروفة)
lang_rep = json.load(io.open("lang_report.json", encoding="utf-8"))
unknown_nos = [r["no"] for r in lang_rep if r["status"] == "no_transcripts"]
known_ar = [r["no"] for r in lang_rep if r["status"] == "ok" and r.get("ar", 0) >= r.get("en", 0)][:15]
targets = sorted(set(unknown_nos + known_ar))
print("فحص", len(targets), "حلقة (", len(unknown_nos), "غير معروفة +", len(known_ar), "تحقق )", flush=True)

src = io.open("episodes.js", encoding="utf-8").read()
rows = re.findall(r'id:"(ep\d+)",\s*no:(\d+)[\s\S]{0,300}?yt:"([^"]*)"', src)
by_no = {int(no): (eid, vid) for eid, no, vid in rows}


def probe(vid):
    url = HOST + "/api/v1/videos/" + vid + "?fields=adaptiveFormats"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
                j = json.loads(r.read().decode("utf-8", "replace"))
            fmts = [f for f in (j.get("adaptiveFormats") or [])
                    if str(f.get("type", "")).startswith("audio/") and f.get("url")]
            orig = [f for f in fmts if "dubbed-auto" not in f["url"]]
            if not orig:
                return "dub_only"
            m = re.search(r"acont%3Doriginal%3Alang%3D([A-Za-z-]+)", orig[0]["url"])
            if not m:
                m = re.search(r"lang(?:%3D|=)([A-Za-z-]{2})", orig[0]["url"])
            return m.group(1) if m else "unknown"
        except Exception as e:
            last = str(e)[:50]
            time.sleep(1 + attempt)
    return "ERR:" + (last if 'last' in dir() else "?")


results = []
t0 = time.time()
for i, no in enumerate(targets, 1):
    if no not in by_no:
        continue
    eid, vid = by_no[no]
    lang = probe(vid)
    results.append({"id": eid, "no": no, "yt": vid, "lang": lang})
    print("  %-7s %-6s %s" % (eid, lang, ""), flush=True)
    time.sleep(0.2)

with io.open("stream_lang_report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)

from collections import Counter
print("النتيجة:", dict(Counter(r["lang"] for r in results)), "(%.0fs)" % (time.time() - t0))
bad = [r for r in results if r["lang"] != "ar"]
print("غير عربي:", len(bad))
for r in bad:
    print("  ", r["id"], r["yt"], r["lang"])
