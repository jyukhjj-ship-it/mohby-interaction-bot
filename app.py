import os, random, threading, time, json, re
from flask import Flask, request
import requests
from datetime import datetime, timedelta, date, timezone
import xml.etree.ElementTree as ET
app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_IDS = list(dict.fromkeys([c.strip() for c in os.environ.get("CHAT_ID", "").split(",") if c.strip()]))
VOICE_URL = "https://ia801406.us.archive.org/12/items/002_20221103_202211/056.mp3"
members = {}
msg_count = 0
next_sweet = random.randint(45, 85)
sent_today = set()
games = {}
puzzle_active = {}
fast_active = {}
challenge_active = {}
quiz_active = {}
daily_active = {}
gold_pred = {}
gold_pred_active = {}
weekly_points = {}
azkar_index = 0
salawat_index = 0
dua_index = 0
active_today = {}
active_yesterday = {}
story_points = {}
last_seen = {}
missed_sent = set()
last_gold_price = {"price": 3623.00}
WEEKLY_PHOTO = "AgACAgQAAx0CfOkw8gACCsVrHu7MrW2wJ07o9oGq3zFEeoFzsgACeBFrG-t_-FBJKz6vYjWqLwEAAwIAA3kAAz0E"
DAILY_PHOTO = WEEKLY_PHOTO
CHANNEL_LINK = "https://t.me/+mNLq4Ugf-IQ2MjNk"
PRIVATE_LINK = "https://t.me/Lovers6777"
UPSTASH_URL = os.environ.get("UPSTASH_REDIS_REST_URL", "").rstrip("/")
UPSTASH_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "")
MAKKAH_TZ = timezone(timedelta(hours=3))
def save_state():
    if not UPSTASH_URL or not UPSTASH_TOKEN: return
    try:
        data = {"members": members,"gold_pred": gold_pred,"gold_pred_active": gold_pred_active,"weekly_points": weekly_points,"last_seen": {k: v.isoformat() for k, v in last_seen.items()},"missed_sent": list(missed_sent),"msg_count": msg_count,}
        requests.post(f"{UPSTASH_URL}/set/mohby_state", headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"}, json={"value": json.dumps(data, ensure_ascii=False)}, timeout=10)
    except: pass
def load_state():
    global msg_count
    if not UPSTASH_URL or not UPSTASH_TOKEN: return
    try:
        r = requests.get(f"{UPSTASH_URL}/get/mohby_state", headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"}, timeout=10)
        val = r.json().get("result")
        if not val: return
        data = json.loads(val) if isinstance(val, str) else val
        members.update(data.get("members", {}))
        gold_pred.update(data.get("gold_pred", {}))
        gold_pred_active.update(data.get("gold_pred_active", {}))
        weekly_points.update(data.get("weekly_points", {}))
        for k, v in data.get("last_seen", {}).items():
            try: last_seen[k] = datetime.fromisoformat(v)
            except: pass
        missed_sent.update(data.get("missed_sent", []))
        msg_count = data.get("msg_count", 0)
    except: pass
load_state()
def parse_event_time(raw):
    raw = (raw or "").strip()
    if not raw or "All" in raw or "Tentative" in raw or ":" not in raw: return None
    try: return datetime.strptime(raw, "%I:%M%p")
    except: return None
def translate_news(title, country=""):
    t = (title or "").lower().strip()
    suffix = ""
    if "m/m" in t: suffix = " - شهري"
    elif "y/y" in t or "yoy" in t: suffix = " - سنوي"
    elif "q/q" in t: suffix = " - ربع سنوي"
    base = title
    if "monetary policy summary" in t: base = "ملخص السياسة النقدية"
    elif "eu economic summit" in t: base = "قمة الاتحاد الاوروبي الاقتصادية"
    elif "employment change" in t: base = "تغير التوظيف"
    elif "unemployment rate" in t: base = "معدل البطالة"
    elif "average earnings" in t: base = "متوسط الأجور"
    elif "core ppi" in t: base = "اسعار المنتجين الاساسي"
    elif "ppi" in t: base = "اسعار المنتجين"
    elif "core cpi" in t: base = "التضخم الاساسي"
    elif "cpi" in t: base = "التضخم"
    elif "non-farm" in t or "nonfarm" in t: base = "الوظائف - NFP"
    elif "federal funds" in t: base = "الفيدرالي - قرار الفائدة"
    elif "official bank rate" in t: base = "قرار الفائدة البريطاني"
    elif "unemployment claims" in t: base = "طلبات البطالة"
    elif "retail sales" in t: base = "مبيعات التجزئة"
    elif "gdp" in t: base = "الناتج المحلي"
    elif "ism manufacturing" in t: base = "مؤشر مديري المشتريات الصناعي"
    elif "ism services" in t: base = "مؤشر مديري المشتريات الخدمي"
    elif "flash manufacturing" in t: base = "مؤشر مديري المشتريات - الصناعي"
    elif "flash services" in t: base = "مؤشر مديري المشتريات - الخدمي"
    elif "main refinancing rate" in t: base = "سعر إعادة التمويل - الأوروبي"
    elif "ecb press conference" in t: base = "مؤتمر البنك الأوروبي"
    elif "ecb monetary policy statement" in t: base = "بيان السياسة النقدية - الأوروبي"
    elif "monetary policy statement" in t: base = "بيان السياسة النقدية"
    elif "boj policy rate" in t: base = "قرار الفائدة الياباني"
    elif "boj press conference" in t: base = "مؤتمر بنك اليابان"
    elif "philly fed manufacturing" in t: base = "مؤشر فيلادلفيا الصناعي"
    elif "revised uom consumer sentiment" in t: base = "ثقة المستهلك - ميشيغان"
    elif "revised uom inflation expectations" in t: base = "توقعات التضخم - ميشيغان"
    elif "uom consumer sentiment" in t: base = "ثقة المستهلك"
    elif "existing home sales" in t: base = "مبيعات المنازل القائمة"
    elif "new home sales" in t: base = "مبيعات المنازل الجديدة"
    elif "building permits" in t: base = "تصاريح البناء"
    elif "housing starts" in t: base = "بدء بناء المنازل"
    elif "consumer confidence" in t: base = "ثقة المستهلك"
    elif "durable goods" in t: base = "طلبات السلع المعمرة"
    elif "trade balance" in t: base = "الميزان التجاري"
    elif "current account" in t: base = "الحساب الجاري"
    elif "industrial production" in t: base = "الانتاج الصناعي"
    elif "services pmi" in t: base = "مؤشر مديري المشتريات الخدمي"
    elif "manufacturing pmi" in t: base = "مؤشر مديري المشتريات الصناعي"
    elif "composite pmi" in t: base = "مؤشر مديري المشتريات المركب"
    elif "jobless claims" in t: base = "طلبات البطالة"
    elif "crude oil inventories" in t: base = "مخزون النفط الخام"
    elif "fomc" in t: base = "اجتماع الفيدرالي"
    elif "pmi" in t: base = "مؤشر مديري المشتريات"
    if country: return f"{country} - {base}{suffix}"
    return f"{base}{suffix}"
def parse_num(v):
    try:
        s = str(v).strip().replace("%","").replace(",","").replace("K","").replace("M","")
        if s == "" or s.lower() in ["-","n/a","na"]: return None
        return float(s)
    except: return None
def get_news_result_text(title, actual, forecast, previous):
    a = parse_num(actual); f = parse_num(forecast)
    lines = []
    if previous not in [None, ""]:
        lines.append(f"السابق: {previous}")
    if forecast not in [None, ""]:
        lines.append(f"التقدير: {forecast}")
    if actual not in [None, ""]:
        lines.append(f"الحالي: {actual}")
    if a is None or f is None:
        return "\n".join(lines) if lines else ""
    tl = (title or "").lower()
    inverse = any(k in tl for k in ["unemployment", "jobless", "claims", "البطالة"])
    diff = a - f
    if abs(diff) < 0.0001:
        res = "النتيجة: مثل التقدير ⚪\nيعني محايد للدولار"
    else:
        is_positive = (diff > 0) if not inverse else (diff < 0)
        if is_positive:
            res = "النتيجة: إيجابي للدولار 🟢\nيعني سلبي للذهب 🔴"
        else:
            res = "النتيجة: سلبي للدولار 🔴\nيعني إيجابي للذهب 🟢"
    if lines:
        return "\n".join(lines) + "\n\n" + res
    return res
_ff_cache = {"time": None, "raw": []}
_actuals_cache = {"time": None, "data": {}}
def parse_ff_datetime(e):
    for key in ["datetimeUtc", "datetime", "dateTime", "date", "dateUtc", "time"]:
        v = e.get(key)
        if not v: continue
        s = str(v).strip()
        if not s or "T" not in s: continue
        try:
            dt_raw = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt_raw.tzinfo is None: dt_raw = dt_raw.replace(tzinfo=timezone.utc)
            return dt_raw.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: continue
    du = e.get("dateUtc"); tu = e.get("timeUtc")
    if du and tu:
        try:
            d = datetime.strptime(str(du), "%Y-%m-%d").date()
            ts = str(tu).strip()
            hh, mm = int(ts.split(":")[0]), int(ts.split(":")[1])
            dt_utc = datetime.combine(d, datetime.min.time().replace(hour=hh, minute=mm)).replace(tzinfo=timezone.utc)
            return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: pass
    # showmytrades: ts = unix seconds UTC
    if e.get("ts"):
        try:
            dt_utc = datetime.fromtimestamp(float(e["ts"]), tz=timezone.utc)
            return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: pass
    d_raw = e.get("date")
    t_raw = e.get("time") or e.get("timeUtc") or ""
    if d_raw and t_raw:
        try:
            try: d = datetime.strptime(str(d_raw).strip(), "%m-%d-%Y").date()
            except: d = datetime.strptime(str(d_raw).strip(), "%Y-%m-%d").date()
            ts = str(t_raw).strip()
            if "am" in ts.lower() or "pm" in ts.lower():
                tt = datetime.strptime(ts.lower(), "%I:%M%p").time() if ":" in ts else datetime.strptime(ts.lower(), "%I%p").time()
                dt_utc = datetime.combine(d, tt).replace(tzinfo=timezone.utc)
                return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
            else:
                parts = ts.split(":")
                hh = int(parts[0]); mm = int(parts[1]) if len(parts) > 1 else 0
                dt_utc = datetime.combine(d, datetime.min.time().replace(hour=hh, minute=mm)).replace(tzinfo=timezone.utc)
                return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: pass
    return None
def fetch_showmytrades(days=7):
    # مصدر بديل فيه actual - ما ينحظر مثل faireconomy
    try:
        r = requests.get(f"https://showmytrades.com/api/public/calendar/v1?currency=USD,EUR,GBP,JPY&impact=high,medium&days={days}&format=json", timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200: return []
        j = r.json()
        if isinstance(j, dict):
            arr = j.get("events") or j.get("data") or j.get("calendar") or []
        elif isinstance(j, list):
            arr = j
        else: return []
        out = []
        for e in arr:
            if not isinstance(e, dict): continue
            out.append({"country": e.get("currency") or e.get("country") or "", "impact": e.get("impact") or "", "title": e.get("title") or e.get("name") or "", "date": e.get("time") or e.get("date") or "", "ts": e.get("ts"), "actual": e.get("actual") or "", "forecast": e.get("forecast") or "", "previous": e.get("previous") or ""})
        return out
    except: return []
def get_actuals_map():
    # نجيب الـ actual كل 60 ثانية بس، مو كل 10 ثواني، عشان ما ننحظر
    global _actuals_cache
    if _actuals_cache["time"] and (datetime.utcnow() - _actuals_cache["time"]).total_seconds() < 60 and _actuals_cache["data"]:
        return _actuals_cache["data"]
    m = {}
    for e in fetch_showmytrades(days=1):
        try:
            dt = parse_ff_datetime(e)
            if not dt: continue
            key = (str(e.get("country","")).upper(), " ".join(str(e.get("title","")).lower().split()))
            m[key] = {"actual": e.get("actual") or "", "forecast": e.get("forecast") or "", "previous": e.get("previous") or "", "dt": dt}
        except: continue
    if m: _actuals_cache = {"time": datetime.utcnow(), "data": m}
    return _actuals_cache["data"] if _actuals_cache["data"] else m
def get_all_news(force_fresh=False):
    global _ff_cache
    # الكاش 5 دقايق للتقارير - لا تضرب الموقع كل 10 ثواني
    if not force_fresh and _ff_cache["time"] and (datetime.utcnow() - _ff_cache["time"]).total_seconds() < 300 and _ff_cache["raw"]:
        raw_all = _ff_cache["raw"]
    else:
        raw_all = []
        # 1) المصدر الاساسي
        for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.json", "https://nfs.faireconomy.media/ff_calendar_nextweek.json"]:
            try:
                r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 200 and isinstance(r.json(), list): raw_all.extend(r.json())
                # اذا 429 لا تكمل، روح للبديل
                elif r.status_code == 429: break
            except: pass
        # 2) اذا فاضي او محظور، البديل
        if not raw_all:
            raw_all = fetch_showmytrades(days=7)
        if not raw_all:
            for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.xml", "https://nfs.faireconomy.media/ff_calendar_nextweek.xml"]:
                try:
                    r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                    if r.status_code != 200: continue
                    root = ET.fromstring(r.content)
                    for ev in root.findall("event"):
                        try:
                            t_us = parse_event_time(ev.findtext("time"))
                            if t_us is None: continue
                            d = datetime.strptime(ev.findtext("date"), "%m-%d-%Y").date()
                            dt_makkah = datetime.combine(d, t_us.time()).replace(tzinfo=timezone.utc).astimezone(MAKKAH_TZ).replace(tzinfo=None)
                            raw_all.append({"country": ev.findtext("country"), "impact": ev.findtext("impact"), "title": ev.findtext("title"), "_dt_makkah": dt_makkah, "actual": ev.findtext("actual"), "forecast": ev.findtext("forecast"), "previous": ev.findtext("previous")})
                        except: continue
                except: pass
        if raw_all: _ff_cache = {"time": datetime.utcnow(), "raw": raw_all}
        else:
            # اذا كل شي فشل، استخدم الكاش القديم ولا ترجع فاضي
            if _ff_cache["raw"]: raw_all = _ff_cache["raw"]
    days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
    months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
    out = []
    seen = set()
    actuals = get_actuals_map()
    for e in raw_all:
        try:
            country = (e.get("country") or e.get("currency") or "").strip().upper()
            raw_imp = e.get("impact") or e.get("impactRank") or ""
            if isinstance(raw_imp, int):
                impact = "High" if raw_imp >= 3 else "Medium" if raw_imp == 2 else "Low"
            else:
                imp_s = str(raw_imp).strip().lower()
                if imp_s in ["high", "3", "h"]: impact = "High"
                elif imp_s in ["medium", "med", "2", "m"]: impact = "Medium"
                else: impact = "Low"
            if impact not in ["High","Medium"]: continue
            orig = (e.get("title") or e.get("event") or "").strip()
            if not orig: continue
            orig_low = orig.lower()
            if country != "USD":
                if country not in ["GBP","EUR","JPY"]: continue
                if not any(k in orig_low for k in ["bank rate","refinancing rate","policy rate","press conference","monetary policy","interest rate decision","official bank rate"]): continue
            if "_dt_makkah" in e:
                dt_makkah = e["_dt_makkah"]
            else:
                dt_makkah = parse_ff_datetime(e)
                if dt_makkah is None: continue
            d_makkah = dt_makkah.date()
            norm_title = " ".join(orig.lower().split())
            key = (country, norm_title, str(dt_makkah))
            if key in seen: continue
            seen.add(key)
            day = days_ar.get(d_makkah.strftime("%A"), d_makkah.strftime("%A"))
            date_str = f"{day} {d_makkah.day} {months_ar[d_makkah.month]}"
            h = dt_makkah.hour
            period = "صباحا" if h < 12 else "عصرا" if h < 15 else "مساء"
            time_str = dt_makkah.strftime("%I:%M") + f" {period}"
            title = translate_news(orig, country)
            stars = "⭐⭐⭐" if impact == "High" else "⭐⭐"
            actual = e.get("actual") or ""
            forecast = e.get("forecast") or e.get("forecastValue") or ""
            previous = e.get("previous") or ""
            # ادمج الـ actual من المصدر الثاني اذا الاول ما فيه
            if not actual:
                am = actuals.get((country, norm_title))
                if am:
                    # تأكد ان الوقت قريب (نفس اليوم)
                    if am["dt"].date() == dt_makkah.date():
                        actual = am["actual"]
                        if not forecast: forecast = am["forecast"]
                        if not previous: previous = am["previous"]
            out.append({"date_str": date_str, "title": title, "time_str": time_str, "stars": stars, "dt": dt_makkah, "country": country, "date_key": str(d_makkah), "actual": actual, "forecast": forecast, "previous": previous})
        except: continue
    out.sort(key=lambda x: x["dt"])
    return out
def get_today_news(force_fresh=False):
    now = datetime.utcnow() + timedelta(hours=3)
    out = []
    for x in get_all_news(force_fresh=force_fresh):
        if x["dt"].date() != now.date(): continue
        out.append((x["dt"], x["title"], x["stars"], x.get("actual",""), x.get("forecast",""), x.get("previous","")))
    return out
def build_news_text(items):
    grouped = {}
    order = []
    for x in sorted(items, key=lambda y: y["dt"]):
        k = (x["date_key"], x["date_str"])
        if k not in grouped:
            grouped[k] = []
            order.append(k)
        grouped[k].append(x)
    lines = []
    for k in order:
        lines.append(f"📅 {k[1]}")
        for x in [y for y in grouped[k] if y["stars"] == "⭐⭐⭐"]:
            lines.append(f"{x['stars']} | {x['time_str']}")
            lines.append(f"{x['title']}")
            lines.append("")
        for x in [y for y in grouped[k] if y["stars"] == "⭐⭐"]:
            lines.append(f"{x['stars']} | {x['time_str']}")
            lines.append(f"{x['title']}")
            lines.append("")
    return "\n".join(lines) if lines else "ما فيه اخبار\n"
def check_news_alert():
    # الفحص كل 10 ثواني، بس البيانات من الكاش 5 دقايق + actual كل 60 ثانية
    news = get_today_news(force_fresh=False)
    now = datetime.utcnow() + timedelta(hours=3)
    for dt, title, stars, actual, forecast, previous in news:
        diff = (dt - now).total_seconds() / 60
        label = "قوي" if stars == "⭐⭐⭐" else "وسط"
        if 25 <= diff <= 35 and f"news-{dt}-{title}" not in sent_today:
            send_to_all(f"حبيبي يا عائلة، اسمعوني زين 👑❤️\n\nباقي نص ساعة بس على خبر {label}\n\n{stars} | الخبر: {title}\nالوقت: اليوم الساعة {dt.strftime('%I:%M %p')}\n\nلا تدخلون الحين، انتظروا، انا معكم ❤️\nمحبي معكم 👑")
            sent_today.add(f"news-{dt}-{title}")
        # نافذة اوسع: من -5 لين +2 عشان الـ actual يوصل متأخر شوي
        if -5 <= diff <= 2 and f"news-result-{dt}-{title}" not in sent_today:
            if not actual:
                continue
            sent_today.add(f"news-result-{dt}-{title}")
            res_txt = get_news_result_text(title, actual, forecast, previous)
            send_to_all(f"👑 نتيجة الخبر - بنفس الدقيقة 👑\n\n{stars} | {title}\n\n{res_txt}")
        if -15 <= diff <= -5 and f"news-after-{dt}-{title}" not in sent_today:
            send_to_all(f"خلص الخبر يا عائلتي الحلوة 👑❤️\n\n{title} خلص\n\nشفتوا؟ انا قلت لكم انتظروا، عشان احبكم\nالحين السوق بيهدى، تعالوا نحلل مع بعض بهدوء\n\nمحبي معكم دايم ❤️👑")
            sent_today.add(f"news-after-{dt}-{title}")
def send_weekly_report_to(chat_id):
    all_n = get_all_news(force_fresh=False)
    if not all_n:
        global _ff_cache
        _ff_cache = {"time": None, "raw": []}
        all_n = get_all_news(force_fresh=True)
    try: requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto", json={"chat_id": chat_id, "photo": WEEKLY_PHOTO, "caption": "📊 التقرير الأسبوعي الملكي\nبتوقيت مكة"}, timeout=15)
    except: pass
    time.sleep(1)
    try:
        now = datetime.utcnow() + timedelta(hours=3)
        today = now.date()
        end = today + timedelta(days=7)
        all_n = [x for x in all_n if today <= x["dt"].date() <= end]
    except: pass
    if not all_n:
        txt = "عائلة محبي - التقرير الأسبوعي الملكي\n\nبتوقيت مكة المكرمة\n----------------\n\nهالاسبوع ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي هالاسبوع، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور، محبي معكم\n\nانت بعائلة محبي، انت بامان\n@Lovers6777\n" + CHANNEL_LINK
        try: requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": txt}, timeout=10)
        except: pass
        return
    txt = "عائلة محبي - التقرير الأسبوعي الملكي\nأهم أخبار الدولار لهذا الأسبوع\nبتوقيت مكة المكرمة\n----------------\n" + build_news_text(all_n) + "\n----------------\nلا تدخل وقت الخبر القوي\nانتظر السوق يهدى، بعدين حلل وادخل نظيف\nالوسط يأثر بس خفيف، تداول بحذر\nانت بعائلة محبي، انت بأمان\nعائلتك معك، محبي معك\n@Lovers6777\n" + CHANNEL_LINK
    try: requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": txt}, timeout=10)
    except: pass
def send_weekly_report():
    for cid in CHAT_IDS: send_weekly_report_to(cid); time.sleep(1)
def send_daily_report_to(chat_id):
    try:
        now = datetime.utcnow() + timedelta(hours=3)
        days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
        months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
        day = days_ar.get(now.strftime("%A"), now.strftime("%A"))
        date_str = f"{day} {now.day} {months_ar[now.month]}"
        all_n = get_all_news()
        if not all_n:
            global _ff_cache
            _ff_cache = {"time": None, "raw": []}
            all_n = get_all_news(force_fresh=True)
        today_list = [x for x in all_n if x["dt"].date() == now.date()][:12]
        if not today_list:
            txt = f"عائلة محبي - التقرير اليومي\n\n{date_str}\nبتوقيت مكة\n----------------\n\nاليوم ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي اليوم، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور\nرزقك مكتوب، وربنا معك\n\nمحبي معكم، وعائلة محبي معكم\n\nانت بعائلة محبي، انت بامان\n@Lovers6777"
            requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": txt}, timeout=10)
            return
        txt = f"عائلة محبي - التقرير اليومي\n\n{date_str}\nبتوقيت مكة\n----------------\n" + build_news_text(today_list) + "\n----------------\nلا تدخل وقت الخبر القوي\nانتظر السوق يهدى، بعدين حلل وادخل نظيف\n\nانت بعائلة محبي، انت بامان\n@Lovers6777"
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": txt}, timeout=10)
    except Exception as e:
        print(f"daily error: {e}")
        send_msg(chat_id, "عائلة محبي - التقرير اليومي\n\nاليوم ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي اليوم، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور\n\nمحبي معكم")
def send_daily_report():
    for cid in CHAT_IDS: send_daily_report_to(cid); time.sleep(1)
DUA_NAMES_B = ["🤲 دعاء اليوم لـ {name} 👑\n\nاللهم ارزق {name} رزقاً حلالاً طيباً\nاللهم افتح له ابواب الرزق وبارك له في يومه\nاللهم صل وسلم على نبينا محمد ﷺ\n\nقولوا آمين لـ {name} ❤️","🤲 دعاء اليوم لـ {name} 👑\n\nاللهم يا رزاق يا كريم، ارزق {name} من حيث لا يحتسب\nاللهم اجعله من الرابحين دنيا وآخرة\nاللهم صل وسلم على نبينا محمد ﷺ\n\nقولوا آمين لـ {name} ❤️","🤲 دعاء اليوم لـ {name} 👑\n\nاللهم وفق {name} ويسر امره\nاللهم اجعل اليوم يوم ربح وبركة عليه\nاللهم صل وسلم على نبينا محمد ﷺ\n\nالكل يقول آمين لـ {name} ❤️",]
def get_dua_weight(cnt):
    if cnt >= 100: return 2
    if cnt >= 30: return 2
    if cnt >= 7: return 1
    return 1
def pick_dua_winner():
    pool = []
    for uname, display in active_yesterday.items():
        cnt = members.get(uname, {}).get("count", 1)
        w = get_dua_weight(cnt)
        pool.extend([display] * w)
    if not pool: return None
    return random.choice(pool)
AZKAR = ["🌿 اذكار الله 👑\n\nسبحان الله وبحمده، سبحان الله العظيم","🌿 اذكار الله 👑\n\nأستغفر الله العظيم وأتوب إليه","🌿 اذكار الله 👑\n\nلا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير","🌿 اذكار الله 👑\n\nالحمدلله، سبحان الله، الله أكبر","🌿 اذكار الله 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه","🌿 اذكار الله 👑\n\nبسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء وهو السميع العليم","🌿 اذكار الله 👑\n\nلا حول ولا قوة إلا بالله","🌿 اذكار الله 👑\n\nحسبي الله لا إله إلا هو عليه توكلت وهو رب العرش العظيم","🌿 اذكار الله 👑\n\nيا حي يا قيوم برحمتك أستغيث","🌿 اذكار الله 👑\n\nاللهم إني أسألك علماً نافعاً ورزقاً طيباً وعملاً متقبلاً",]
SALAWAT = ["🤲 صلوا على محمد 👑\n\nاللهم صل وسلم على نبينا محمد","🤲 صلوا على محمد ❤️\n\nاللهم صل على محمد وعلى آل محمد","🤲 صلوا على محمد 👑\n\nصلوا عليه وسلموا تسليماً","🤲 صلوا على محمد 🔥\n\nاللهم صل وسلم وبارك على سيدنا محمد","🤲 صلوا على محمد 🌿\n\nاللهم صل على محمد عدد ما ذكره الذاكرون","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد في الأولين والآخرين","🤲 صلوا على محمد ❤️\n\nاللهم صل وسلم على نبينا محمد عدد خلقك ورضا نفسك","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد عدد ما كان وعدد ما يكون",]
DUA_RIZQ = ["🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه\nاللهم افتح لنا ابواب الرزق، وبارك لنا في صفقاتنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا من حيث لا يحتسب، وبارك لنا في يومنا\nاللهم لا تخسرنا، وعلمنا الصبر\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم اني اسألك رزقاً واسعاً وقلباً مرتاحاً\nاللهم اجعل اليوم يوم ربح وبركة علينا كلنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nيا رزاق يا كريم، ارزق عائلتي كلها\nاللهم اجعلنا من الرابحين دنيا وآخرة\nقولوا آمين ❤️",]
DAILY_QUESTIONS = {5: {"q": "سؤال محبي اليوم 👑\n\nتخيل صحيت ولقيت بحسابك 1000 دولار ربح من صفقة وحدة، وش اول شي بتسويه؟\n\nأ) بسحبها\nب) بدخل صفقة اكبر\nج) بعطي اهلي منها\nد) بخليها واكمل\n\nاكتب حرفك، وعلمنا ليش اخترته؟", "replies": {"أ": "كفو، انت عاقل 👑 السحب حلو، افرح بفلوسك، تستاهل يا بطل", "ب": "طماع 😂 بس احبك، دير بالك لا تخسرها، خلك هادي", "ج": "الله يرزقك اضعافها، اللي يبر اهله ما يخسر ❤️", "د": "صبرك قوي، انت مالك طويل، استمر"}},6: {"q": "سؤال محبي اليوم 👑\n\nالذهب نزل 100 نقطة وانت داخل شراء، وش بتسوي؟\n\nأ) بصبر وبلتزم بالستوب\nب) بطلع بخسارة\nج) بزيد الشراء\nد) بسكر الشارت وانام\n\nاكتب حرفك", "replies": {"أ": "كفووو، هذا هو الصح 👑 الصبر مع الستوب هو اللي يحمي حسابك، انت بطل", "ب": "عادي، احيانا الطلعة الصح احسن من الخسارة الكبيرة", "ج": "قلبك قوي 🔥 بس لا تتهور", "د": "احسن شي سويته، النوم احسن من التوتر 😂"}},0: {"q": "سؤال محبي اليوم 👑\n\nمحبي قالك اليوم لا تدخل، بس انت تشوف فرصة حلوة، وش بتسوي؟\n\nأ) بسمع كلام محبي\nب) بدخل بلوت صغير\nج) بدخل واتحمل\nد) بنتظر بكرا\n\nاكتب حرفك", "replies": {"أ": "كفو، انت من عائلتي الصح 👑", "ب": "ذكي، لا تخاطر واجد", "ج": "انت عنيد 😂 الله يستر عليك", "د": "العجلة مو زينة، بكرا فيه فرص احسن"}},1: {"q": "سؤال محبي اليوم 👑\n\nاذا عندك 100 دولار بس، تدخل فيها ولا تنتظر لين تجمع اكثر؟\n\nأ) بدخل فيها واتعلم\nب) بنتظر\nج) بجمع 500 بعدين ادخل\n\nاكتب حرفك", "replies": {"أ": "كفو، التعلم اهم من الفلوس", "ب": "صبرك حلو، لا تستعجل", "ج": "خطتك حلوة، جمع وادخل قوي"}},2: {"q": "سؤال محبي اليوم 👑\n\nربحت 3 صفقات ورا بعض، وش بتسوي؟\n\nأ) بوقف واحمد ربي\nب) بكمل لين اخسر\nج) بكبر اللوت\n\nاكتب حرفك", "replies": {"أ": "هذا هو الصح، القناعة كنز 👑", "ب": "لااا، لا تطمع، وقف وانت ربحان 😂", "ج": "دير بالك، الطمع يضيع الربح"}},3: {"q": "سؤال محبي اليوم 👑\n\nخسرت صفقة، وصديقك يقولك ادخل صفقة تعوض، وش بتسوي؟\n\nأ) ما ادخل، اهدى\nب) بدخل انتقام\nج) بسال محبي اول\n\nاكتب حرفك", "replies": {"أ": "كفو، هذا هو العقل", "ب": "لااا، الانتقام يخسرك اكثر، اهدى حبي", "ج": "هذا الصح، انا معاك دايم 👑"}},4: {"q": "سؤال محبي اليوم - الجمعة 👑\n\nاليوم جمعة والسوق مفتوح، وانت طول الاسبوع تداولت وتعبّت، وش بتسوي اليوم؟\n\nأ) براجع صفقاتي\nب) بنام وارتاح\nج) بتعلم شي جديد\nد) بسولف مع عائلة محبي ❤️\n\nيلا يا عائلة، وش قرارك اليوم؟", "replies": {"أ": "كفو، اللي يراجع يتعلم وما يكرر غلطه", "ب": "تستاهل الراحة، جمعة مباركة ❤️", "ج": "وحش، انت قاعد تتطور كل يوم", "د": "هذا احلى جواب، العائلة تحبك ❤️👑"}},}
def get_daily_question():
    now = datetime.utcnow() + timedelta(hours=3)
    return DAILY_QUESTIONS.get(now.weekday(), DAILY_QUESTIONS[5])
def get_next_azkar():
    global azkar_index
    msg = AZKAR[azkar_index % len(AZKAR)]; azkar_index += 1; return msg
def get_next_salawat():
    global salawat_index
    msg = SALAWAT[salawat_index % len(SALAWAT)]; salawat_index += 1; return msg
def get_next_dua():
    global dua_index
    msg = DUA_RIZQ[dua_index % len(DUA_RIZQ)]; dua_index += 1; return msg
def send_msg(chat_id, text, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=10)
    except: pass
def send_to_all(text):
    for cid in CHAT_IDS: send_msg(cid, text)
def send_voice(chat_id, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVoice"
    data = {"chat_id": chat_id, "voice": VOICE_URL, "caption": "🎙️ سورة الواقعة كاملة - اسلام صبحي 🤲👑\nاسمعها وابدأ يومك برزق وبركة"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=30)
    except: pass
def send_voice_to_all():
    for cid in CHAT_IDS: send_voice(cid); time.sleep(1)
def send_photo(chat_id, photo_url, caption, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    data = {"chat_id": chat_id, "photo": photo_url, "caption": caption, "parse_mode": "HTML"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=15)
    except: pass
def get_gold_price():
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/XAUUSD=X", timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        p = float(r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"])
        if 3000 < p < 5000:
            last_gold_price["price"] = p
            return p
    except: pass
    try:
        r = requests.get("https://api.gold-api.com/price/XAU", timeout=5)
        p = float(r.json().get("price", 0))
        if 3000 < p < 5000:
            last_gold_price["price"] = p
            return p
    except: pass
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=5)
        data = r.json()
        for it in data.get("items", []):
            if it.get("curr") == "XAU":
                p = float(it["price"])
                if 3000 < p < 5000:
                    last_gold_price["price"] = p
                    return p
    except: pass
    return last_gold_price["price"]
def fmt_price(p):
    if p is None: p = last_gold_price["price"]
    return f"{p:,.2f}"
last_sent_price = {"price": 0}
last_sent_trend = {"trend": ""}
last_analysis_sent = {"time": 0}
def get_pivot_levels():
    price = get_gold_price()
    return {"price": price, "r2": round(price + 30, 2), "r1": round(price + 15, 2), "s1": round(price - 15, 2), "s2": round(price - 30, 2)}
def get_trend_now(price):
    if last_sent_price["price"] == 0: return "عرضي"
    diff = price - last_sent_price["price"]
    if diff > 5: return "صاعد"
    if diff < -5: return "نازل"
    return "عرضي"
def get_trend_txt(price):
    diff = price - last_sent_price["price"] if last_sent_price["price"] != 0 else 0
    if diff > 2: return "صاعد 🟢📈"
    if diff < -2: return "نازل 🔴📉"
    if last_sent_trend["trend"] == "صاعد": return "صاعد 🟢📈"
    if last_sent_trend["trend"] == "نازل": return "نازل 🔴📉"
    return "عرضي ⚪"
def check_gold_smart(force=False, target_chat=None):
    try:
        lv = get_pivot_levels()
        price = lv["price"]
        def _send(t):
            if target_chat: send_msg(target_chat, t)
            else: send_to_all(t)
        if last_sent_price["price"] == 0:
            last_sent_price["price"] = price
            last_sent_trend["trend"] = "عرضي"
            if force: _send(f"👑 تحليل محبي 👑\n\nالذهب الحين: {fmt_price(price)}\nالترند: عرضي ⚪\n\n🔴 مقاومة 2: {fmt_price(lv['r2'])}\n🔴 مقاومة 1: {fmt_price(lv['r1'])}\n\n🟢 دعم 1: {fmt_price(lv['s1'])}\n🟢 دعم 2: {fmt_price(lv['s2'])}\n\nراقبوا المستويات، لا تستعجلون ❤️\nمحبي معكم 👑")
            return
        diff = price - last_sent_price["price"]
        trend = get_trend_now(price)
        trend_txt = get_trend_txt(price)
        if force:
            _send(f"👑 تحليل محبي 👑\n\nالذهب الحين: {fmt_price(price)}\nالترند: {trend_txt}\n\n🔴 مقاومة 2: {fmt_price(lv['r2'])}\n🔴 مقاومة 1: {fmt_price(lv['r1'])}\n\n🟢 دعم 1: {fmt_price(lv['s1'])}\n🟢 دعم 2: {fmt_price(lv['s2'])}\n\nراقبوا المستويات، لا تستعجلون ❤️\nمحبي معكم 👑")
            last_sent_price["price"] = price
            return
        if abs(diff) >= 10:
            if diff > 0: msg = f"👑 تحرك الذهب 🟢📈\n\nالذهب الحين: {fmt_price(price)}\nكان: {fmt_price(last_sent_price['price'])}\nصعد: {abs(diff):.1f} دولار\nالترند: صاعد 🟢📈\n\n🔴 مقاومة 2: {fmt_price(lv['r2'])}\n🔴 مقاومة 1: {fmt_price(lv['r1'])}\n\n🟢 دعم 1: {fmt_price(lv['s1'])}\n🟢 دعم 2: {fmt_price(lv['s2'])}\n\nراقبوا المقاومة، لا تستعجلون ❤️\nمحبي معكم 👑"
            else: msg = f"👑 تحرك الذهب 🔴📉\n\nالذهب الحين: {fmt_price(price)}\nكان: {fmt_price(last_sent_price['price'])}\nنزل: {abs(diff):.1f} دولار\nالترند: نازل 🔴📉\n\n🔴 مقاومة 2: {fmt_price(lv['r2'])}\n🔴 مقاومة 1: {fmt_price(lv['r1'])}\n\n🟢 دعم 1: {fmt_price(lv['s1'])}\n🟢 دعم 2: {fmt_price(lv['s2'])}\n\nراقبوا الدعم، لا تستعجلون ❤️\nمحبي معكم 👑"
            send_to_all(msg); last_sent_price["price"] = price; last_sent_trend["trend"] = trend; return
        for level, name in [(lv['r1'], "المقاومة 1"), (lv['r2'], "المقاومة 2"), (lv['s1'], "الدعم 1"), (lv['s2'], "الدعم 2")]:
            if abs(price - level) <= 5:
                msg = f"👑 تنبيه محبي ⚠️\n\nالذهب الحين: {fmt_price(price)}\nالترند: {trend_txt}\nوصل قريب من {name}: {fmt_price(level)}\n\nلا تستعجلون، راقبوا هل بيرتد ولا بيكسر\nانتظروا شمعة تأكيد، محبي معكم ❤️👑"
                send_to_all(msg); last_sent_price["price"] = price; return
        if trend != last_sent_trend["trend"] and trend != "عرضي":
            msg = f"👑 تغير الترند 👑\n\nالذهب كان: {last_sent_trend['trend']}\nوصار: {trend}\nالحين: {fmt_price(price)}\n\nانتبهوا، السوق تغير، راقبوا المستويات\nمحبي معكم 👑"
            send_to_all(msg); last_sent_trend["trend"] = trend; last_sent_price["price"] = price; return
    except Exception as e:
        if target_chat: send_msg(target_chat, f"👑 تحليل محبي 👑\nالذهب الحين: {fmt_price(get_gold_price())}\nصار خطأ بسيط بالتحليل، جرب مرة ثانية ❤️")
def send_morning_analysis():
    try:
        lv = get_pivot_levels()
        price = lv["price"]
        trend_txt = get_trend_txt(price)
        msg = f"👑 تحليل محبي - صباح الخير يا عائلة 👑\n\nالذهب الحين: {fmt_price(price)}\nالترند: {trend_txt}\n\n🔴 مقاومة 2: {fmt_price(lv['r2'])}\n🔴 مقاومة 1: {fmt_price(lv['r1'])}\n\n🟢 دعم 1: {fmt_price(lv['s1'])}\n🟢 دعم 2: {fmt_price(lv['s2'])}\n\nللمبتدئ يا عائلة 👑\nالسعر الحين قريب من الدعم 1\nيعني شنو دعم؟\nالدعم هو المكان اللي السعر ينزل له ويرجع يصعد منه\nاذا وصل الدعم وطلعت شمعة خضرا، هذي علامة ان المشترين دخلوا\nلا تدخل على طول، انتظر شمعة تأكيد\nهذا هو الفرق بين اللي يدخل بعشوائية، واللي يدخل بفهم ❤️"
        send_to_all(msg)
    except: pass
def send_private_reply(chat_id, username, reply_to):
    try:
        msg = f"@{username} تبي تتعلم كيف تعرف التأكيد؟\nوكيف تحط الستوب والهدف صح؟\n\nهذي التفاصيل ما ارسلها بالعام، لانها خاصة\nاللي يبي يتعلمها صح، يكلمني خاص 👑\n\nانا اشرح لك واحد واحد، مو مثل القروب\n\n👑 كلمني خاص من هنا 👇\n{PRIVATE_LINK}"
        send_msg(chat_id, msg, reply_to=reply_to)
    except: pass
def get_display(user):
    uname = user.get("username")
    if uname: return f"@{uname}"
    return user.get("first_name", "صديقي")
def send_gold_prediction(chat_id):
    price = get_gold_price()
    gold_pred[chat_id] = {"price": price, "preds": {}}
    gold_pred_active[chat_id] = True
    save_state()
    now = datetime.utcnow() + timedelta(hours=3)
    if now.weekday() == 6: price_txt = f"الذهب الحين مغلق - اخر سعر كان {fmt_price(price)}"; extra = "\nالسوق مسكر اليوم، بنتوقع على اخر سعر 👑"
    else: price_txt = f"الذهب الحين {fmt_price(price)}"; extra = ""
    txt = f"<b>@الكل</b>\n\nتوقع الافتتاح 👑🔥\n\n{price_txt}{extra}\n\nيا عائلة، تعالوا الكل يتوقع\nتتوقع افتتاح بكرا صاعد ولا نازل؟\n\nاكتب: صاعد او نازل\n\nيلا يا ابطال، ابي اشوف توقعكم كلكم ❤️👑"
    send_msg(chat_id, txt)
def resolve_gold(chat_id, is_friday):
    if chat_id not in gold_pred: return
    data = gold_pred[chat_id]
    if not data.get("preds"):
        del gold_pred[chat_id]
        if chat_id in gold_pred_active: del gold_pred_active[chat_id]
        save_state(); return
    now_price = get_gold_price(); old_price = data["price"]
    if old_price is None: old_price = last_gold_price["price"]
    if now_price is None: now_price = last_gold_price["price"]
    if now_price > old_price: result = "صاعد"; emoji = "🟢📈"; verb = "صعد"
    elif now_price < old_price: result = "نازل"; emoji = "🔴📉"; verb = "نزل"
    else: result = "ثابت"; emoji = "⚪"; verb = "ثبت"
    winners_display = []
    if chat_id not in weekly_points: weekly_points[chat_id] = {}
    for uid, v in data["preds"].items():
        if v["choice"] == result:
            winners_display.append(v["display"])
            if uid not in weekly_points[chat_id]: weekly_points[chat_id][uid] = {"points": 0, "display": v["display"]}
            weekly_points[chat_id][uid]["points"] += 1; weekly_points[chat_id][uid]["display"] = v["display"]
    if result == "ثابت": msg = f"نتيجة توقع الافتتاح 👑\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني ثبت ⚪\nما فيه فايز هالمرة، الكل تعادل"
    elif winners_display: msg = f"كفووو يا ابطال التوقع 👑🔥 {emoji}\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني {verb}\n\nاللي توقعوا صح:\n{' '.join(winners_display)}\n\nانتم ابطال التوقع، كفووو 👑"
    else: msg = f"نتيجة توقع الافتتاح 👑\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني {verb} {emoji}\n\nمحد توقع صح هالمرة 😅\nالجاية لكم ان شاء الله 🔥"
    send_msg(chat_id, msg)
    del gold_pred[chat_id]
    if chat_id in gold_pred_active: del gold_pred_active[chat_id]
    save_state()
    if is_friday: time.sleep(2); send_weekly_champion(chat_id)
def send_weekly_champion(chat_id):
    pts = weekly_points.get(chat_id, {})
    if not pts: return
    sorted_pts = sorted(pts.items(), key=lambda x: x[1]["points"], reverse=True)
    lines = []
    for uid, v in sorted_pts: lines.append(f"{v['display']} - {v['points']} نقاط")
    top = sorted_pts[0][1]
    msg = f"بطل الاسبوع 👑🔥\n\n{chr(10).join(lines)}\n\n{top['display']} هو بطل الاسبوع، كفووو 🔥👑"
    send_msg(chat_id, msg); weekly_points[chat_id] = {}; save_state()
def send_weekly_story(chat_id):
    if not story_points:
        send_msg(chat_id, "قصة نجاح - بطل الاسبوع 👑\n\nهالاسبوع الكل كان ساكت، يلا الاسبوع الجاي نبي نشوف منو البطل؟ ❤️"); return
    sorted_story = sorted(story_points.items(), key=lambda x: x[1]["count"], reverse=True)
    winner_display = sorted_story[0][1]["display"]
    msg = f"قصة نجاح - بطل الاسبوع 👑🔥\n\n{winner_display} هو بطل هالاسبوع، لانه اكثر واحد سوالف معنا ❤️\n\n{winner_display}، علمنا قصتك بالتداول، جاوبنا على 3 اشياء بس:\n\n1. متى دخلت التداول؟ وكيف عرفت محبي؟\n2. وش اول صفقة ربحتها؟ ولا اول صفقة خسرتها؟\n3. وش تعلمت من محبي؟ ووش نصيحتك للعائلة؟\n\nيلا يا بطل، الكل يبي يسمع قصتك 👑\nالعائلة كلها تصفق لك 🔥❤️"
    send_msg(chat_id, msg)
PHOTOS = ["AgACAgQAAxkBAAMbax3-FMkxqjPJ_Plzrzvri4khqOIAAmgTaxvAU_FQwxrTp750ZJABAAMCAAN5AAM9BA","AgACAgQAAxkBAAMdax3-KkdBnrQoTbqzrp03xbYn248AAmkTaxvAU_FQKP6FpSHgIksBAAMCAAN5AAM9BA","AgACAgQAAxkBAAMfax3-N2bWOdriO-Gh74GWVVJ-SCkAAmoTaxvAU_FQE-Uuc4tKeNABAAMCAAN5AAM9BA","AgACAgQAAxkBAAMhax3-WpU1EDnxBDkzCWnvixv71xYAAmsTaxvAU_FQcQfL-l5otS4BAAMCAAN5AAM9BA","AgACAgQAAxkBAAMjax3-faDzv34OFW7vyinr0VK5haYAAmwTaxvAU_FQ-RMnG3GwKS4BAAMCAAN5AAM9BA","AgACAgQAAxkBAAMlax3-jE9NgmeJhHbR0EdGLRtXjAUAAm0TaxvAU_FQAflli2WcesUBAAMCAAN5AAM9BA",]
CAPTIONS = ["هذا مكانك معنا يا عائلة 👑\nخلك معي، خطوة خطوة، وانا معك لين توصل","انا ما ابي منك شي، ابي اشوفك ناجح\nخلك بالقروب، لا تطلع، عائلتك هنا ❤️","اللي يدخل عائلة محبي، ما يطلع\nلان هنا مو بس تداول، هنا ناس تحبك","انت مو رقم عندي، انت اخوي\nاذا تعبت، تعال كلمني، انا موجود","شوف وين وصلنا مع بعض\nتخيل وين بنوصل اذا كملنا مع بعض 👑","لا تروح بعيد، مكانك هنا\nالقروب بدونك ناقص، والله ❤️",]
mohby_photo_index = 0
def send_mohby_photo_in_order(chat_id, reply_to=None):
    global mohby_photo_index
    idx = mohby_photo_index % len(PHOTOS); mohby_photo_index += 1
    send_photo(chat_id, PHOTOS[idx], CAPTIONS[idx], reply_to=reply_to)
PUZZLES = [{"q": "حزورة محبي 👑\nشي يصعد وينزل، بس ما يتحرك؟ وش هو؟", "a": ["السعر", "سعر", "السوق", "الذهب", "الشارت"]},{"q": "حزورة محبي 👑\nشي تشتريه رخيص، وتبيعه غالي، واذا ما صبرت تخسر؟ وش هو؟", "a": ["الذهب", "صفقة", "التداول", "ذهب"]},{"q": "حزورة محبي 👑\nانا اخضر واحمر، اطلع وانزل، والناس كلها تطالعني؟ وش انا؟", "a": ["شمعة", "الشمعة", "الشارت", "شموع"]},{"q": "حزورة محبي 👑\nشي اذا ما عندك، تخسر كل فلوسك؟", "a": ["صبر", "الصبر", "ادارة", "ادارة راس المال"]},{"q": "حزورة محبي 👑\nشي يجي مرة باليوم، ويروح، واذا راح ما يرجع؟", "a": ["صفقة", "الفرصة", "فرصة"]},]
FAST_WORDS = ["ذهب", "محبي", "عائلة", "صفقة", "بطل", "صبر", "ربح", "تداول", "قمر", "اسد"]
CHALLENGES = ["تحدي محبي 🔥\nاول واحد يكتب `انا بطل محبي` يفوز","تحدي محبي 🔥\nاول واحد يكتب `احب عائلة محبي` يفوز","تحدي محبي 🔥\nاول واحد يرسل 🔥🔥🔥 يفوز","تحدي محبي 🔥\nاول واحد يكتب `تم دخلت مع محبي` يفوز","تحدي محبي 🔥\nاول واحد يكتب `انا اسطورة` يفوز",]
QUIZ = [{"q": "اختبار 1 👑\nاذا السعر كسر الدعم ونزل، وش تسوي؟\n\nأ) تشتري\nب) تبيع\nج) تنتظر", "a": "ب", "explain": "صح، كسر الدعم يعني الاتجاه نازل، نبيع"},{"q": "اختبار 2 👑\nاذا شفت شمعة خضرا طويلة بعد نزول قوي، وش معناها؟\n\nأ) المشترين رجعوا\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الشمعة الخضرا الطويلة يعني المشترين دخلوا بقوة"},{"q": "اختبار 3 👑\nوين افضل مكان تحط الستوب؟\n\nأ) بنص الصفقة\nب) تحت الدعم شوي\nج) بدون ستوب", "a": "ب", "explain": "صح، الستوب دايم تحت الدعم"},{"q": "اختبار 4 👑\nاذا الترند صاعد، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تنام", "a": "ب", "explain": "صح، الترند صاعد = نشتري من الدعم"},{"q": "اختبار 5 👑\nاذا خسرت صفقة، وش تسوي؟\n\nأ) تدخل صفقة اكبر تعوض\nب) تهدى وتشوف الغلط\nج) تترك التداول", "a": "ب", "explain": "صح، لا تنتقم من السوق، اهدى وتعلم"},{"q": "اختبار 6 👑\nالذهب طلع بقوة ووصل مقاومة قوية، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر، اذا كسرها تشتري\nج) تبيع كل فلوسك", "a": "ب", "explain": "صح، المقاومة ممكن ترده، ننتظر الكسر"},{"q": "اختبار 7 👑\nوش هي الشمعة الحمرا؟\n\nأ) المشترين فازوا\nب) البايعين فازوا\nج) السوق نايم", "a": "ب", "explain": "صح، الحمرا يعني البايعين اقوى"},{"q": "اختبار 8 👑\nاذا السعر قاعد يسوي قمة اعلى من قمة، الترند شنو؟\n\nأ) نازل\nب) صاعد\nج) عرضي", "a": "ب", "explain": "صح، قمة اعلى = ترند صاعد"},{"q": "اختبار 9 👑\nكم نسبة المخاطرة الصح في الصفقة؟\n\nأ) كل فلوسك\nب) 1% - 2% من راس مالك\nج) نص فلوسك", "a": "ب", "explain": "صح، لا تخاطر اكثر من 2%"},{"q": "اختبار 10 👑\nالذهب نزل وصار عند دعم قوي وطلعت شمعة خضرا، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تهرب", "a": "ب", "explain": "صح، الدعم + شمعة خضرا = اشارة شراء"},{"q": "اختبار 11 👑\nوش معنى دعم؟\n\nأ) مكان السعر يوقف عنده ويرجع يصعد\nب) مكان السعر يطير\nج) اسم بوت", "a": "أ", "explain": "صح، الدعم هو الارضية"},{"q": "اختبار 12 👑\nوش معنى مقاومة؟\n\nأ) مكان السعر يوقف عنده ويرجع ينزل\nب) مكان السعر ينام فيه\nج) مكان تشتري فيه", "a": "أ", "explain": "صح، المقاومة هي السقف"},{"q": "اختبار 13 👑\nجاك خبر قوي على الدولار والذهب بدا ينزل، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر يهدى السوق بعدين تحلل\nج) تدخل بدون تحليل", "a": "ب", "explain": "صح، وقت الاخبار السوق مجنون، ننتظر"},{"q": "اختبار 14 👑\nدخلت صفقة وربحت، وش احسن شي تسويه؟\n\nأ) تدخل صفقة ثانية بطمع\nب) تحمد ربك وتوقف وتحلل\nج) تضاعف اللوت", "a": "ب", "explain": "صح، الطمع يخسرك"},{"q": "اختبار 15 👑\nوش هو الترند العرضي؟\n\nأ) السعر يصعد وينزل بنفس المكان\nب) السعر يطير\nج) السعر ينام", "a": "أ", "explain": "صح، العرضي محصور بين دعم ومقاومة"},{"q": "اختبار 16 👑\nاذا السعر كسر المقاومة وصعد، وش صارت المقاومة؟\n\nأ) صارت دعم\nب) اختفت\nج) صارت مقاومة اقوى", "a": "أ", "explain": "صح، المقاومة المكسورة تصير دعم"},{"q": "اختبار 17 👑\nاذا الدعم انكسر ونزل السعر، وش صار الدعم؟\n\nأ) صار مقاومة\nب) صار دعم اقوى\nج) اختفى", "a": "أ", "explain": "صح، الدعم المكسور يصير مقاومة"},{"q": "اختبار 18 👑\nوش هو اللوت؟\n\nأ) حجم الصفقة\nب) اسم عملة\nج) اسم بوت", "a": "أ", "explain": "صح، اللوت هو حجم دخولك"},{"q": "اختبار 19 👑\nاذا راس مالك 1000 دولار، كم تخاطر بالصفقة؟\n\nأ) 1000 دولار\nب) 10 - 20 دولار\nج) 500 دولار", "a": "ب", "explain": "صح، 1-2% يعني 10-20 دولار"},{"q": "اختبار 20 👑\nوش هو الهدف TP؟\n\nأ) المكان اللي تطلع فيه بربح\nب) المكان اللي تدخل فيه\nج) المكان اللي تخسر فيه", "a": "أ", "explain": "صح، TP هو هدف الربح"},{"q": "اختبار 21 👑\nوش هو الستوب SL؟\n\nأ) المكان اللي تطلع فيه بخسارة صغيرة عشان تحمي نفسك\nب) المكان اللي تشتري فيه\nج) المكان اللي تبيع فيه بربح", "a": "أ", "explain": "صح، الستوب يحميك من خسارة كبيرة"},{"q": "اختبار 22 👑\nالذهب في ترند صاعد قوي، وانت بعت، وش الغلط؟\n\nأ) بعت عكس الترند\nب) ما في غلط\nج) الترند مو مهم", "a": "أ", "explain": "صح، لا تبيع عكس الترند الصاعد"},{"q": "اختبار 23 👑\nشفت ذيل شمعة طويل من تحت، وش معناه؟\n\nأ) البايعين حاولوا ينزلون والمشترين ردوه فوق\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الذيل الطويل من تحت = المشترين اقوى"},{"q": "اختبار 24 👑\nشفت ذيل شمعة طويل من فوق، وش معناه؟\n\nأ) المشترين حاولوا يصعدون والبايعين ردوهم تحت\nب) السوق نايم\nج) الذهب بيطير", "a": "أ", "explain": "صح، الذيل من فوق = البايعين اقوى"},{"q": "اختبار 25 👑\nافضل وقت للتداول متى؟\n\nأ) وقت ما تكون نايم\nب) وقت ما يكون فيه سيولة وحركة واضحة\nج) اي وقت", "a": "ب", "explain": "صح، نتداول وقت السيولة والوضوح"},{"q": "اختبار 26 👑\nاذا عندك 3 خساير ورا بعض، وش تسوي؟\n\nأ) تكمل تداول وتعصب\nب) توقف اليوم وتراجع نفسك\nج) تدخل بلوت اكبر", "a": "ب", "explain": "صح، 3 خساير يعني وقف وراجع"},{"q": "اختبار 27 👑\nوش هو الشارت؟\n\nأ) الرسم اللي يبين حركة السعر\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، الشارت هو رسم السعر"},{"q": "اختبار 28 👑\nاذا الذهب صاعد بقوة بدون تصحيح، وش تسوي؟\n\nأ) تشتري فوق\nب) تنتظر تصحيح ينزل للدعم بعدين تشتري\nج) تبيع كل شي", "a": "ب", "explain": "صح، لا تشتري فوق، انتظر التصحيح"},{"q": "اختبار 29 👑\nوش هو التصحيح؟\n\nأ) نزول صغير بعد صعود عشان يرجع يصعد\nب) خسارة\nج) انهيار", "a": "أ", "explain": "صح، التصحيح نزول صحي قبل تكملة الصعود"},{"q": "اختبار 30 👑\nاذا كسر السعر قاع سابق ونزل، شنو هذا؟\n\nأ) اشارة ضعف ونزول اكثر\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، كسر القاع = ضعف"},{"q": "اختبار 31 👑\nاذا كسر السعر قمة سابقة وصعد، شنو هذا؟\n\nأ) اشارة قوة وصعود اكثر\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، كسر القمة = قوة"},{"q": "اختبار 32 👑\nوش اهم شي بالتداول؟\n\nأ) الحظ\nب) ادارة راس المال والصبر\nج) اللوت الكبير", "a": "ب", "explain": "صح، الادارة والصبر اهم من الحظ"},{"q": "اختبار 33 👑\nاذا محبي قال صفقة شراء من 2650 وستوب 2640، وين تدخل؟\n\nأ) تشتري من 2650\nب) تبيع من 2650\nج) تشتري من 2700", "a": "أ", "explain": "صح، ندخل مثل ما قال محبي"},{"q": "اختبار 34 👑\nاذا الهدف 2670 والستوب 2640، والدخول 2650، كم نسبة الربح للخسارة؟\n\nأ) 2 الى 1\nب) 1 الى 1\nج) 0", "a": "أ", "explain": "صح، ربح 20 وخسارة 10 = 2 الى 1"},{"q": "اختبار 35 👑\nاذا السعر وصل هدفك، وش تسوي؟\n\nأ) تطلع وتاخذ ربحك\nب) تطمع وتنتظر اكثر\nج) تزيد اللوت", "a": "أ", "explain": "صح، وصل الهدف = اطلع"},{"q": "اختبار 36 👑\nاذا السعر ضرب الستوب، وش تسوي؟\n\nأ) تدخل مرة ثانية انتقام\nب) تتقبل الخسارة وتراجع\nج) تسب السوق", "a": "ب", "explain": "صح، تقبل الخسارة وتعلم"},{"q": "اختبار 37 👑\nوش هو الفريم؟\n\nأ) الوقت اللي تمثله كل شمعة\nب) اسم صفقة\nج) اسم بوت", "a": "أ", "explain": "صح، الفريم هو مدة الشمعة"},{"q": "اختبار 38 👑\nاي فريم احسن للمبتدئ؟\n\nأ) 1 دقيقة\nب) ساعة و 4 ساعات\nج) ثانية", "a": "ب", "explain": "صح، المبتدئ يشتغل على ساعة و 4 ساعات اوضح"},{"q": "اختبار 39 👑\nاذا شفت شمعتين حمر ورا بعض، وش معناه؟\n\nأ) ضغط بيع\nب) ضغط شراء\nج) السوق واقف", "a": "أ", "explain": "صح، حمر ورا بعض = بيع"},{"q": "اختبار 40 👑\nاذا شفت شمعتين خضر ورا بعض، وش معناه؟\n\nأ) ضغط شراء\nب) ضغط بيع\nج) السوق واقف", "a": "أ", "explain": "صح، خضر ورا بعض = شراء"},{"q": "اختبار 41 👑\nالذهب قاعد يتداول بين 2650 و 2660 طول اليوم، هذا شنو؟\n\nأ) عرضي\nب) صاعد قوي\nج) نازل قوي", "a": "أ", "explain": "صح، محصور = عرضي"},{"q": "اختبار 42 👑\nفي العرضي، وش احسن خطة؟\n\nأ) تشتري من الدعم وتبيع من المقاومة\nب) تشتري من المقاومة\nج) تبيع من الدعم", "a": "أ", "explain": "صح، العرضي نشتري دعم ونبيع مقاومة"},{"q": "اختبار 43 👑\nاذا الدولار قوي، الذهب غالبا وش يصير؟\n\nأ) ينزل\nب) يصعد\nج) ينام", "a": "أ", "explain": "صح، غالبا الدولار القوي يضغط الذهب"},{"q": "اختبار 44 👑\nاذا الدولار ضعيف، الذهب غالبا؟\n\nأ) يصعد\nب) ينزل\nج) يختفي", "a": "أ", "explain": "صح، الدولار الضعيف يدعم صعود الذهب"},{"q": "اختبار 45 👑\nاذا دخلت صفقة ونسيت تحط ستوب، وش تسوي؟\n\nأ) تحط ستوب على طول او تطلع\nب) تخليها بدون ستوب\nج) تدعي", "a": "أ", "explain": "صح، لا تترك صفقة بدون ستوب"},{"q": "اختبار 46 👑\nوش هو القاع؟\n\nأ) اخفض سعر وصله السوق وارتد منه\nب) اعلى سعر\nج) سعر الدخول", "a": "أ", "explain": "صح، القاع هو اخفض نقطة"},{"q": "اختبار 47 👑\nوش هي القمة؟\n\nأ) اعلى سعر وصله السوق وارتد منه\nب) اخفض سعر\nج) سعر الخروج", "a": "أ", "explain": "صح، القمة هي اعلى نقطة"},{"q": "اختبار 48 👑\nاذا السعر سوى قاعين نفس المستوى وارتد، هذا شنو؟\n\nأ) دبل بوتوم، اشارة صعود\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، قاعين = دبل بوتوم صعود"},{"q": "اختبار 49 👑\nاذا السعر سوى قمتين نفس المستوى ونزل، هذا شنو؟\n\nأ) دبل توب، اشارة نزول\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، قمتين = دبل توب نزول"},{"q": "اختبار 50 👑\nشنو اول خطوة قبل ما تدخل اي صفقة؟\n\nأ) تحلل الشارت وتشوف الترند والدعم والمقاومة\nب) تدخل على طول\nج) تسأل الناس", "a": "أ", "explain": "صح يا اسطورة، التحليل قبل الدخول دايم 👑"},]
def xo_board(b):
    em = {" ": "⬜", "X": "❌", "O": "⭕"}
    return f"{em[b[0]]} {em[b[1]]} {em[b[2]]}\n{em[b[3]]} {em[b[4]]} {em[b[5]]}\n{em[b[6]]} {em[b[7]]} {em[b[8]]}\n\nاكتب رقم 1-9 عشان تلعب"
def xo_check(b):
    wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,c,d in wins:
        if b[a] != " " and b[a]==b[c]==b[d]: return b[a]
    if " " not in b: return "تعادل"
    return None
SWEET_LONG = ["@{u} كفووو يا بطل 👑🔥","@{u} عاش، انت من عائلتي ❤️","@{u} احب روحك يا بطل 💪","@{u} والله انك اسطورة 👑","@{u} خلك معي، انت قوي 🔥","@{u} نورت يا بطل ✨",]
WIN_MSG = "@{u} مبروووك 🔥👑\nانت بطل، تستاهل!"
LOSS_MSG = "@{u} لا تضوج حبيبي ❤️\nالخسارة تعلم، والجاية بتعوض 👑"
JOIN_MSG = "@{u} هلا والله 👑\nنورت عائلة محبي ❤️\nرتبتك: عضو عائلة 🌱"
def get_rank(cnt):
    if cnt >= 100: return "أسطورة محبي 👑"
    if cnt >= 30: return "بطل محبي 🔥"
    if cnt >= 7: return "محارب محبي ⚔️"
    return "عضو عائلة 🌱"
last_mohby_trend = {"trend": ""}
def check_gold_new(force=False, target_chat=None):
    def _send(t):
        if target_chat: send_msg(target_chat, t)
        else: send_to_all(t)
    try:
        price = get_gold_price()
        r1 = round(price + 15, 2)
        s1 = round(price - 15, 2)
        r2 = round(price + 30, 2)
        s2 = round(price - 30, 2)
        if last_sent_price["price"] == 0:
            trend = "عرضي"
            trend_emoji = "🟡"
        elif price > last_sent_price["price"] + 2:
            trend = "صاعد"
            trend_emoji = "🟢"
        elif price < last_sent_price["price"] - 2:
            trend = "نازل"
            trend_emoji = "🔴"
        else:
            trend = last_sent_trend["trend"] if last_sent_trend["trend"] else "عرضي"
            trend_emoji = "🟢" if trend == "صاعد" else "🔴" if trend == "نازل" else "🟡"
        if trend == "نازل":
            target_txt = f"هابط الى {s2:,.0f}"
            pct_txt = "بيع 70% 🔴"
            watch = "👀 راقب: منطقة البيع اقرب - السوق هابط"
            liq = s1 - 5
        elif trend == "صاعد":
            target_txt = f"صاعد الى {r2:,.0f}"
            pct_txt = "شراء 70% 🟢"
            watch = "👀 راقب: منطقة الشراء اقرب - السوق صاعد"
            liq = r1 + 5
        else:
            target_txt = f"متذبذب بين {s1:,.0f} - {r1:,.0f}"
            pct_txt = "عرضي 50% 🟡"
            watch = "👀 راقب: السوق عرضي - انتظر الكسر"
            liq = s1
        msg = f"👑 تحليل محبي 👑\nالذهب سوينغ: {price:,.0f} | {trend} {trend_emoji} | {target_txt}\n\n🔴 بيع: {r1:,.0f} | 🟢 شراء: {s1:,.0f}\n\n⚡ FVG: {s1:,.0f} - {r1:,.0f} | 💧 سيولة: {liq:,.0f}\n📊 {pct_txt}\n\n⚡ سكالب 5m:\n🟢 شراء: {s1:,.0f} - {s1+4:,.0f} | 🔴 بيع: {r1-4:,.0f} - {r1:,.0f}\n{watch}"
        old = last_mohby_trend["trend"]
        if old and old != trend and trend != "عرضي" and not target_chat:
            _send(f"👑 تغير الترند 👑\n\nالذهب كان: {old}\nوصار: {trend}\nالحين: {price:,.2f}\n\nانتبهوا، السوق تغير، راقبوا المستويات\nمحبي معكم 👑")
        _send(msg)
        last_mohby_trend["trend"] = trend
        last_sent_price["price"] = price
        last_sent_trend["trend"] = trend
    except Exception as e:
        try:
            p = get_gold_price()
            _send(f"👑 تحليل محبي 👑\nالذهب الحين: {p:,.2f}\nالترند: عرضي ⚪\n\nراقبوا المستويات، محبي معكم 👑")
        except: pass
def plan_loop():
    while True:
        try:
            now = datetime.utcnow() + timedelta(hours=3)
            if now.hour == 6 and now.minute == 59 and f"{now.date()}-659" not in sent_today:
                send_to_all("<b>@الكل</b>\n\nاصحوا يا عائلة 👑⏰\nدعاء الصباح بعد دقيقة، جهزوا نفسكم ❤️"); sent_today.add(f"{now.date()}-659")
            if now.hour == 7 and now.minute == 0 and f"{now.date()}-7" not in sent_today:
                send_to_all(get_next_dua()); time.sleep(2); send_voice_to_all(); sent_today.add(f"{now.date()}-7")
            if now.hour == 8 and now.minute == 0 and f"{now.date()}-morning-analysis" not in sent_today:
                send_morning_analysis(); sent_today.add(f"{now.date()}-morning-analysis")
            if now.hour == 8 and now.minute == 15 and f"{now.date()}-daily-report" not in sent_today:
                if now.weekday() not in [5, 6]: send_daily_report()
                sent_today.add(f"{now.date()}-daily-report")
            if now.hour == 9 and now.minute == 0 and f"{now.date()}-9dua" not in sent_today:
                if active_today: active_yesterday.clear(); active_yesterday.update(active_today); active_today.clear()
                winner = pick_dua_winner()
                if winner: dua = random.choice(DUA_NAMES_B).format(name=winner); send_to_all(dua)
                else: send_to_all("🤲 دعاء اليوم لعائلتي 👑\n\nاللهم ارزقنا كلنا رزقاً حلالاً\nاللهم صل وسلم على نبينا محمد ﷺ\nقولوا آمين ❤️")
                sent_today.add(f"{now.date()}-9dua")
            if now.hour == 10 and now.minute == 0 and f"{now.date()}-10" not in sent_today:
                send_to_all(get_next_azkar()); sent_today.add(f"{now.date()}-10")
            if now.hour == 13 and now.minute == 0 and f"{now.date()}-13" not in sent_today:
                send_to_all(get_next_salawat()); sent_today.add(f"{now.date()}-13")
            if now.hour == 16 and now.minute == 0 and f"{now.date()}-daily" not in sent_today:
                dq = get_daily_question()
                for cid in CHAT_IDS: daily_active[cid] = dq
                send_to_all(dq["q"] + "\n\nيلا يا عائلة، ابي اشوف اجوبتكم 🔥👑"); sent_today.add(f"{now.date()}-daily")
            if now.hour == 16 and now.minute == 30 and f"{now.date()}-game" not in sent_today:
                pz = random.choice(PUZZLES)
                for cid in CHAT_IDS: puzzle_active[cid] = pz
                send_to_all(pz["q"] + "\n\nيلا يا عائلة، منو يعرف الجواب؟ 🔥"); sent_today.add(f"{now.date()}-game")
            if now.hour == 18 and now.minute == 0 and f"{now.date()}-18" not in sent_today:
                send_to_all(get_next_azkar()); sent_today.add(f"{now.date()}-18")
            if now.hour == 18 and now.minute == 5 and f"{now.date()}-missed" not in sent_today:
                missed_msgs = ["@{u} افتقدناك هاليومين ❤️ طمنا عليك، ان شاء الله بخير","@{u} وينك حبيبي؟ القروب ناقصك، طمنا عليك 👑","@{u} اشتقت لك يا بطل ❤️ ان شاء الله امورك طيبة، تعال سولف معنا","@{u} عسى ما شر؟ غايب عنا، طمنا عليك يا بطل 🌸",]
                count_missed = 0
                for uname, last in list(last_seen.items()):
                    if count_missed >= 2: break
                    if uname in missed_sent: continue
                    if (now - last).total_seconds() > 3 * 24 * 3600:
                        send_to_all(random.choice(missed_msgs).format(u=uname)); missed_sent.add(uname); count_missed += 1; time.sleep(2)
                sent_today.add(f"{now.date()}-missed")
            if now.hour == 18 and now.minute == 15 and f"{now.date()}-1815" not in sent_today:
                send_to_all(get_next_salawat()); sent_today.add(f"{now.date()}-1815")
            if now.hour == 20 and now.minute == 0 and f"{now.date()}-20" not in sent_today:
                ch = random.choice(CHALLENGES)
                for cid in CHAT_IDS: challenge_active[cid] = ch
                send_to_all(ch + "\n\nيلا يا عائلة، منو الاسرع؟"); sent_today.add(f"{now.date()}-20")
            if now.weekday() == 3 and now.hour == 20 and now.minute == 30 and f"{now.date()}-story" not in sent_today:
                for cid in CHAT_IDS: send_weekly_story(cid)
                story_points.clear(); sent_today.add(f"{now.date()}-story")
            if now.hour == 21 and now.minute == 0 and f"{now.date()}-21" not in sent_today:
                send_to_all(get_next_salawat()); sent_today.add(f"{now.date()}-21")
            if now.weekday() == 6 and now.hour == 21 and now.minute == 35 and f"{now.date()}-weekly" not in sent_today:
                send_weekly_report(); sent_today.add(f"{now.date()}-weekly")
            if now.hour == 22 and now.minute == 59 and f"{now.date()}-gold-pred-alert" not in sent_today:
                wd = now.weekday()
                if wd in [6,0,1,2,3]: send_to_all("<b>@الكل</b>\n\nتجهزوا يا عائلة 👑🔥\n\nبعد دقيقة بس، مسابقة توقع الافتتاح\n\nاللي يتوقع صح، ياخذ نقطة ويصير بطل الاسبوع\n\nجهزوا نفسكم، الكل يشارك ❤️\n\nمحبي معكم 👑"); sent_today.add(f"{now.date()}-gold-pred-alert")
            if now.hour == 23 and now.minute == 0 and f"{now.date()}-gold-pred" not in sent_today:
                wd = now.weekday()
                if wd in [6,0,1,2,3]:
                    for cid in CHAT_IDS: send_gold_prediction(cid)
                    sent_today.add(f"{now.date()}-gold-pred")
            is_result_time = (now.hour == 2 and now.minute == 1)
            if is_result_time and f"{now.date()}-gold-res" not in sent_today:
                is_friday = (now.weekday() == 4)
                for cid in CHAT_IDS: resolve_gold(cid, is_friday)
                sent_today.add(f"{now.date()}-gold-res")
            if now.hour == 23 and now.minute == 30 and f"{now.date()}-2330" not in sent_today:
                if now.weekday() == 3: send_to_all("ليلة جمعة مباركة يا عائلتي ❤️👑\n\nاليوم لا صفقات، بس سوالف بينكم\nمنو تعب؟ منو ربح؟ منو خسر؟\n\nيلا سوالفوا مع بعض، وكل واحد يطمن على الثاني ❤️\n\nبكرا الجمعة راحة، الا اذا شفت فرصة حلوة 👑\n\nمحبي يقرا كل شي بعدين ❤️")
                else: send_to_all("تصبحون على خير يا عائلة 👑\nباجر يوم جديد وصفقة جديدة ❤️")
                sent_today.add(f"{now.date()}-2330")
            if now.minute in [0, 30] and f"{now.date()}-{now.hour}-{now.minute}-smart" not in sent_today:
                check_gold_smart()
                sent_today.add(f"{now.date()}-{now.hour}-{now.minute}-smart")
            check_news_alert()
        except: pass
        time.sleep(10)
threading.Thread(target=plan_loop, daemon=True).start()
@app.route("/webhook", methods=["POST"])
def webhook():
    global msg_count, next_sweet
    data = request.get_json(force=True, silent=True) or {}
    if "message" in data:
        msg = data["message"]; chat_id = str(msg.get("chat", {}).get("id", "")); msg_id = msg.get("message_id"); user = msg.get("from", {})
        if user.get("is_bot"): return "ok", 200
        if "photo" in msg:
            fid = msg["photo"][-1]["file_id"]; send_msg(chat_id, f"File ID صورة:\n{fid}", reply_to=msg_id); return "ok", 200
        text = msg.get("text", "").strip()
        if "[ID:" in text: return "ok", 200
        username = user.get("username") or user.get("first_name", "صديقي")
        active_today[username] = get_display(user)
        if username not in story_points: story_points[username] = {"count": 0, "display": get_display(user)}
        story_points[username]["count"] += 1; story_points[username]["display"] = get_display(user)
        low = text.lower()
        last_seen[username] = datetime.utcnow() + timedelta(hours=3)
        if username in missed_sent: missed_sent.remove(username)
        save_state()
        if low in ["تقرير", "التقرير", "التقرير الاسبوعي", "تقرير الاسبوعي", "تقرير اخبار", "تقرير الاسبوع"]:
            send_weekly_report_to(chat_id); return "ok", 200
        if low in ["تقرير يومي", "التقرير اليومي", "تقرير اليوم"]:
            send_daily_report_to(chat_id); return "ok", 200
        if low in ["تحليل", "التحليل", "تحليل الذهب", "تحليل اليوم"]:
            send_msg(chat_id, "جاري التحليل... 👑")
            check_gold_new(force=True, target_chat=chat_id); return "ok", 200
        is_new = username not in members
        if is_new:
            members[username] = {"count": 1}; cnt = 1; msg_count += 1; save_state(); send_msg(chat_id, JOIN_MSG.format(u=username), reply_to=msg_id); return "ok", 200
        else:
            members[username]["count"] += 1; cnt = members[username]["count"]; msg_count += 1; save_state()
            if cnt in [7, 30, 100]: send_msg(chat_id, f"مبروك @{username} 👑\nصرت {get_rank(cnt)}", reply_to=msg_id)
        if any(x in low for x in ["كيف ادخل", "وين ادخل", "متى ادخل", "وين الدخول", "نقطة الدخول", "نقطه الدخول", "وين الستوب", "وين ستوب", "وين احط الستوب", "ستوب", "وين الهدف", "كم الهدف", "وين اخرج", "وين الخروج", "شرح", "اشرح", "اشرحلي", "ما فهمت", "خاص", "دورة", "دوره", "اشترك", "علمني", "تعلمني", "كيف اعرف التأكيد", "كيف اعرف التاكيد", "تاكيد", "تأكيد", "tp", "sl"]):
            send_private_reply(chat_id, username, msg_id); return "ok", 200
        if low in ["صاعد", "نازل", "هابط", "هبوط", "صعود", "نزول", "فوق", "تحت"] and chat_id in gold_pred_active:
            if low in ["هابط", "هبوط", "نزول", "تحت"]: low = "نازل"
            if low in ["صعود", "فوق"]: low = "صاعد"
            uid = str(user.get("id")); display = get_display(user)
            if chat_id in gold_pred: gold_pred[chat_id]["preds"][uid] = {"choice": low, "display": display}
            save_state(); return "ok", 200
        if "اذكار" in low or "ذكر" in low or low == "/اذكار":
            send_msg(chat_id, get_next_azkar(), reply_to=msg_id); return "ok", 200
        if "صلو" in low or "صل على" in low or "صلاة" in low or "محمد" in low or low == "/صلوا":
            send_msg(chat_id, get_next_salawat(), reply_to=msg_id); return "ok", 200
        if "رزق" in low or "دعاء" in low:
            send_msg(chat_id, get_next_dua(), reply_to=msg_id); time.sleep(1); send_voice(chat_id, reply_to=msg_id); return "ok", 200
        if low in ["حزورة", "حزوره", "/حزورة", "لغز"] or "حزورة" in low:
            pz = random.choice(PUZZLES); puzzle_active[chat_id] = pz; send_msg(chat_id, pz["q"] + "\n\nيلا يا عائلة، منو يعرف؟", reply_to=msg_id); return "ok", 200
        if low in ["اكس او", "xo", "/xo", "اكس", "لعبة"]:
            games[chat_id] = {"board": [" "]*9, "turn": "X"}; send_msg(chat_id, "لعبة اكس او بدت 👑🔥\nانتو فريق ❌ وفريق ⭕\nاكتب رقم 1-9 عشان تلعب\n\n" + xo_board(games[chat_id]["board"]), reply_to=msg_id); return "ok", 200
        if low in ["منو اسرع", "اسرع", "/اسرع", "سرعة"]:
            w = random.choice(FAST_WORDS); fast_active[chat_id] = w; send_msg(chat_id, f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!\nيلا بسرعة", reply_to=msg_id); return "ok", 200
        if low in ["تحدي", "/تحدي", "تحدي محبي"]:
            ch = random.choice(CHALLENGES); challenge_active[chat_id] = ch; send_msg(chat_id, ch + "\n\nيلا يا عائلة، منو الاسرع؟", reply_to=msg_id); return "ok", 200
        if low in ["سؤال محبي", "سؤال", "/سؤال"]:
            dq = get_daily_question(); daily_active[chat_id] = dq; send_msg(chat_id, dq["q"], reply_to=msg_id); return "ok", 200
        if low in ["اختبار", "اختبرني", "/اختبار", "درس"]:
            q = random.choice(QUIZ); quiz_active[chat_id] = q; send_msg(chat_id, q["q"] + "\n\nاكتب أ أو ب أو ج", reply_to=msg_id); return "ok", 200
        if chat_id in daily_active and low in ["أ", "ا", "ب", "ج", "د"]:
            dq = daily_active[chat_id]; ans = "أ" if low == "ا" else low
            if ans in dq["replies"]: send_msg(chat_id, f"@{username} {dq['replies'][ans]}", reply_to=msg_id); return "ok", 200
        if chat_id in quiz_active and low in ["أ", "ا", "ب", "ج"]:
            q = quiz_active[chat_id]; ans = "أ" if low == "ا" else low
            if ans == q["a"]: send_msg(chat_id, f"صحححح 👑🔥\n@{username} انت فاهم التحليل!\n{q['explain']}", reply_to=msg_id)
            else: send_msg(chat_id, f"غلط يا بطل ❤️\n@{username} الجواب الصح هو: {q['a']}\n{q['explain']}\nلا تزعل، جرب اختبار ثاني، اكتب `اختبار`", reply_to=msg_id)
            del quiz_active[chat_id]; return "ok", 200
        if chat_id in fast_active and text == fast_active[chat_id]:
            send_msg(chat_id, f"اسرع واحد 👑⚡\n@{username} انت الاسرع! كفووو 🔥", reply_to=msg_id); del fast_active[chat_id]; return "ok", 200
        if chat_id in challenge_active:
            if "انا بطل محبي" in text or "احب عائلة محبي" in text or "🔥🔥🔥" in text or "تم دخلت مع محبي" in text or "انا اسطورة" in text:
                send_msg(chat_id, f"فاز بالتحدي 🔥👑\n@{username} انت بطل التحدي اليوم!", reply_to=msg_id); del challenge_active[chat_id]; return "ok", 200
        if chat_id in puzzle_active:
            pz = puzzle_active[chat_id]
            if any(a in low for a in [x.lower() for x in pz["a"]]): send_msg(chat_id, f"صحححح 👑🔥\n@{username} انت بطل اليوم!", reply_to=msg_id); del puzzle_active[chat_id]; return "ok", 200
        if chat_id in games and text.isdigit() and 1 <= int(text) <= 9:
            g = games[chat_id]; idx = int(text)-1
            if g["board"][idx] == " ":
                g["board"][idx] = g["turn"]; winner = xo_check(g["board"])
                if winner:
                    if winner == "تعادل": send_msg(chat_id, "تعادل! 👑\nكلكم ابطال، يلا لعبة ثانية؟ اكتب `اكس او`", reply_to=msg_id)
                    else: send_msg(chat_id, f"فاز فريق {winner} 👑🔥\n@{username} هو اللي جاب الفوز!\n\n" + xo_board(g["board"]), reply_to=msg_id)
                    del games[chat_id]
                else:
                    g["turn"] = "O" if g["turn"]=="X" else "X"; send_msg(chat_id, f"دور فريق {g['turn']} الحين\n@{username} لعب صح 🔥\n\n" + xo_board(g["board"]), reply_to=msg_id)
                return "ok", 200
        if "دخلت" in text or text.strip() == "تم" or "معك" in text:
            reply = f"@{username} كفووو 🔥\nانت دايم معي 👑"; send_msg(chat_id, reply, reply_to=msg_id); return "ok", 200
        elif "خسرت" in text or "خسران" in text:
            send_msg(chat_id, LOSS_MSG.format(u=username), reply_to=msg_id); return "ok", 200
        elif "ربحت" in text or "ربح" in text:
            send_msg(chat_id, WIN_MSG.format(u=username), reply_to=msg_id); return "ok", 200
        if msg_count < next_sweet: return "ok", 200
        next_sweet = msg_count + random.randint(45, 85)
        user_id = user.get("id"); first_name = user.get("first_name", "بطل")
        if user.get("username"): mention = f"@{user.get('username')}"
        else: mention = f"<a href='tg://user?id={user_id}'>{first_name}</a>"
        reply = random.choice(SWEET_LONG).format(u=username)
        idx = random.randint(0, len(PHOTOS)-1)
        send_photo(chat_id, PHOTOS[idx], CAPTIONS[idx] + f"\n\n{mention} {reply}", reply_to=msg_id)
    return "ok", 200
@app.route("/", methods=["GET"])
def home():
    return "Mohby Games Bot Live 👑"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
