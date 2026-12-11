# -*- coding: utf-8 -*-
"""فحص episodes.js بالتحليل الصحيح (JSON)"""
import json, re, collections

s = open("episodes.js", encoding="utf-8").read()
eps = []
for line in s.splitlines():
    line = line.strip().rstrip(",")
    if not line.startswith("{ id:"):
        continue
    def f(name):
        mm = re.search(r'\b%s:"((?:[^"\\]|\\.)*)"' % name, line)
        return json.loads('"%s"' % mm.group(1)) if mm else ""
    eps.append({"id": f("id"), "title": f("title"), "scholar": f("scholar")})
print("إجمالي:", len(eps))

empty_t = [e for e in eps if len(e["title"].strip()) < 3]
print("عنوان فارع/ضعيف جداً:", len(empty_t))
for e in empty_t:
    print("  -", e["id"], repr(e["title"]), "|", e["scholar"])

no_sch = sum(1 for e in eps if not e["scholar"])
print("بدون خطيب:", no_sch)

# تكرار: نفس العنوان + نفس الخطيب
keys = [(e["title"].strip(), e["scholar"].strip()) for e in eps]
dup = [k for k, n in collections.Counter(keys).items() if n > 1]
print("تكرار (عنوان+خطيب):", len(dup))
for k in dup:
    print("  -", k)

# عناوين تبدأ برموز غريبة
bad = [e for e in eps if re.match(r'^[\\|/#"\']', e["title"].strip())]
print("عناوين تبدأ برمز غريب:", len(bad))
for e in bad[:20]:
    print("  -", e["id"], repr(e["title"]))

# بدون خطيب وبدون عنوان دال
weak = [e for e in eps if not e["scholar"] and len(e["title"]) < 6]
print("ضعيفة جداً (بلا خطيب وعنوان قصير):", len(weak))
for e in weak[:20]:
    print("  -", e["id"], repr(e["title"]))
