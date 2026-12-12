#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إعادة فحص الحلقات الست التي تعثّر جلبها (ضغط مؤقت على الخادم)"""
import re, io, json, time, ssl, os, subprocess, tempfile, urllib.request
import speech_recognition as sr
import imageio_ffmpeg

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
CTX = ssl._create_unverified_context()
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

HOSTS = ["https://yt.chocolatemoo53.com", "https://invidious.f5.si"]

targets = [("ep010", "uycDSbAIWYU"), ("ep041", "R_YyglaGBvE"), ("ep128", "dbk5WFEgryk"),
           ("ep063", "5JkOzGOssE8"), ("ep132", "4sesyJGDnME"), ("ep284", "J0PPqKt6Lpg")]


def api(vid):
    last = None
    for h in HOSTS:
        for a in range(3):
            try:
                req = urllib.request.Request(h + "/api/v1/videos/" + vid + "?fields=adaptiveFormats",
                                             headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
                    return json.loads(r.read().decode("utf-8", "replace"))
            except Exception as e:
                last = e
                time.sleep(4 + a * 4)
    print("   api فشل:", str(last)[:60])
    return None


def get_url(vid):
    j = api(vid)
    if not j:
        return None
    fmts = [f for f in (j.get("adaptiveFormats") or [])
            if str(f.get("type", "")).startswith("audio/") and f.get("url")]
    orig = [f for f in fmts if "dubbed-auto" not in f["url"]] or fmts
    mp4 = [f for f in orig if "mp4" in str(f.get("type", ""))] or orig
    return mp4[0]["url"] if mp4 else None


rec = sr.Recognizer()
results = []
for eid, vid in targets:
    row = {"id": eid, "yt": vid, "lang": "?", "ar": "", "en": ""}
    url = get_url(vid)
    if not url:
        row["lang"] = "no_url"
        print(eid, "-> تعذّر الرابط", flush=True)
        results.append(row)
        continue
    try:
        tmp = tempfile.mktemp(suffix=".mp4")
        wav = tmp + ".wav"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-899999"})
        with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
            data = r.read()
        open(tmp, "wb").write(data)
        subprocess.run([FFMPEG, "-y", "-t", "60", "-i", tmp, "-ar", "16000", "-ac", "1", wav],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        if os.path.exists(wav):
            with sr.AudioFile(wav) as s:
                audio = rec.record(s)
            for key, lang in (("ar", "ar-EG"), ("en", "en-US")):
                try:
                    row[key] = rec.recognize_google(audio, language=lang)
                except Exception:
                    row[key] = ""
            na, ne = len(row["ar"]), len(row["en"])
            row["lang"] = "ar" if na >= 30 and na >= ne else ("en" if ne >= 30 and ne > na else "unclear")
        for p in (tmp, wav):
            try:
                os.remove(p)
            except Exception:
                pass
    except Exception as e:
        row["lang"] = "err:" + str(e)[:40]
    results.append(row)
    print("%s -> %s (ar=%d en=%d) %s" % (eid, row["lang"], len(row["ar"]), len(row["en"]),
                                         (row["ar"] or row["en"])[:55]), flush=True)
    time.sleep(4)

# دمج مع التقرير السابق
try:
    old = json.load(io.open("asr_report.json", encoding="utf-8"))
except Exception:
    old = []
merged = {r["id"]: r for r in old}
for r in results:
    merged[r["id"]] = r
final = sorted(merged.values(), key=lambda r: r["id"])
io.open("asr_report.json", "w", encoding="utf-8").write(json.dumps(final, ensure_ascii=False, indent=1))

from collections import Counter
print("\nالإجمالي المُدمج:", dict(Counter(r["lang"] for r in final)))
print("إنجليزية:", [r["id"] for r in final if r["lang"] == "en"])
print("متبقية غير محسومة:", [(r["id"], r["lang"]) for r in final if r["lang"] not in ("ar", "en")])
