#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تشخيص: ما وسم اللغة في روابط الحلقات غير المعروفة + إعادة محاولة الخطأ 500"""
import re, io, json, time, ssl, urllib.request, urllib.parse

UA = "Mozilla/5.0"
CTX = ssl._create_unverified_context()
HOST = "https://yt.chocolatemoo53.com"

CASES = [("ep004", "0_nashiv_j8"), ("ep010", "uycDSbAIWYU"), ("ep012", "kMLO9G9oygQ"),
         ("ep002", "8mmkl7pfZFo"), ("ep005", "uvtTgQhgN0o"), ("ep008", "2OhUSh53XtA")]


def fetch(vid, tries=4):
    for a in range(tries):
        try:
            req = urllib.request.Request(HOST + "/api/v1/videos/" + vid + "?fields=adaptiveFormats",
                                         headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            last = e
            time.sleep(2 + a * 2)
    print("   فشل:", str(last)[:60])
    return None


for eid, vid in CASES:
    print("==", eid, vid)
    j = fetch(vid)
    if not j:
        continue
    fmts = [f for f in (j.get("adaptiveFormats") or [])
            if str(f.get("type", "")).startswith("audio/") and f.get("url")]
    orig = [f for f in fmts if "dubbed-auto" not in f["url"]]
    dubs = [f for f in fmts if "dubbed-auto" in f["url"]]
    print("   صوت:", len(fmts), "| أصل:", len(orig), "| مترجم:", len(dubs))
    if orig:
        u = orig[0]["url"]
        m = re.search(r"xtags=([^&]*)", u)
        print("   xtags:", urllib.parse.unquote(m.group(1)) if m else "(لا يوجد xtags)")
    time.sleep(1)
