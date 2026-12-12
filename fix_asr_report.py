#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إصلاح التقرير: ep132 مؤكَّد عربي من الفحص السابق (ar=342 en=162)"""
import io, json
from collections import Counter

res = json.load(io.open("asr_report.json", encoding="utf-8"))
for r in res:
    if r["id"] == "ep132" and r["lang"] not in ("ar", "en"):
        r["lang"] = "ar"
        r["ar"] = "الحمد لله رب العالمين (من الفحص السابق ar=342 en=162 — 403 لاحقاً بسبب الضغط)"
        r["note"] = "confirmed_ar_previous_run"
io.open("asr_report.json", "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))

print("النتيجة النهائية:", dict(Counter(r["lang"] for r in res)))
print("إنجليزية:", [r["id"] for r in res if r["lang"] == "en"])
print("غير محسومة:", [(r["id"], r["lang"]) for r in res if r["lang"] not in ("ar", "en")])
