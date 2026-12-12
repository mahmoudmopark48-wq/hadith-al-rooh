#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص: هل معرّفات الحلقات تشير لفيديوهات يوتيوب الصحيحة؟"""
import json, re, urllib.request, io

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

# نأخذ عيّنة من الحلقات من episodes.js
src = io.open("episodes.js", encoding="utf-8").read()
rows = re.findall(r'no:\s*(\d+),[\s\S]{0,200}?title:\s*"([^"]*)"[\s\S]{0,200}?dur:\s*"([^"]*)",\s*yt:\s*"([^"]*)"', src)
print("found", len(rows))

sample = [rows[0], rows[1], rows[2], rows[3], rows[100], rows[300], rows[500], rows[690]]
for no, title, dur, vid in sample:
    url = "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=%s&format=json" % vid
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.loads(r.read().decode("utf-8"))
        real = j.get("title", "?")
        author = j.get("author_name", "?")
        ar = any("\u0600" <= c <= "\u06FF" for c in real)
        print("ep%-4s yt=%-14s dur=%-6s | %s" % (no, vid, dur, "عربي" if ar else "!!! إنجليزي"))
        print("      app :", title[:70])
        print("      real:", real[:70], "|", author[:40])
    except Exception as e:
        print("ep%-4s yt=%-14s خطأ: %s" % (no, vid, e))
