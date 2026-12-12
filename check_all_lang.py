#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص شامل: لغة عنوان كل فيديو على يوتيوب (oEmbed) لجميع الحلقات"""
import json, re, io, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
src = io.open("episodes.js", encoding="utf-8").read()
rows = re.findall(r'no:\s*(\d+),[\s\S]{0,200}?title:\s*"([^"]*)"[\s\S]{0,200}?dur:\s*"([^"]*)",\s*yt:\s*"([^"]*)"', src)
print("حلقات:", len(rows))

AR = re.compile(u"[\u0600-\u06FF]")


def probe(row):
    no, title, dur, vid = row
    url = ("https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=%s&format=json" % vid)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.loads(r.read().decode("utf-8"))
        real = j.get("title", "")
        return (int(no), vid, title, real, AR.search(real) is not None, None)
    except Exception as e:
        return (int(no), vid, title, "", None, str(e)[:50])


with ThreadPoolExecutor(max_workers=24) as ex:
    results = list(ex.map(probe, rows))

ok = [r for r in results if r[4] is not None]
en = [r for r in results if r[4] is False]
fail = [r for r in results if r[4] is None]
print("ناجحة:", len(ok), "| إنجليزية:", len(en), "| فاشلة:", len(fail))
for r in en[:30]:
    print(" EN ep%d yt=%s" % (r[0], r[1]))
    print("     app :", r[2][:70])
    print("     real:", r[3][:70])
for r in fail[:10]:
    print(" FAIL ep%d %s %s" % (r[0], r[1], r[5]))

# حفظ النتائج للمراجعة
with io.open("video_lang_report.txt", "w", encoding="utf-8") as f:
    for r in sorted(results):
        f.write("%d\t%s\t%s\t%s\n" % (r[0], r[1], "AR" if r[4] else ("EN" if r[4] is False else "??"), r[3]))
