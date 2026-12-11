#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
جمع حلقات برنامج «حديث الروح» من قوائم البث الرسمية على يوتيوب
(تسجيلات ماسبيرو الدينية + الفضائية المصرية) وبناء episodes.js
"""
import json, re, sys, urllib.request, os, collections

BASE = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

PLAYLISTS = [
    "PLm6PulIgiwhNZRLHJnO0H-ZmGhs7buDBc",  # حديث الروح | برامج تراثية (ماسبيرو)
    "PLjGiFOt3_ty6vD84O02xQHJS12kaOoX0J",  # برنامج حديث الروح
    "PLpNUqx6P8838ASTosSKyhG8jGxaBhqhC5",  # حديث الروح | حلقات كاملة (الفضائية المصرية)
]

# علماء معروفون في البرنامج (للتعرف على اسم الخطيب من العنوان)
KNOWN = [
    "محمد سيد طنطاوي", "محمد السيد طنطاوي", "أحمد عمر هاشم",
    "عبدالله عبد الشكور", "عبد الله عبد الشكور", "عبد الودود شلبي",
    "عبد الله شحاتة", "عبدالله شحاتة", "عبد الله شحاته", "عبدالله شحاته",
    "الأحمدي أبو النور", "محمد عبد الواحد أحمد", "محمد عبدالواحد احمد",
    "إبراهيم الدسوقي", "محمد متولي الشعراوي",
    "عبد الصبور مرزوق", "محمد الطيب النجار", "أحمد شلبي",
    "محمد محمود عبد القادر", "محمد كمال جعفر", "محمد سيد أحمد المسير",
    "عبد الرحيم صدقي", "محمد حامد عبد الوهاب", "محمد الغزالي",
    "أحمد نبوى", "أحمد نبوی", "ربيع جمعة الغفير", "رمضان عبدالله الصاوى",
    "رمضان عبدالله الصاوي", "سلامة داود", "سلامة داوود", "محمد عبد المالك",
    "محمد عبدالمالك", "إبراهيم المرشدى", "إبراهيم المرشدي", "محمود الهوارى",
    "محمود الهواري", "أسامة فخرى الجندى", "أسامة فخري الجندى", "محمد الجندي",
    "محمد الجندى", "حازم داوود", "صلاح ناجي", "محمد أبو هاشم",
    "محمد فيصل", "رمضان عبد الرازق", "محمود شلبى", "محمود شلبي",
    "ياسر مغاورى", "هشام ربيع", "عصام الروبى", "عصام الروبي",
    "علي جمعه", "علي جمعة", "أسامة الأزهري", "مؤمن الخليجى",
    "محمد رجب خليفة", "محمد رجب خليفه", "ربيع فرج", "محمد الدومي",
    "محمد الدومى", "عويضة عثمان", "أحمد داود", "أحمد العوضى",
    "يسرى عزام", "أسامة الجندى", "رمضان الصاوى", "رمضان الصاوي",
    "ربيع الغفير", "محمد الهوارى", "محمد عبد الملك", "حازم جلال",
    "على الله الجمال", "السيد عبد القادر", "محمد الأدهم", "رمضان الصاوي",
    "محمد الجندى", "محمد أبو هاشم", "أسامة فخرى", "صلاح ناجى",
    "محمود شلبى", "رمضان عبد الرازق", "عبد الرحمن الشهري",
]
KNOWN = sorted(set(KNOWN), key=len, reverse=True)

# أسماء مختصرة شائعة في العناوين -> الاسم الكامل
ALIASES = [
    ("الشعراوي", "محمد متولي الشعراوي"),
    ("شعراوي", "محمد متولي الشعراوي"),
    ("الطنطاوي", "محمد سيد طنطاوي"),
    ("طنطاوي", "محمد سيد طنطاوي"),
    ("شحاته", "عبد الله شحاتة"),
    ("شحاتة", "عبد الله شحاتة"),
]

# عناوين وصفية معروفة للحلقات القديمة (من البحث الموثق)
KNOWN_DESC = {
    "XpKZJP--wJs": "برنامج ديني يتناول مكانة العلم والعلماء في الإسلام، وحقوق العلماء وآداب طلب العلم.",
    "aexnZG_35g8": "وقفة مع آيات القرآن الكريم والأحاديث النبوية في فضل العلم وأهله.",
    "9RUPwHBZiCA": "حديث عن الصدق في القول والعمل وأثره في حياة الفرد والمجتمع.",
    "cpKjIducbZg": "آداب شكر النعم وأثرها في قراءة يومي الفرد واتساع الرزق والقلب.",
    "0_nashiv_j8": "تدبر آيات الله في آفاق الأرض والكون، والسفر ببصيرة لا ببصر.",
    "V-TFkWpX1wU": "وقفة قرآنية مع فضل الإنسان وما يترتب عليه من مسؤولية.",
    "uvtTgQhgN0o": "آداب الذكرى السنوية للمولد النبوي الشريف وما يليق بها.",
    "6uusyeFxjAw": "برنامج ديني يتناول مكانة مصر ودورها في تاريخ الإسلام والحضارة.",
    "Ts8ifuyHgZo": "وصف الرسالة الإسلامية السمحاء في العقيدة والعبادة والمعاملات.",
    "EEcVIbf66Ls": "كيف يتعامل المسلمون مع الاختلاف في الآراء دون خلاف وتجريح.",
    "G0XPN4yT2J4": "تحليل لأسباب اختلاف الفقهاء ومشروعية خلافهم وأثره على الأمة.",
    "3cILQbbwxlw": "منهج القرآن في الدعوة إلى الله: الحكمة والموعظة الحسنة والمجادلة بالتي هي أحسن.",
    "CD3E6ceq4os": "وقفة مع النعيم الذي يُسأل عنه الإنسان في الآخرة، وأثره في الدنيا.",
    "moPBkiWM7EY": "علاقة العلم بالإيمان، وما يقرؤه المؤمن في آيات الكون.",
    "JVNmDS1MU7o": "معنى العبادة في الإسلام وروحها وأقسامها (الجزء الأول).",
    "IJWvgSPsBPk": "تكملة الحديث عن العبادة وأثرها في تهذيب النفس (الجزء الثاني).",
    "DsPz9zF0awI": "رحلة الإسلام في الفلبين وانتشاره ودور الدعوة فيه.",
    "qLD3xN4D4oM": "أساليب الدعوة إلى الإسلام عبر التاريخ ومنهجها المعاصر.",
    "9o6kd_lv1RE": "الرحمة صفة الله وصفة رسوله ﷺ وآدابها بين الناس.",
}

# عناوين العرض للعلماء الرئيسيين
DISPLAY = {
    "محمد سيد طنطاوي": "أ.د. محمد سيد طنطاوي",
    "محمد السيد طنطاوي": "أ.د. محمد سيد طنطاوي",
    "أحمد عمر هاشم": "أ.د. أحمد عمر هاشم",
    "عبد الله شحاتة": "د. عبد الله شحاتة",
    "عبدالله شحاتة": "د. عبد الله شحاتة",
    "الأحمدي أبو النور": "أ.د. الأحمدي أبو النور",
    "عبد الودود شلبي": "أ.د. عبد الودود شلبي",
    "عبدالله عبد الشكور": "أ.د. عبدالله عبد الشكور",
    "عبد الله عبد الشكور": "أ.د. عبدالله عبد الشكور",
    "محمد متولي الشعراوي": "الشيخ محمد متولي الشعراوي",
}


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode("utf-8", "replace")


def http_post(url, payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode("utf-8", "replace")


def raw_json_after(html, marker):
    i = html.find(marker)
    if i < 0:
        return None
    i += len(marker)
    try:
        obj, _ = json.JSONDecoder().raw_decode(html[i:])
        return obj
    except Exception as e:
        print("  ! فشل تحليل JSON:", e, file=sys.stderr)
        return None


def collect_lockups(node, out):
    if isinstance(node, dict):
        lm = node.get("lockupViewModel")
        if isinstance(lm, dict):
            out.append(lm)
        for v in node.values():
            collect_lockups(v, out)
    elif isinstance(node, list):
        for v in node:
            collect_lockups(v, out)


def find_continuation(node):
    if isinstance(node, dict):
        cc = node.get("continuationCommand")
        if isinstance(cc, dict) and cc.get("token"):
            return cc["token"]
        for v in node.values():
            r = find_continuation(v)
            if r:
                return r
    elif isinstance(node, list):
        for v in node:
            r = find_continuation(v)
            if r:
                return r
    return None


DUR_RE = re.compile(r'"text":\s*"(\d{1,2}:\d{2}(?::\d{2})?)"')
AR_DUR_RE = re.compile(r'(\d+)\s*دقيقة(?:ات)?\s*و\s*(\d+)\s*ثانية')


def extract_lm(lm):
    blob = json.dumps(lm, ensure_ascii=False)
    m = re.search(r'i\.ytimg\.com/vi/([\w-]{11})/', blob)
    vid = m.group(1) if m else None
    dur = None
    m = DUR_RE.search(blob)
    if m:
        dur = m.group(1)
    else:
        m = AR_DUR_RE.search(blob)
        if m:
            dur = "%d:%02d" % (int(m.group(1)), int(m.group(2)))
    title = None
    try:
        title = lm["metadata"]["lockupMetadataViewModel"]["title"]["content"]
    except Exception:
        m = re.search(r'"title":\s*\{\s*"content":\s*"([^"]{3,400})"', blob)
        if m:
            title = m.group(1)
    return vid, title, dur


def fetch_playlist(pid):
    print("* قائمة:", pid)
    html = http_get("https://www.youtube.com/playlist?list=" + pid)
    items = []
    data = raw_json_after(html, "var ytInitialData = ")
    if data:
        lms = []
        collect_lockups(data, lms)
        for lm in lms:
            items.append(extract_lm(lm))
    print("  الصفحة الأولى:", len(items))

    mk = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
    mv = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', html)
    mt = re.search(r'"continuationCommand":\{"token":"([^"]+)"', html)
    if mk and mv and mt:
        key, ver, token = mk.group(1), mv.group(1), mt.group(1)
        page = 0
        while token and page < 30:
            resp = http_post(
                "https://www.youtube.com/youtubei/v1/browse?key=" + key,
                {"context": {"client": {"clientName": "WEB", "clientVersion": ver,
                                        "hl": "ar", "gl": "EG"}},
                 "continuation": token})
            try:
                j = json.loads(resp)
            except Exception:
                break
            lms = []
            collect_lockups(j, lms)
            for lm in lms:
                items.append(extract_lm(lm))
            token = find_continuation(j)
            page += 1
        print("  صفحات إضافية:", page, "-> الإجمالي:", len(items))
    return items


def clean(s):
    if not s:
        return ""
    s = s.replace('\\"', '"').replace("\\/", "/").replace("⁄", " ")
    s = s.replace("˖", ".").replace("﻿", "").replace("‏", "").replace("‎", "")
    s = s.replace('"', "").replace("\\", "").replace("«", "").replace("»", "")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.strip("|:،-–— ")
    return s


PREFIX_RE = re.compile(r"^(?:برنامج\s+)?حديث\s+الروح\s*[|\-–:]?\s*", re.I)
SCH_PREFIX_RE = re.compile(r"^(?:أ\.?\s*د|الشيخ|الدكتور|دكتور|د)\s*\.?\s*")


def strip_sch_prefix(s):
    s = SCH_PREFIX_RE.sub("", clean(s))
    s = re.sub(r"^[\s/]+", "", s)
    return clean(s)


def match_known(text):
    """يعيد (الاسم الكامل، الجزء المطابق في النص)"""
    for name in KNOWN:
        if name in text:
            return name, name
    for frag, full in ALIASES:
        if frag in text:
            return full, frag
    return "", ""


def clean_topic(s):
    """تنظيف عنوان الحلقة من بقايا فواصل وصيغ الخطبة"""
    s = clean(s)
    for _ in range(4):
        before = s
        s = re.sub(r"\s*[|׀]\s*#?.*$", "", s)
        # "مع ..." الزائدة في النهاية: مع الشيخ / مع د. / مع أ. د ...
        s = re.sub(r"(?:\s+مع(?:\s+(?:الشيخ|الدكتور|دكتور|أستاذ|أ|د|\/)\.?)+)+\s*[/.]?\s*$", "", s)
        # "مع" يليها ألقاب خطبة فقط (أ. د / د. / الشيخ ...) وليست كلمة موضوع
        s = re.sub(r"\s+مع\s+(?:\s*(?:الشيخ|الدكتور|دكتور|أستاذ|أستاذ دكتور|د|أ|d)\s*[./]?\s*)+$", "", s)
        s = re.sub(r"\s+(?:للشيخ|للدكتور)(?:\s+.*)?$", "", s)
        s = re.sub(r"\s+(?:الشيخ|الدكتور|دكتور|أستاذ)\s*$", "", s)
        s = re.sub(r"^\s*بعنوان\s+", "", s)
        s = re.sub(r"\s*(?:رحمه\s+الله(?:\s+تعالى)?|عام\s+\d{4})$", "", s)
        s = re.sub(r"\s*[..‥]+\s*$", "", s)
        s = re.sub(r"\s*[|/,:،-]\s*$", "", s)
        if s == before:
            break
    return s.strip(" -:،.|/")


def parse_title(raw):
    """يعيد (الخطيب، عنوان الحلقة)"""
    t = clean(raw)
    parts = [clean(p) for p in re.split(r"[׀|]", t) if clean(p)]

    # الصيغة الكلاسيكية: حديث الروح | الخطيب | الموضوع
    if len(parts) >= 3 and re.match(r"^(?:برنامج\s+)?حديث\s+الروح", parts[0]):
        scholar_part = parts[1]
        topic = clean_topic(parts[2])
        name, _ = match_known(scholar_part)
        name = name or strip_sch_prefix(scholar_part)
        return name, topic

    body = PREFIX_RE.sub("", t)
    body = body.split("#")[0]
    body = clean(body)

    # صيغة: "الشيخ فلان واحدة حلقاته من برنامج حديث الروح"
    if "واحدى حلقاته" in body:
        m = re.search(r"^(?:الشيخ|الدكتور)\s+(.+?)\s+واحدى\s+حلقاته", body)
        if m:
            return strip_sch_prefix(m.group(1)), "حلقة من برنامج حديث الروح"

    name, frag = match_known(body)
    if name:
        left = body.replace(frag, " ")
        left = re.sub(r"\s+", " ", left).strip(" -:,")
        left = SCH_PREFIX_RE.sub("", left)
        left = re.sub(r"\s*(?:رحمه\s+الله(?:\s+تعالى)?|عام\s+\d{4})$", "", left)
        left = left.strip(" -: ,")
        if ("حلقاته من برنامج" in left or "من برنامج حديث" in left
                or len(left) < 4 or left in ("واحدى", "واحدى حلقاته")):
            left = ""
        topic = clean_topic(left)
        if not topic:
            m = re.search(r"^(.{6,}?)\s+مع\s+", body)
            topic = clean_topic(m.group(1)) if m else ""
        if not topic:
            topic = clean_topic(PREFIX_RE.sub("", t).split("#")[0])
        # إذا بقي العنوان هو اسم الخطيب نفسه فاتركه كما هو
        return DISPLAY.get(name, name), topic

    # بلا خطيب معروف: محاولة فصل "مع د/..." أو "مع الشيخ..."
    m = re.search(r"\s+مع\s+(?:الشيخ|الدكتور|دكتور|أ\.?\s*د|د)\s*/?\s*.+$", body)
    if m:
        scholar = strip_sch_prefix(body[m.start() + 4:])
        topic = clean_topic(body[:m.start()])
        if topic and len(scholar) > 2:
            return scholar, topic
    # صيغة: "... للشيخ فلان"
    m = re.search(r"\s+(?:للشيخ|للدكتور)\s+(.+)$", body)
    if m and len(body[:m.start()]) > 8:
        return strip_sch_prefix(m.group(1)), clean_topic(body[:m.start()])
    return "", clean_topic(body)


def main():
    all_items = []
    for pid in PLAYLISTS:
        try:
            all_items.extend(fetch_playlist(pid))
        except Exception as e:
            print("  ! خطأ في القائمة:", e, file=sys.stderr)

    seen_vid, seen_key = set(), set()
    episodes = []
    skipped = 0
    for vid, title, dur in all_items:
        if not vid or not title:
            continue
        if vid in seen_vid:
            continue
        if "الإضافة إلى قائمة" in title or title.startswith("قبل النداء"):
            skipped += 1
            continue
        scholar, topic = parse_title(title)
        if not topic and not scholar:
            skipped += 1
            continue
        dkey = (scholar + "|" + topic).strip("|")
        if dkey in seen_key:
            skipped += 1
            continue
        seen_vid.add(vid)
        seen_key.add(dkey)
        episodes.append({
            "id": vid, "scholar": scholar, "title": topic or scholar,
            "dur": dur or "", "yt": vid, "desc": KNOWN_DESC.get(vid, ""),
        })

    def group(e):
        if "طنطاوي" in e["scholar"]:
            return 0
        if "أحمد عمر هاشم" in e["scholar"]:
            return 1
        return 2
    episodes.sort(key=group)  # ترتيب ثابت: طنطاوي ثم هاشم ثم البقية

    for i, e in enumerate(episodes, 1):
        e["no"] = i
        e["id"] = "ep%03d" % i
        key = "others"
        if "طنطاوي" in e["scholar"]:
            key = "tantawy"
        elif "أحمد عمر هاشم" in e["scholar"]:
            key = "hashem"
        e["key"] = key

    # ================= كتابة episodes.js =================
    lines = []
    lines.append("/* ============================================================")
    lines.append("   حديث الروح — بيانات الحلقات (مجمع الحلقات)")
    lines.append("   عدد الحلقات: %d" % len(episodes))
    lines.append("   مصادر العناوين: قوائم البث الرسمية على يوتيوب")
    lines.append("   (تسجيلات ماسبيرو الدينية + الفضائية المصرية)")
    lines.append("   يمكنك تعديل أو إضافة حلقات جديدة هنا بسهولة")
    lines.append("   ============================================================ */")
    lines.append("window.HR = {")
    lines.append("  program: {")
    lines.append('    name: "حديث الروح",')
    lines.append('    channel: "القناة الأولى المصرية",')
    lines.append('    source: "تسجيلات ماسبيرو",')
    lines.append('    director: "إخراج: عبد النعيم شمروخ",')
    lines.append('    duration: "٥ دقائق",')
    lines.append('    credit: "إعداد الراجي عفو ربه محمود مبارك سيد",')
    lines.append('    phone: "01027775348",')
    lines.append('    playlist: "https://www.youtube.com/playlist?list=PLm6PulIgiwhNZRLHJnO0H-ZmGhs7buDBc"')
    lines.append("  },")
    lines.append("")
    lines.append("  scholars: {")
    lines.append('    tantawy: { name: "أ.د. محمد سيد طنطاوي", short: "طنطاوي", note: "الشيخ الأكبر الأسبق — الأزهر الشريف" },')
    lines.append('    hashem:  { name: "أ.د. أحمد عمر هاشم", short: "أحمد عمر هاشم", note: "أستاذ الفقه — جامعة الأزهر الشريف" },')
    lines.append('    others:  { name: "علماء الأزهر الشريف", short: "علماء الأزهر", note: "نخبة من علماء الأزهر الشريف" }')
    lines.append("  },")
    lines.append("")
    lines.append("  /* id = رقم الحلقة (اسم ملف الصوت ep001.mp3 ...)")
    lines.append("     yt = رابط التسجيل الأصلي على يوتيوب           */")
    lines.append("  episodes: [")

    def js(s):
        return json.dumps(s, ensure_ascii=False)

    for e in episodes:
        lines.append("    { id:%s, no:%d, key:%s, title:%s, scholar:%s, dur:%s, yt:%s, desc:%s }," % (
            js(e["id"]), e["no"], js(e["key"]), js(e["title"]),
            js(e["scholar"]), js(e["dur"]), js(e["yt"]), js(e["desc"])))
    lines.append("  ]")
    lines.append("};")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(BASE, "episodes.js"), "w", encoding="utf-8") as f:
        f.write(out)

    # ================= كتابة audio/README.txt =================
    rd = ["مجلد ملفات الصوت — برنامج \"حديث الروح\"",
          "=" * 45, "",
          "ضع هنا ملفات MP3 للحلقات بنفس الاسم:",
          "   ep001.mp3  ...  ep%03d.mp3" % len(episodes), "",
          "القائمة الكاملة (الرقم — العنوان — الخطيب):", "-" * 45]
    for e in episodes:
        rd.append("   %-8s %-52s %s" % (e["id"], e["title"][:50], e["scholar"]))
    rd += ["",
           "ملاحظات:",
           "- الصيغ المقبولة: MP3 أو m4a أو ogg أو wav.",
           "- يمكنك أيضاً إرفاق الملف من داخل التطبيق (زر 📎) وسيُحفظ محلياً.",
           "- أي حلقة بدون ملف صوتي تُفتح على التسجيل الأصلي (يوتيوب).",
           "",
           "إعداد الراجي عفو ربه محمود مبارك سيد — 01027775348"]
    with open(os.path.join(BASE, "audio", "README.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rd) + "\n")

    # ================= إحصاءات =================
    cnt = collections.Counter(e["scholar"] or "(بدون اسم)" for e in episodes)
    print()
    print("= الإجمالي بعد التكرار:", len(episodes), "| تم تجاهل:", skipped)
    print("= توزيع العلماء (أعلى 15):")
    for name, n in cnt.most_common(15):
        print("   %3d  %s" % (n, name))
    print("= عيّنة أول 5 حلقات:")
    for e in episodes[:5]:
        print("   ", e["id"], "|", e["scholar"], "|", e["title"], "|", e["dur"])


if __name__ == "__main__":
    main()
