#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص سريع لحالة خوادم Invidious من بايثون"""
import time, urllib.request, json

UA = "Mozilla/5.0"
for h in ["https://yt.chocolatemoo53.com", "https://invidious.f5.si"]:
    url = h + "/api/v1/videos/nVG4fgGYp1Y?fields=adaptiveFormats"
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode("utf-8", "replace")
        dt = time.time() - t0
        try:
            j = json.loads(raw)
            n = len(j.get("adaptiveFormats") or [])
            print("%-35s %s %.1fs formats=%d" % (h, r.status, dt, n))
        except Exception:
            print("%-35s %s %.1fs non-json: %s" % (h, r.status, dt, raw[:60]))
    except Exception as e:
        print("%-35s خطأ %.1fs: %s" % (h, time.time() - t0, str(e)[:70]))
