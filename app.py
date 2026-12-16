def get_all_news():
    raw_all = []
    for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.json", "https://nfs.faireconomy.media/ff_calendar_nextweek.json"]:
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and isinstance(r.json(), list):
                raw_all.extend(r.json())
        except: pass
    # اذا اول مرة فاضي، جرب مرة ثانية، لا ترسل فاضي على طول
    if not raw_all:
        time.sleep(2)
        for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.json", "https://nfs.faireconomy.media/ff_calendar_nextweek.json"]:
            try:
                r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 200 and isinstance(r.json(), list):
                    raw_all.extend(r.json())
            except: pass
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
    days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
    months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
    out = []
    seen = set()
    for e in raw_all:
        try:
            country = (e.get("country") or e.get("currency") or "").strip().upper()
            impact = e.get("impact") or e.get("impactRank") or ""
            if isinstance(impact, int): impact = "High" if impact >= 3 else "Medium" if impact == 2 else "Low"
            if impact not in ["High","Medium"]: continue
            orig = (e.get("title") or "").strip()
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
            dt_makkah = dt_makkah.replace(second=0, microsecond=0)
            key = (country, norm_title, str(d_makkah), dt_makkah.strftime("%H:%M"))
            if key in seen: continue
            seen.add(key)
            day = days_ar.get(d_makkah.strftime("%A"), d_makkah.strftime("%A"))
            date_str = f"{day} {d_makkah.day} {months_ar[d_makkah.month]}"
            h = dt_makkah.hour
            period = "صباحا" if h < 12 else "عصرا" if h < 15 else "مساء"
            time_str = dt_makkah.strftime("%I:%M") + f" {period}"
            title = translate_news(orig, country)
            stars = "⭐⭐⭐" if impact == "High" else "⭐⭐"
            out.append({"date_str": date_str, "title": title, "time_str": time_str, "stars": stars, "dt": dt_makkah, "country": country, "date_key": str(d_makkah), "actual": e.get("actual") or "", "forecast": e.get("forecast") or e.get("forecastValue") or "", "previous": e.get("previous") or ""})
        except: continue
    out.sort(key=lambda x: x["dt"])
    return out
