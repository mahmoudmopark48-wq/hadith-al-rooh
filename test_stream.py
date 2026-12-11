#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص: هل توجد روابط صوت مباشرة في صفحة الفيديو؟"""
import json, re, urllib.request

VID = "nVG4fgGYp1Y"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

req = urllib.request.Request("https://www.youtube.com/watch?v=" + VID,
                             headers={"User-Agent": UA, "Accept-Language": "ar,en"})
html = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")

m = re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\})\s*;", html)
if not m:
    m = re.search(r"var\s+ytInitialPlayerResponse\s*=\s*(\{.+?\});", html)
if not m:
    print("لم يُعثر على ytInitialPlayerResponse")
    raise SystemExit

j = json.loads(m.group(1))
st = (j.get("playabilityStatus") or {})
print("status:", st.get("status"), "| reason:", st.get("reason", ""))
sd = j.get("streamingData") or {}
fmts = (sd.get("formats") or []) + (sd.get("adaptiveFormats") or [])
audio = [f for f in fmts if str(f.get("mimeType", "")).startswith("audio/")]
print("صيغ صوتية:", len(audio))
for f in audio:
    print("  -", f.get("mimeType"), f.get("audioQuality"),
          "| url مباشر:" , bool(f.get("url")), "| cipher:", bool(f.get("signatureCipher")))
# هل هناك إعلانات مسجّلة؟
print("إعلانات (adPlacements):", bool(j.get("adPlacements")), "| breaks:", bool(j.get("adBreaks")))
