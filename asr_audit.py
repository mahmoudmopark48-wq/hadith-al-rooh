#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الفحص الأخير للحلقات التي لم تُكتشف لغتها: تحليل الصوت الفعلي
- سحب أول ~60 ثانية من المسار الأصلي
- تحويلها إلى WAV عبر ffmpeg
- التعرّف على الكلام بالعربية والإنجليزية ومقارنة النتيجتين"""
import re, io, json, time, ssl, os, subprocess, tempfile, urllib.request
import speech_recognition as sr
import imageio_ffmpeg

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
CTX = ssl._create_unverified_context()
HOST = "https://yt.chocolatemoo53.com"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# الحلقات التي لغتها غير معروفة (بدون ترجمات وبدون وسم لغة)
targets = [
    ("ep004", "0_nashiv_j8"), ("ep005", "uvtTgQhgN0o"), ("ep010", "uycDSbAIWYU"),
    ("ep011", "MIf0m5OA6Y4"), ("ep012", "kMLO9G9oygQ"), ("ep014", "-sQcI2PPfkA"),
    ("ep015", "9ojfnNbr6u0"), ("ep016", "nv_fBXt7xi0"), ("ep017", "TZqy_k1-dqA"),
    ("ep018", "2bCGH2IoSvs"), ("ep019", "p20HXEHEtDk"), ("ep020", "eY3qFQ7aBTI"),
    ("ep022", "5EGfHHqoKJE"), ("ep025", "muysasn7dvg"), ("ep036", "6uusyeFxjAw"),
    ("ep040", "G0XPN4yT2J4"), ("ep041", "R_YyglaGBvE"), ("ep042", "44xvxPWZxxA"),
    ("ep043", "3cILQbbwxlw"), ("ep063", "5JkOzGOssE8"), ("ep065", "4GrKL5PawOg"),
    ("ep068", "QpmOi_UPmic"), ("ep070", "d2zKNy6nUMU"), ("ep072", "GI1bULRH90U"),
    ("ep074", "B_4mIEGYlNs"), ("ep075", "Rt43nesAlG0"), ("ep125", "dbk5WFEgryk"),
    ("ep128", "mYc7InfSxYs"), ("ep132", "4sesyJGDnME"), ("ep134", "MXpNAIrq-74"),
    ("ep284", "J0PPqKt6Lpg"), ("ep406", "45guEl7HTjo"),
]


def api(vid, tries=4):
    for a in range(tries):
        try:
            req = urllib.request.Request(HOST + "/api/v1/videos/" + vid + "?fields=adaptiveFormats",
                                         headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            time.sleep(2 + a * 2)
    return None


def get_audio_url(vid):
    j = api(vid)
    if not j:
        return None
    fmts = [f for f in (j.get("adaptiveFormats") or [])
            if str(f.get("type", "")).startswith("audio/") and f.get("url")]
    orig = [f for f in fmts if "dubbed-auto" not in f["url"]] or fmts
    mp4 = [f for f in orig if "mp4" in str(f.get("type", ""))] or orig
    return mp4[0]["url"] if mp4 else None


def download(url, path, nbytes=900000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-%d" % (nbytes - 1)})
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        data = r.read()
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def to_wav(src, dst):
    subprocess.run([FFMPEG, "-y", "-t", "60", "-i", src, "-ar", "16000", "-ac", "1", dst],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    return os.path.exists(dst)


rec = sr.Recognizer()
results = []
for i, (eid, vid) in enumerate(targets, 1):
    row = {"id": eid, "yt": vid, "lang": "?", "ar": "", "en": ""}
    try:
        url = get_audio_url(vid)
        if not url:
            row["lang"] = "no_url"
            print("[%d/%d] %s — تعذّر الرابط" % (i, len(targets), eid), flush=True)
            results.append(row)
            continue
        tmp = tempfile.mktemp(suffix=".mp4")
        wav = tmp + ".wav"
        download(url, tmp)
        if to_wav(tmp, wav):
            with sr.AudioFile(wav) as s:
                audio = rec.record(s)
            for key, lang in (("ar", "ar-EG"), ("en", "en-US")):
                try:
                    row[key] = rec.recognize_google(audio, language=lang)
                except Exception:
                    row[key] = ""
            na, ne = len(row["ar"]), len(row["en"])
            row["lang"] = "ar" if na >= 30 and na >= ne else ("en" if ne >= 30 and ne > na else "unclear")
        else:
            row["lang"] = "ffmpeg_fail"
        for p in (tmp, wav):
            try:
                os.remove(p)
            except Exception:
                pass
    except Exception as e:
        row["lang"] = "err:" + str(e)[:40]
    results.append(row)
    print("[%d/%d] %s -> %s (ar=%d en=%d) %s" % (
        i, len(targets), eid, row["lang"], len(row["ar"]), len(row["en"]),
        (row["ar"] or row["en"])[:60]), flush=True)
    time.sleep(1)

with io.open("asr_report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)

from collections import Counter
print("\nالنتيجة:", dict(Counter(r["lang"] for r in results)))
eng = [r for r in results if r["lang"] == "en"]
print("إنجليزية:", [r["id"] for r in eng])
unclear = [r for r in results if r["lang"] not in ("ar", "en")]
print("غير واضح:", [(r["id"], r["lang"]) for r in unclear])
