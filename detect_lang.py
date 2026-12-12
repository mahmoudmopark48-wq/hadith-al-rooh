#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص لغة الصوت لجميع الحلقات:
- يوتيوب ينشئ ترجمة تلقائية بلغة الكلام المكتشفة (ar = عربي، en = إنجليزي)
- نجلب نص الترجمة ونقيس نسبة الحروف العربية مقابل الإنجليزية
"""
import re, io, json, time, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled, NoTranscriptFound, VideoUnavailable, CouldNotRetrieveTranscript,
)

src = io.open("episodes.js", encoding="utf-8").read()
rows = re.findall(r'no:\s*(\d+),[\s\S]{0,200}?title:\s*"([^"]*)"[\s\S]{0,200}?dur:\s*"([^"]*)",\s*yt:\s*"([^"]*)"', src)
print("حلقات:", len(rows), flush=True)

api = YouTubeTranscriptApi()


def analyze(row):
    no, title, dur, vid = row
    no = int(no)
    try:
        tl = api.list(vid)
    except (TranscriptsDisabled, NoTranscriptFound):
        return {"no": no, "vid": vid, "title": title, "status": "no_transcripts", "ar": 0, "en": 0, "lang": ""}
    except (VideoUnavailable, CouldNotRetrieveTranscript):
        return {"no": no, "vid": vid, "title": title, "status": "unavailable", "ar": 0, "en": 0, "lang": ""}
    except Exception as e:
        return {"no": no, "vid": vid, "title": title, "status": "err:" + str(e)[:40], "ar": 0, "en": 0, "lang": ""}

    langs = list((tl._manually_created_transcripts or {}).keys())
    langs += list((tl._generated_transcripts or {}).keys())
    if not langs:
        return {"no": no, "vid": vid, "title": title, "status": "empty", "ar": 0, "en": 0, "lang": ""}

    # نجلب نص أول ترجمة متاحة (نفضّل العربية)
    text = ""
    used = ""
    for pref in ["ar", "en"]:
        if pref in langs:
            try:
                tr = tl.find_transcript([pref])
                text = " ".join(s.text for s in tr.fetch())
                used = pref
                break
            except Exception:
                pass
    if not text:
        try:
            tr = tl.find_transcript(langs[:1])
            text = " ".join(s.text for s in tr.fetch())
            used = tr.language_code
        except Exception:
            pass
    ar = len(re.findall(u"[\u0600-\u06FF]", text))
    en = len(re.findall(r"[A-Za-z]", text))
    return {"no": no, "vid": vid, "title": title, "status": "ok", "ar": ar, "en": en,
            "lang": ",".join(langs), "used": used, "len": len(text)}


results = []
t0 = time.time()
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(analyze, r): r for r in rows}
    done = 0
    for f in as_completed(futs):
        results.append(f.result())
        done += 1
        if done % 50 == 0:
            print("  ...", done, "/", len(rows), "(%.0fs)" % (time.time() - t0), flush=True)

results.sort(key=lambda r: r["no"])
with io.open("lang_report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)

# التصنيف
def cls(r):
    if r["status"] != "ok":
        return r["status"]
    total = r["ar"] + r["en"]
    if total < 30:
        return "too_short"
    if r["ar"] >= r["en"]:
        return "arabic"
    return "english"

from collections import Counter
c = Counter(cls(r) for r in results)
print("النتيجة:", dict(c), flush=True)
eng = [r for r in results if cls(r) == "english"]
print("إنجليزية:", len(eng))
for r in eng[:40]:
    print("  EN ep%d yt=%s ar=%d en=%d | %s" % (r["no"], r["vid"], r["ar"], r["en"], r["title"][:55]))
