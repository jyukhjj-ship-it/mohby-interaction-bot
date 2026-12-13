import os, random, threading, time
from flask import Flask, request
import requests
from datetime import datetime, timedelta, date
import xml.etree.ElementTree as ET
app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_IDS = [c.strip() for c in os.environ.get("CHAT_ID", "").split(",") if c.strip()]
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
# === اخر سعر ذهب محفوظ - عشان ما يطلع ؟ ابد ===
last_gold_price = {"price": 4339.40}

# === الصورة الثابتة - التقرير الملكي - بدون ثور ===
WEEKLY_PHOTO = "AgACAgQAAx0CfOkw8gACCsVrHu7MrW2wJ07o9oGq3zFEeoFzsgACeBFrG-t_-FBJKz6vYjWqLwEAAwIAA3kAAz0E"
DAILY_PHOTO = WEEKLY_PHOTO
CHANNEL_LINK = "https://t.me/+mNLq4Ugf-IQ2MjNk"

# === التوقيت توماتيك - صيفي وشتوي ===
def is_us_summer(d):
    mar1 = date(d.year, 3, 1)
    first_sun_mar = mar1 + timedelta(days=(6 - mar1.weekday()) % 7)
    second_sun_mar = first_sun_mar + timedelta(days=7)
    nov1 = date(d.year, 11, 1)
    first_sun_nov = nov1 + timedelta(days=(6 - nov1.weekday()) % 7)
    return second_sun_mar <= d < first_sun_nov

def get_makkah_offset(d):
    if is_us_summer(d):
        return 8
    else:
        return 9

def to_makkah(d, t_us):
    offset = get_makkah_offset(d)
    return datetime.combine(d, t_us.time()) + timedelta(hours=offset)

def get_today_news():
    try:
        r = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml", timeout=10)
        root = ET.fromstring(r.content)
        now = datetime.utcnow() + timedelta(hours=3)
        news = []
        for e in root.findall("event"):
            if e.findtext("country") != "USD" or e.findtext("impact") != "High":
                continue
            d = datetime.strptime(e.findtext("date"), "%m-%d-%Y").date()
            if d != now.date():
                continue
            t = datetime.strptime(e.findtext("time"), "%I:%M%p")
            dt = to_makkah(d, t)
            news.append((dt, e.findtext("title")))
        return news
    except:
        return []

def check_news_alert():
    news = get_today_news()
    now = datetime.utcnow() + timedelta(hours=3)
    for dt, title in news:
        diff = (dt - now).total_seconds() / 60
        if 25 <= diff <= 35 and f"news-{dt}-{title}" not in sent_today:
            send_to_all(f"حبيبي يا عائلة، اسمعوني زين 👑❤️\n\nباقي نص ساعة بس على خبر قوي\n\nالخبر: {title}\nالوقت: اليوم الساعة {dt.strftime('%I:%M %p')}\n\nانا اقولكم هالكلام لاني احبكم واخاف عليكم والله\nلا تدخلون الحين، لا تتهورون\nانتظروا، انا معكم، انا جنبكم\n\nاللي يحبني يسمع كلامي، لا تدخل قبل الخبر\nفلوسك غالية علي، وانت اغلى من الفلوس عندي ❤️\n\nخلكم معي، وبعد الخبر بندخل نظيف مع بعض 👑")
            sent_today.add(f"news-{dt}-{title}")
        if -15 <= diff <= -5 and f"news-after-{dt}-{title}" not in sent_today:
            send_to_all(f"خلص الخبر يا عائلتي الحلوة 👑❤️\n\n{title} خلص\n\nشفتوا؟ انا قلت لكم انتظروا، عشان احبكم\nالحين السوق بيهدى، تعالوا نحلل مع بعض بهدوء\n\nانا معكم، لا تخافون، عائلتكم معكم\nلا تستعجلون، محبي معكم دايم ❤️👑")
            sent_today.add(f"news-after-{dt}-{title}")

# === التقرير الأسبوعي الملكي + اليومي ===
def get_weekly_news():
    try:
        r = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml", timeout=10)
        root = ET.fromstring(r.content)
        now = datetime.utcnow() + timedelta(hours=3)
        days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
        months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
        out = []
        for e in root.findall("event"):
            if e.findtext("country") not in ["USD","GBP","EUR"] or e.findtext("impact") not in ["High","Medium"]:
                continue
            d = datetime.strptime(e.findtext("date"), "%m-%d-%Y").date()
            if d < now.date() or (d - now.date()).days > 7:
                continue
            t_us = datetime.strptime(e.findtext("time"), "%I:%M%p")
            dt_makkah = to_makkah(d, t_us)
            day = days_ar.get(d.strftime("%A"), d.strftime("%A"))
            date_str = f"{day} {d.day} {months_ar[d.month]}"
            h = dt_makkah.hour
            period = "صباحاً" if h < 12 else "عصراً" if h < 15 else "مساءً"
            time_str = dt_makkah.strftime("%I:%M") + f" {period}"
            title = e.findtext("title")
            stars = "⭐⭐⭐" if e.findtext("impact") == "High" else "⭐⭐"
            trans = {
                "Federal Funds Rate": "الفيدرالي - قرار الفائدة",
                "Non-Farm Employment Change": "الوظائف - NFP",
                "CPI m/m": "التضخم - CPI",
                "Core CPI m/m": "التضخم الاساسي",
                "Unemployment Claims": "طلبات البطالة",
                "Retail Sales m/m": "مبيعات التجزئة",
                "GDP q/q": "الناتج المحلي GDP",
                "ISM Manufacturing PMI": "مؤشر مديري المشتريات",
                "Official Bank Rate": "قرار الفائدة البريطاني",
            }
            for k,v in trans.items():
                if k.lower() in title.lower():
                    title = v
                    break
            out.append((date_str, title, time_str, stars))
            if len(out) >= 15:
                break
        if not out:
            out = [("الثلاثاء 15 ديسمبر","الفيدرالي - قرار الفائدة","10:00 مساءً","⭐⭐⭐"),("الاربعاء 16 ديسمبر","الوظائف - NFP","04:30 عصراً","⭐⭐⭐"),("الخميس 17 ديسمبر","التضخم - CPI","04:30 عصراً","⭐⭐⭐")]
        return out
    except:
        return [("الثلاثاء 15 ديسمبر","الفيدرالي - قرار الفائدة","10:00 مساءً","⭐⭐⭐"),("الاربعاء 16 ديسمبر","الوظائف - NFP","04:30 عصراً","⭐⭐⭐"),("الخميس 17 ديسمبر","التضخم - CPI","04:30 عصراً","⭐⭐⭐")]

def send_weekly_report_to(chat_id):
    news = get_weekly_news()
    grouped = {}
    for date_str, title, time_str, stars in news:
        if date_str not in grouped:
            grouped[date_str] = []
        grouped[date_str].append((title, time_str, stars))
    lines = []
    for date_str, items in grouped.items():
        lines.append(f"📅 {date_str}")
        for title, time_str, stars in items:
            lines.append(f"{stars} | {time_str}")
            lines.append(f"{title}")
            lines.append("")
    body = "\n".join(lines)
    caption = f"""👑 عائلة محبي - التقرير الأسبوعي الملكي 👑
أهم أخبار الفوركس لهذا الأسبوع
🕋 بتوقيت مكة المكرمة

━━━━━━━━━━━━━━━

{body}━━━━━━━━━━━━━━━

⚠️ لا تدخل وقت الخبر
انتظر السوق يهدى، بعدين حلل وادخل نظيف

❤️ انت بعائلة محبي، انت بأمان
عائلتك معك، محبي معك 🌸

👑 @Lovers6777
🔗 {CHANNEL_LINK}"""
    try:
        send_photo(chat_id, WEEKLY_PHOTO, caption)
    except:
        send_msg(chat_id, caption)

def send_weekly_report():
    for cid in CHAT_IDS:
        send_weekly_report_to(cid)
        time.sleep(1)

def send_daily_report_to(chat_id):
    try:
        r = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml", timeout=10)
        root = ET.fromstring(r.content)
        now = datetime.utcnow() + timedelta(hours=3)
        days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
        months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
        today_list = []
        for e in root.findall("event"):
            if e.findtext("country") not in ["USD","GBP","EUR","JPY","CAD","AUD","CHF"] or e.findtext("impact") not in ["High","Medium"]:
                continue
            d = datetime.strptime(e.findtext("date"), "%m-%d-%Y").date()
            if d != now.date():
                continue
            t_us = datetime.strptime(e.findtext("time"), "%I:%M%p")
            dt_makkah = to_makkah(d, t_us)
            h = dt_makkah.hour
            period = "صباحاً" if h < 12 else "عصراً" if h < 15 else "مساءً"
            time_str = dt_makkah.strftime("%I:%M") + f" {period}"
            stars = "⭐⭐⭐" if e.findtext("impact") == "High" else "⭐⭐"
            today_list.append((time_str, e.findtext("title"), stars, e.findtext("country")))
            if len(today_list) >= 10:
                break
        day = days_ar.get(now.strftime("%A"), now.strftime("%A"))
        date_str = f"{day} {now.day} {months_ar[now.month]}"
        if not today_list:
            caption = f"""👑 عائلة محبي - التقرير اليومي 👑
أهم أخبار الفوركس لهذا اليوم
🕋 بتوقيت مكة المكرمة
📅 {date_str}

━━━━━━━━━━━━━━━

اليوم ما فيه اخبار قوية يا عائلة ❤️
السوق هادي، تداولوا على التحليل بس

⚠️ لا تدخل وقت الخبر
انتظر السوق يهدى، بعدين حلل وادخل نظيف

❤️ انت بعائلة محبي، انت بأمان
عائلتك معك، محبي معك 🌸

👑 @Lovers6777
🔗 {CHANNEL_LINK}"""
            try:
                send_photo(chat_id, DAILY_PHOTO, caption)
            except:
                send_msg(chat_id, caption)
            return
        lines = []
        for time_str, title, stars, curr in today_list:
            lines.append(f"{stars} | {time_str} - {curr}")
            lines.append(f"{title}")
            lines.append("")
        body = "\n".join(lines)
        caption = f"""👑 عائلة محبي - التقرير اليومي 👑
أهم أخبار الفوركس لهذا اليوم
🕋 بتوقيت مكة المكرمة
📅 {date_str}

━━━━━━━━━━━━━━━

{body}━━━━━━━━━━━━━━━

⚠️ لا تدخل وقت الخبر
انتظر السوق يهدى، بعدين حلل وادخل نظيف

❤️ انت بعائلة محبي، انت بأمان
عائلتك معك، محبي معك 🌸

👑 @Lovers6777
🔗 {CHANNEL_LINK}"""
        try:
            send_photo(chat_id, DAILY_PHOTO, caption)
        except:
            send_msg(chat_id, caption)
    except Exception as e:
        print(f"daily error: {e}")
        send_msg(chat_id, "👑 عائلة محبي - التقرير اليومي 👑\n\nاليوم انتبهوا للاخبار القوية، لا تدخلون وقت الخبر\n\n@Lovers6777")

def send_daily_report():
    for cid in CHAT_IDS:
        send_daily_report_to(cid)
        time.sleep(1)

DUA_NAMES_B = [
    "🤲 دعاء اليوم لـ {name} 👑\n\nاللهم ارزق {name} رزقاً حلالاً طيباً\nاللهم افتح له ابواب الرزق وبارك له في يومه\nاللهم صل وسلم على نبينا محمد ﷺ\n\nقولوا آمين لـ {name} ❤️",
    "🤲 دعاء اليوم لـ {name} 👑\n\nاللهم يا رزاق يا كريم، ارزق {name} من حيث لا يحتسب\nاللهم اجعله من الرابحين دنيا وآخرة\nاللهم صل وسلم على نبينا محمد ﷺ\n\nقولوا آمين لـ {name} ❤️",
    "🤲 دعاء اليوم لـ {name} 👑\n\nاللهم وفق {name} ويسر امره\nاللهم اجعل اليوم يوم ربح وبركة عليه\nاللهم صل وسلم على نبينا محمد ﷺ\n\nالكل يقول آمين لـ {name} ❤️",
]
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
    if not pool:
        return None
    return random.choice(pool)
AZKAR = ["🌿 اذكار الله 👑\n\nسبحان الله وبحمده، سبحان الله العظيم","🌿 اذكار الله 👑\n\nأستغفر الله العظيم وأتوب إليه","🌿 اذكار الله 👑\n\nلا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير","🌿 اذكار الله 👑\n\nالحمدلله، سبحان الله، الله أكبر","🌿 اذكار الله 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه","🌿 اذكار الله 👑\n\nبسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء وهو السميع العليم","🌿 اذكار الله 👑\n\nلا حول ولا قوة إلا بالله","🌿 اذكار الله 👑\n\nحسبي الله لا إله إلا هو عليه توكلت وهو رب العرش العظيم","🌿 اذكار الله 👑\n\nيا حي يا قيوم برحمتك أستغيث","🌿 اذكار الله 👑\n\nاللهم إني أسألك علماً نافعاً ورزقاً طيباً وعملاً متقبلاً",]
SALAWAT = ["🤲 صلوا على محمد 👑\n\nاللهم صل وسلم على نبينا محمد","🤲 صلوا على محمد ❤️\n\nاللهم صل على محمد وعلى آل محمد","🤲 صلوا على محمد 👑\n\nصلوا عليه وسلموا تسليماً","🤲 صلوا على محمد 🔥\n\nاللهم صل وسلم وبارك على سيدنا محمد","🤲 صلوا على محمد 🌿\n\nاللهم صل على محمد عدد ما ذكره الذاكرون","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد في الأولين والآخرين","🤲 صلوا على محمد ❤️\n\nاللهم صل وسلم على نبينا محمد عدد خلقك ورضا نفسك","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد عدد ما كان وعدد ما يكون",]
DUA_RIZQ = ["🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه\nاللهم افتح لنا ابواب الرزق، وبارك لنا في صفقاتنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا من حيث لا يحتسب، وبارك لنا في يومنا\nاللهم لا تخسرنا، وعلمنا الصبر\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم اني اسألك رزقاً واسعاً وقلباً مرتاحاً\nاللهم اجعل اليوم يوم ربح وبركة علينا كلنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nيا رزاق يا كريم، ارزق عائلتي كلها\nاللهم اجعلنا من الرابحين دنيا وآخرة\nقولوا آمين ❤️",]
DAILY_QUESTIONS = {
    5: {"q": "سؤال محبي اليوم 👑\n\nتخيل صحيت ولقيت بحسابك 1000 دولار ربح من صفقة وحدة، وش اول شي بتسويه؟\n\nأ) بسحبها\nب) بدخل صفقة اكبر\nج) بعطي اهلي منها\nد) بخليها واكمل\n\nاكتب حرفك، وعلمنا ليش اخترته؟", "replies": {"أ": "كفو، انت عاقل 👑 السحب حلو، افرح بفلوسك، تستاهل يا بطل", "ب": "طماع 😂 بس احبك، دير بالك لا تخسرها، خلك هادي", "ج": "الله يرزقك اضعافها، اللي يبر اهله ما يخسر ❤️", "د": "صبرك قوي، انت مالك طويل، استمر"}},
    6: {"q": "سؤال محبي اليوم 👑\n\nالذهب نزل 100 نقطة وانت داخل شراء، وش بتسوي؟\n\nأ) بصبر وبلتزم بالستوب\nب) بطلع بخسارة\nج) بزيد الشراء\nد) بسكر الشارت وانام\n\nاكتب حرفك", "replies": {"أ": "كفووو، هذا هو الصح 👑 الصبر مع الستوب هو اللي يحمي حسابك، انت بطل", "ب": "عادي، احيانا الطلعة الصح احسن من الخسارة الكبيرة", "ج": "قلبك قوي 🔥 بس لا تتهور", "د": "احسن شي سويته، النوم احسن من التوتر 😂"}},
    0: {"q": "سؤال محبي اليوم 👑\n\nمحبي قالك اليوم لا تدخل، بس انت تشوف فرصة حلوة، وش بتسوي؟\n\nأ) بسمع كلام محبي\nب) بدخل بلوت صغير\nج) بدخل واتحمل\nد) بنتظر بكرا\n\nاكتب حرفك", "replies": {"أ": "كفو، انت من عائلتي الصح 👑", "ب": "ذكي، لا تخاطر واجد", "ج": "انت عنيد 😂 الله يستر عليك", "د": "العجلة مو زينة، بكرا فيه فرص احسن"}},
    1: {"q": "سؤال محبي اليوم 👑\n\nاذا عندك 100 دولار بس، تدخل فيها ولا تنتظر لين تجمع اكثر؟\n\nأ) بدخل فيها واتعلم\nب) بنتظر\nج) بجمع 500 بعدين ادخل\n\nاكتب حرفك", "replies": {"أ": "كفو، التعلم اهم من الفلوس", "ب": "صبرك حلو، لا تستعجل", "ج": "خطتك حلوة، جمع وادخل قوي"}},
    2: {"q": "سؤال محبي اليوم 👑\n\nربحت 3 صفقات ورا بعض، وش بتسوي؟\n\nأ) بوقف واحمد ربي\nب) بكمل لين اخسر\nج) بكبر اللوت\n\nاكتب حرفك", "replies": {"أ": "هذا هو الصح، القناعة كنز 👑", "ب": "لااا، لا تطمع، وقف وانت ربحان 😂", "ج": "دير بالك، الطمع يضيع الربح"}},
    3: {"q": "سؤال محبي اليوم 👑\n\nخسرت صفقة، وصديقك يقولك ادخل صفقة تعوض، وش بتسوي؟\n\nأ) ما ادخل، اهدى\nب) بدخل انتقام\nج) بسال محبي اول\n\nاكتب حرفك", "replies": {"أ": "كفو، هذا هو العقل", "ب": "لااا، الانتقام يخسرك اكثر، اهدى حبي", "ج": "هذا الصح، انا معاك دايم 👑"}},
    4: {"q": "سؤال محبي اليوم - الجمعة 👑\n\nاليوم جمعة والسوق مفتوح، وانت طول الاسبوع تداولت وتعبّت، وش بتسوي اليوم؟\n\nأ) براجع صفقاتي\nب) بنام وارتاح\nج) بتعلم شي جديد\nد) بسولف مع عائلة محبي ❤️\n\nيلا يا عائلة، وش قرارك اليوم؟", "replies": {"أ": "كفو، اللي يراجع يتعلم وما يكرر غلطه", "ب": "تستاهل الراحة، جمعة مباركة ❤️", "ج": "وحش، انت قاعد تتطور كل يوم", "د": "هذا احلى جواب، العائلة تحبك ❤️👑"}},
}
def get_daily_question():
    now = datetime.utcnow() + timedelta(hours=3)
    return DAILY_QUESTIONS.get(now.weekday(), DAILY_QUESTIONS[5])
def get_next_azkar():
    global azkar_index
    msg = AZKAR[azkar_index % len(AZKAR)]
    azkar_index += 1
    return msg
def get_next_salawat():
    global salawat_index
    msg = SALAWAT[salawat_index % len(SALAWAT)]
    salawat_index += 1
    return msg
def get_next_dua():
    global dua_index
    msg = DUA_RIZQ[dua_index % len(DUA_RIZQ)]
    dua_index += 1
    return msg
def send_msg(chat_id, text, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=10)
    except: pass
def send_to_all(text):
    for cid in CHAT_IDS:
        send_msg(cid, text)
def send_voice(chat_id, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVoice"
    data = {"chat_id": chat_id, "voice": VOICE_URL, "caption": "🎙️ سورة الواقعة كاملة - اسلام صبحي 🤲👑\nاسمعها وابدأ يومك برزق وبركة"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=30)
    except: pass
def send_voice_to_all():
    for cid in CHAT_IDS:
        send_voice(cid)
        time.sleep(1)
def send_photo(chat_id, photo_url, caption, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    data = {"chat_id": chat_id, "photo": photo_url, "caption": caption, "parse_mode": "HTML"}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=15)
    except: pass

# === سعر الذهب من 3 مصادر - ما يطلع ؟ ابد ===
def get_gold_price():
    # مصدر 1 - goldprice.org
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=8)
        data = r.json()
        for it in data.get("items", []):
            if it.get("curr") == "XAU":
                p = float(it["price"])
                last_gold_price["price"] = p
                return p
    except: pass
    # مصدر 2 - gold-api.com - يشتغل حتى والسوق مسكر
    try:
        r = requests.get("https://api.gold-api.com/price/XAU", timeout=8)
        p = float(r.json().get("price", 0))
        if p > 0:
            last_gold_price["price"] = p
            return p
    except: pass
    # مصدر 3 - Yahoo Finance - GC=F
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/GC=F", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        p = float(r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"])
        if p > 0:
            last_gold_price["price"] = p
            return p
    except: pass
    # اذا كل المصادر فشلت - نرجع اخر سعر محفوظ - ما نرجع None ولا ؟
    return last_gold_price["price"]

def fmt_price(p):
    if p is None:
        p = last_gold_price["price"]
    return f"{p:,.2f}"
def get_display(user):
    uname = user.get("username")
    if uname:
        return f"@{uname}"
    return user.get("first_name", "صديقي")

def send_gold_prediction(chat_id):
    price = get_gold_price()
    gold_pred[chat_id] = {"price": price, "preds": {}}
    gold_pred_active[chat_id] = True
    now = datetime.utcnow() + timedelta(hours=3)
    # الاحد فقط السوق مسكر - 6 = الاحد
    if now.weekday() == 6:
        price_txt = f"الذهب الحين مغلق - اخر سعر كان {fmt_price(price)}"
        extra = "\nالسوق مسكر اليوم، بنتوقع على اخر سعر 👑"
    else:
        # الاثنين للخميس السوق مفتوح
        price_txt = f"الذهب الحين {fmt_price(price)}"
        extra = ""
    txt = f"<b>@الكل</b>\n\nتوقع الافتتاح 👑🔥\n\n{price_txt}{extra}\n\nيا عائلة، تعالوا الكل يتوقع\nتتوقع افتتاح بكرا صاعد ولا نازل؟\n\nاكتب: صاعد او نازل\n\nيلا يا ابطال، ابي اشوف توقعكم كلكم ❤️👑"
    send_msg(chat_id, txt)

def resolve_gold(chat_id, is_friday):
    if chat_id not in gold_pred:
        return
    data = gold_pred[chat_id]
    if not data.get("preds"):
        del gold_pred[chat_id]
        if chat_id in gold_pred_active:
            del gold_pred_active[chat_id]
        return
    now_price = get_gold_price()
    old_price = data["price"]
    if old_price is None:
        old_price = last_gold_price["price"]
    if now_price is None:
        now_price = last_gold_price["price"]
    if now_price > old_price:
        result = "صاعد"; emoji = "🟢📈"; verb = "صعد"
    elif now_price < old_price:
        result = "نازل"; emoji = "🔴📉"; verb = "نزل"
    else:
        result = "ثابت"; emoji = "⚪"; verb = "ثبت"
    winners_display = []
    if chat_id not in weekly_points:
        weekly_points[chat_id] = {}
    for uid, v in data["preds"].items():
        if v["choice"] == result:
            winners_display.append(v["display"])
            if uid not in weekly_points[chat_id]:
                weekly_points[chat_id][uid] = {"points": 0, "display": v["display"]}
            weekly_points[chat_id][uid]["points"] += 1
            weekly_points[chat_id][uid]["display"] = v["display"]
    if result == "ثابت":
        msg = f"نتيجة توقع الافتتاح 👑\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني ثبت ⚪\nما فيه فايز هالمرة، الكل تعادل"
    elif winners_display:
        msg = f"كفووو يا ابطال التوقع 👑🔥 {emoji}\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني {verb}\n\nاللي توقعوا صح:\n{' '.join(winners_display)}\n\nانتم ابطال التوقع، كفووو 👑"
    else:
        msg = f"نتيجة توقع الافتتاح 👑\n\nالذهب كان {fmt_price(old_price)} وصار {fmt_price(now_price)}، يعني {verb} {emoji}\n\nمحد توقع صح هالمرة 😅\nالجاية لكم ان شاء الله 🔥"
    send_msg(chat_id, msg)
    del gold_pred[chat_id]
    if chat_id in gold_pred_active:
        del gold_pred_active[chat_id]
    if is_friday:
        time.sleep(2)
        send_weekly_champion(chat_id)
def send_weekly_champion(chat_id):
    pts = weekly_points.get(chat_id, {})
    if not pts:
        return
    sorted_pts = sorted(pts.items(), key=lambda x: x[1]["points"], reverse=True)
    lines = []
    for uid, v in sorted_pts:
        lines.append(f"{v['display']} - {v['points']} نقاط")
    top = sorted_pts[0][1]
    msg = f"بطل الاسبوع 👑🔥\n\n{chr(10).join(lines)}\n\n{top['display']} هو بطل الاسبوع، كفووو 🔥👑"
    send_msg(chat_id, msg)
    weekly_points[chat_id] = {}
def send_weekly_story(chat_id):
    if not story_points:
        send_msg(chat_id, "قصة نجاح - بطل الاسبوع 👑\n\nهالاسبوع الكل كان ساكت، يلا الاسبوع الجاي نبي نشوف منو البطل؟ ❤️")
        return
    sorted_story = sorted(story_points.items(), key=lambda x: x[1]["count"], reverse=True)
    winner_display = sorted_story[0][1]["display"]
    msg = f"قصة نجاح - بطل الاسبوع 👑🔥\n\n{winner_display} هو بطل هالاسبوع، لانه اكثر واحد سوالف معنا ❤️\n\n{winner_display}، علمنا قصتك بالتداول، جاوبنا على 3 اشياء بس:\n\n1. متى دخلت التداول؟ وكيف عرفت محبي؟\n2. وش اول صفقة ربحتها؟ ولا اول صفقة خسرتها؟\n3. وش تعلمت من محبي؟ ووش نصيحتك للعائلة؟\n\nيلا يا بطل، الكل يبي يسمع قصتك 👑\nالعائلة كلها تصفق لك 🔥❤️"
    send_msg(chat_id, msg)
PHOTOS = [
    "AgACAgQAAxkBAAMbax3-FMkxqjPJ_Plzrzvri4khqOIAAmgTaxvAU_FQwxrTp750ZJABAAMCAAN5AAM9BA",
    "AgACAgQAAxkBAAMdax3-KkdBnrQoTbqzrp03xbYn248AAmkTaxvAU_FQKP6FpSHgIksBAAMCAAN5AAM9BA",
    "AgACAgQAAxkBAAMfax3-N2bWOdriO-Gh74GWVVJ-SCkAAmoTaxvAU_FQE-Uuc4tKeNABAAMCAAN5AAM9BA",
    "AgACAgQAAxkBAAMhax3-WpU1EDnxBDkzCWnvixv71xYAAmsTaxvAU_FQcQfL-l5otS4BAAMCAAN5AAM9BA",
    "AgACAgQAAxkBAAMjax3-faDzv34OFW7vyinr0VK5haYAAmwTaxvAU_FQ-RMnG3GwKS4BAAMCAAN5AAM9BA",
    "AgACAgQAAxkBAAMlax3-jE9NgmeJhHbR0EdGLRtXjAUAAm0TaxvAU_FQAflli2WcesUBAAMCAAN5AAM9BA",
]
CAPTIONS = [
    "هذا مكانك معنا يا عائلة 👑\nخلك معي، خطوة خطوة، وانا معك لين توصل",
    "انا ما ابي منك شي، ابي اشوفك ناجح\nخلك بالقروب، لا تطلع، عائلتك هنا ❤️",
    "اللي يدخل عائلة محبي، ما يطلع\nلان هنا مو بس تداول، هنا ناس تحبك",
    "انت مو رقم عندي، انت اخوي\nاذا تعبت، تعال كلمني، انا موجود",
    "شوف وين وصلنا مع بعض\nتخيل وين بنوصل اذا كملنا مع بعض 👑",
    "لا تروح بعيد، مكانك هنا\nالقروب بدونك ناقص، والله ❤️",
]
mohby_photo_index = 0
def send_mohby_photo_in_order(chat_id, reply_to=None):
    global mohby_photo_index
    idx = mohby_photo_index % len(PHOTOS)
    mohby_photo_index += 1
    send_photo(chat_id, PHOTOS[idx], CAPTIONS[idx], reply_to=reply_to)
PUZZLES = [
    {"q": "حزورة محبي 👑\nشي يصعد وينزل، بس ما يتحرك؟ وش هو؟", "a": ["السعر", "سعر", "السوق", "الذهب", "الشارت"]},
    {"q": "حزورة محبي 👑\nشي تشتريه رخيص، وتبيعه غالي، واذا ما صبرت تخسر؟ وش هو؟", "a": ["الذهب", "صفقة", "التداول", "ذهب"]},
    {"q": "حزورة محبي 👑\nانا اخضر واحمر، اطلع وانزل، والناس كلها تطالعني؟ وش انا؟", "a": ["شمعة", "الشمعة", "الشارت", "شموع"]},
    {"q": "حزورة محبي 👑\nشي اذا ما عندك، تخسر كل فلوسك؟", "a": ["صبر", "الصبر", "ادارة", "ادارة راس المال"]},
    {"q": "حزورة محبي 👑\nشي يجي مرة باليوم، ويروح، واذا راح ما يرجع؟", "a": ["صفقة", "الفرصة", "فرصة"]},
]
FAST_WORDS = ["ذهب", "محبي", "عائلة", "صفقة", "بطل", "صبر", "ربح", "تداول", "قمر", "اسد"]
CHALLENGES = ["تحدي محبي 🔥\nاول واحد يكتب `انا بطل محبي` يفوز","تحدي محبي 🔥\nاول واحد يكتب `احب عائلة محبي` يفوز","تحدي محبي 🔥\nاول واحد يرسل 🔥🔥🔥 يفوز","تحدي محبي 🔥\nاول واحد يكتب `تم دخلت مع محبي` يفوز","تحدي محبي 🔥\nاول واحد يكتب `انا اسطورة` يفوز",]
QUIZ = [
    {"q": "اختبار 1 👑\nاذا السعر كسر الدعم ونزل، وش تسوي؟\n\nأ) تشتري\nب) تبيع\nج) تنتظر", "a": "ب", "explain": "صح، كسر الدعم يعني الاتجاه نازل، نبيع"},
    {"q": "اختبار 2 👑\nاذا شفت شمعة خضرا طويلة بعد نزول قوي، وش معناها؟\n\nأ) المشترين رجعوا\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الشمعة الخضرا الطويلة يعني المشترين دخلوا بقوة"},
    {"q": "اختبار 3 👑\nوين افضل مكان تحط الستوب؟\n\nأ) بنص الصفقة\nب) تحت الدعم شوي\nج) بدون ستوب", "a": "ب", "explain": "صح، الستوب دايم تحت الدعم"},
    {"q": "اختبار 4 👑\nاذا الترند صاعد، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تنام", "a": "ب", "explain": "صح، الترند صاعد = نشتري من الدعم"},
    {"q": "اختبار 5 👑\nاذا خسرت صفقة، وش تسوي؟\n\nأ) تدخل صفقة اكبر تعوض\nب) تهدى وتشوف الغلط\nج) تترك التداول", "a": "ب", "explain": "صح، لا تنتقم من السوق، اهدى وتعلم"},
    {"q": "اختبار 6 👑\nالذهب طلع بقوة ووصل مقاومة قوية، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر، اذا كسرها تشتري\nج) تبيع كل فلوسك", "a": "ب", "explain": "صح، المقاومة ممكن ترده، ننتظر الكسر"},
    {"q": "اختبار 7 👑\nوش هي الشمعة الحمرا؟\n\nأ) المشترين فازوا\nب) البايعين فازوا\nج) السوق نايم", "a": "ب", "explain": "صح، الحمرا يعني البايعين اقوى"},
    {"q": "اختبار 8 👑\nاذا السعر قاعد يسوي قمة اعلى من قمة، الترند شنو؟\n\nأ) نازل\nب) صاعد\nج) عرضي", "a": "ب", "explain": "صح، قمة اعلى = ترند صاعد"},
    {"q": "اختبار 9 👑\nكم نسبة المخاطرة الصح في الصفقة؟\n\nأ) كل فلوسك\nب) 1% - 2% من راس مالك\nج) نص فلوسك", "a": "ب", "explain": "صح، لا تخاطر اكثر من 2%"},
    {"q": "اختبار 10 👑\nالذهب نزل وصار عند دعم قوي وطلعت شمعة خضرا، وش تسوي؟\n\nأ) تبيع\nب) تشتري من الدعم\nج) تهرب", "a": "ب", "explain": "صح، الدعم + شمعة خضرا = اشارة شراء"},
    {"q": "اختبار 11 👑\nوش معنى دعم؟\n\nأ) مكان السعر يوقف عنده ويرجع يصعد\nب) مكان السعر يطير\nج) اسم بوت", "a": "أ", "explain": "صح، الدعم هو الارضية"},
    {"q": "اختبار 12 👑\nوش معنى مقاومة؟\n\nأ) مكان السعر يوقف عنده ويرجع ينزل\nب) مكان السعر ينام فيه\nج) مكان تشتري فيه", "a": "أ", "explain": "صح، المقاومة هي السقف"},
    {"q": "اختبار 13 👑\nجاك خبر قوي على الدولار والذهب بدا ينزل، وش تسوي؟\n\nأ) تشتري على طول\nب) تنتظر يهدى السوق بعدين تحلل\nج) تدخل بدون تحليل", "a": "ب", "explain": "صح، وقت الاخبار السوق مجنون، ننتظر"},
    {"q": "اختبار 14 👑\nدخلت صفقة وربحت، وش احسن شي تسويه؟\n\nأ) تدخل صفقة ثانية بطمع\nب) تحمد ربك وتوقف وتحلل\nج) تضاعف اللوت", "a": "ب", "explain": "صح، الطمع يخسرك"},
    {"q": "اختبار 15 👑\nوش هو الترند العرضي؟\n\nأ) السعر يصعد وينزل بنفس المكان\nب) السعر يطير\nج) السعر ينام", "a": "أ", "explain": "صح، العرضي محصور بين دعم ومقاومة"},
    {"q": "اختبار 16 👑\nاذا السعر كسر المقاومة وصعد، وش صارت المقاومة؟\n\nأ) صارت دعم\nب) اختفت\nج) صارت مقاومة اقوى", "a": "أ", "explain": "صح، المقاومة المكسورة تصير دعم"},
    {"q": "اختبار 17 👑\nاذا الدعم انكسر ونزل السعر، وش صار الدعم؟\n\nأ) صار مقاومة\nب) صار دعم اقوى\nج) اختفى", "a": "أ", "explain": "صح، الدعم المكسور يصير مقاومة"},
    {"q": "اختبار 18 👑\nوش هو اللوت؟\n\nأ) حجم الصفقة\nب) اسم عملة\nج) اسم بوت", "a": "أ", "explain": "صح، اللوت هو حجم دخولك"},
    {"q": "اختبار 19 👑\nاذا راس مالك 1000 دولار، كم تخاطر بالصفقة؟\n\nأ) 1000 دولار\nب) 10 - 20 دولار\nج) 500 دولار", "a": "ب", "explain": "صح، 1-2% يعني 10-20 دولار"},
    {"q": "اختبار 20 👑\nوش هو الهدف TP؟\n\nأ) المكان اللي تطلع فيه بربح\nب) المكان اللي تدخل فيه\nج) المكان اللي تخسر فيه", "a": "أ", "explain": "صح، TP هو هدف الربح"},
    {"q": "اختبار 21 👑\nوش هو الستوب SL؟\n\nأ) المكان اللي تطلع فيه بخسارة صغيرة عشان تحمي نفسك\nب) المكان اللي تشتري فيه\nج) المكان اللي تبيع فيه بربح", "a": "أ", "explain": "صح، الستوب يحميك من خسارة كبيرة"},
    {"q": "اختبار 22 👑\nالذهب في ترند صاعد قوي، وانت بعت، وش الغلط؟\n\nأ) بعت عكس الترند\nب) ما في غلط\nج) الترند مو مهم", "a": "أ", "explain": "صح، لا تبيع عكس الترند الصاعد"},
    {"q": "اختبار 23 👑\nشفت ذيل شمعة طويل من تحت، وش معناه؟\n\nأ) البايعين حاولوا ينزلون والمشترين ردوه فوق\nب) السوق بيقفل\nج) مافي شي", "a": "أ", "explain": "صح، الذيل الطويل من تحت = المشترين اقوى"},
    {"q": "اختبار 24 👑\nشفت ذيل شمعة طويل من فوق، وش معناه؟\n\nأ) المشترين حاولوا يصعدون والبايعين ردوهم تحت\nب) السوق نايم\nج) الذهب بيطير", "a": "أ", "explain": "صح، الذيل من فوق = البايعين اقوى"},
    {"q": "اختبار 25 👑\nافضل وقت للتداول متى؟\n\nأ) وقت ما تكون نايم\nب) وقت ما يكون فيه سيولة وحركة واضحة\nج) اي وقت", "a": "ب", "explain": "صح، نتداول وقت السيولة والوضوح"},
    {"q": "اختبار 26 👑\nاذا عندك 3 خساير ورا بعض، وش تسوي؟\n\nأ) تكمل تداول وتعصب\nب) توقف اليوم وتراجع نفسك\nج) تدخل بلوت اكبر", "a": "ب", "explain": "صح، 3 خساير يعني وقف وراجع"},
    {"q": "اختبار 27 👑\nوش هو الشارت؟\n\nأ) الرسم اللي يبين حركة السعر\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، الشارت هو رسم السعر"},
    {"q": "اختبار 28 👑\nاذا الذهب صاعد بقوة بدون تصحيح، وش تسوي؟\n\nأ) تشتري فوق\nب) تنتظر تصحيح ينزل للدعم بعدين تشتري\nج) تبيع كل شي", "a": "ب", "explain": "صح، لا تشتري فوق، انتظر التصحيح"},
    {"q": "اختبار 29 👑\nوش هو التصحيح؟\n\nأ) نزول صغير بعد صعود عشان يرجع يصعد\nب) خسارة\nج) انهيار", "a": "أ", "explain": "صح، التصحيح نزول صحي قبل تكملة الصعود"},
    {"q": "اختبار 30 👑\nاذا كسر السعر قاع سابق ونزل، شنو هذا؟\n\nأ) اشارة ضعف ونزول اكثر\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، كسر القاع = ضعف"},
    {"q": "اختبار 31 👑\nاذا كسر السعر قمة سابقة وصعد، شنو هذا؟\n\nأ) اشارة قوة وصعود اكثر\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، كسر القمة = قوة"},
    {"q": "اختبار 32 👑\nوش اهم شي بالتداول؟\n\nأ) الحظ\nب) ادارة راس المال والصبر\nج) اللوت الكبير", "a": "ب", "explain": "صح، الادارة والصبر اهم من الحظ"},
    {"q": "اختبار 33 👑\nاذا محبي قال صفقة شراء من 2650 وستوب 2640، وين تدخل؟\n\nأ) تشتري من 2650\nب) تبيع من 2650\nج) تشتري من 2700", "a": "أ", "explain": "صح، ندخل مثل ما قال محبي"},
    {"q": "اختبار 34 👑\nاذا الهدف 2670 والستوب 2640، والدخول 2650، كم نسبة الربح للخسارة؟\n\nأ) 2 الى 1\nب) 1 الى 1\nج) 0", "a": "أ", "explain": "صح، ربح 20 وخسارة 10 = 2 الى 1"},
    {"q": "اختبار 35 👑\nاذا السعر وصل هدفك، وش تسوي؟\n\nأ) تطلع وتاخذ ربحك\nب) تطمع وتنتظر اكثر\nج) تزيد اللوت", "a": "أ", "explain": "صح، وصل الهدف = اطلع"},
    {"q": "اختبار 36 👑\nاذا السعر ضرب الستوب، وش تسوي؟\n\nأ) تدخل مرة ثانية انتقام\nب) تتقبل الخسارة وتراجع\nج) تسب السوق", "a": "ب", "explain": "صح، تقبل الخسارة وتعلم"},
    {"q": "اختبار 37 👑\nوش هو الفريم؟\n\nأ) الوقت اللي تمثله كل شمعة\nب) اسم صفقة\nج) اسم بوت", "a": "أ", "explain": "صح، الفريم هو مدة الشمعة"},
    {"q": "اختبار 38 👑\nاي فريم احسن للمبتدئ؟\n\nأ) 1 دقيقة\nب) ساعة و 4 ساعات\nج) ثانية", "a": "ب", "explain": "صح، المبتدئ يشتغل على ساعة و 4 ساعات اوضح"},
    {"q": "اختبار 39 👑\nاذا شفت شمعتين حمر ورا بعض، وش معناه؟\n\nأ) ضغط بيع\nب) ضغط شراء\nج) السوق واقف", "a": "أ", "explain": "صح، حمر ورا بعض = بيع"},
    {"q": "اختبار 40 👑\nاذا شفت شمعتين خضر ورا بعض، وش معناه؟\n\nأ) ضغط شراء\nب) ضغط بيع\nج) السوق واقف", "a": "أ", "explain": "صح، خضر ورا بعض = شراء"},
    {"q": "اختبار 41 👑\nالذهب قاعد يتداول بين 2650 و 2660 طول اليوم، هذا شنو؟\n\nأ) عرضي\nب) صاعد قوي\nج) نازل قوي", "a": "أ", "explain": "صح، محصور = عرضي"},
    {"q": "اختبار 42 👑\nفي العرضي، وش احسن خطة؟\n\nأ) تشتري من الدعم وتبيع من المقاومة\nب) تشتري من المقاومة\nج) تبيع من الدعم", "a": "أ", "explain": "صح، العرضي نشتري دعم ونبيع مقاومة"},
    {"q": "اختبار 43 👑\nاذا الدولار قوي، الذهب غالبا وش يصير؟\n\nأ) ينزل\nب) يصعد\nج) ينام", "a": "أ", "explain": "صح، غالبا الدولار القوي يضغط الذهب"},
    {"q": "اختبار 44 👑\nاذا الدولار ضعيف، الذهب غالبا؟\n\nأ) يصعد\nب) ينزل\nج) يختفي", "a": "أ", "explain": "صح، الدولار الضعيف يدعم صعود الذهب"},
    {"q": "اختبار 45 👑\nاذا دخلت صفقة ونسيت تحط ستوب، وش تسوي؟\n\nأ) تحط ستوب على طول او تطلع\nب) تخليها بدون ستوب\nج) تدعي", "a": "أ", "explain": "صح، لا تترك صفقة بدون ستوب"},
    {"q": "اختبار 46 👑\nوش هو القاع؟\n\nأ) اخفض سعر وصله السوق وارتد منه\nب) اعلى سعر\nج) سعر الدخول", "a": "أ", "explain": "صح، القاع هو اخفض نقطة"},
    {"q": "اختبار 47 👑\nوش هي القمة؟\n\nأ) اعلى سعر وصله السوق وارتد منه\nب) اخفض سعر\nج) سعر الخروج", "a": "أ", "explain": "صح، القمة هي اعلى نقطة"},
    {"q": "اختبار 48 👑\nاذا السعر سوى قاعين نفس المستوى وارتد، هذا شنو؟\n\nأ) دبل بوتوم، اشارة صعود\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، قاعين = دبل بوتوم صعود"},
    {"q": "اختبار 49 👑\nاذا السعر سوى قمتين نفس المستوى ونزل، هذا شنو؟\n\nأ) دبل توب، اشارة نزول\nب) اشارة صعود\nج) مافي شي", "a": "أ", "explain": "صح، قمتين = دبل توب نزول"},
    {"q": "اختبار 50 👑\nشنو اول خطوة قبل ما تدخل اي صفقة؟\n\nأ) تحلل الشارت وتشوف الترند والدعم والمقاومة\nب) تدخل على طول\nج) تسأل الناس", "a": "أ", "explain": "صح يا اسطورة، التحليل قبل الدخول دايم 👑"},
    {"q": "اختبار 51 👑\nوش هو الكسر الكاذب؟\n\nأ) السعر يكسر الدعم شوي ويرجع فوق\nب) السعر يطير\nج) السوق يقفل", "a": "أ", "explain": "صح، الكسر الكاذب يخدع الكل ويرجع"},
    {"q": "اختبار 52 👑\nاذا السعر كسر مقاومة ورجع لها واختبرها وصعد، هذا شنو؟\n\nأ) اعادة اختبار ناجحة\nب) فشل\nج) مافي شي", "a": "أ", "explain": "صح، اعادة الاختبار تأكيد قوي"},
    {"q": "اختبار 53 👑\nوش هو الرينج؟\n\nأ) حركة السعر بين دعم ومقاومة\nب) اسم عملة\nج) اسم بوت", "a": "أ", "explain": "صح، الرينج هو النطاق"},
    {"q": "اختبار 54 👑\nاذا الشمعة ما عندها ذيل، وش معناه؟\n\nأ) قوة كبيرة باتجاه واحد\nب) السوق نايم\nج) مافي شي", "a": "أ", "explain": "صح، شمعة بدون ذيل = قوة"},
    {"q": "اختبار 55 👑\nوش هو البين بار؟\n\nأ) شمعة ذيلها طويل وجسمها صغير\nب) شمعة خضرا\nج) شمعة حمرا", "a": "أ", "explain": "صح، البين بار انعكاس"},
    {"q": "اختبار 56 👑\nالبين بار عند دعم قوي، وش معناه؟\n\nأ) صعود محتمل\nب) نزول محتمل\nج) مافي شي", "a": "أ", "explain": "صح، بين بار + دعم = صعود"},
    {"q": "اختبار 57 👑\nاذا السوق نازل بقوة وطلعت شمعة دوجي، وش معناه؟\n\nأ) التردد، ممكن انعكاس\nب) صعود اكيد\nج) السوق بيقفل", "a": "أ", "explain": "صح، الدوجي تردد"},
    {"q": "اختبار 58 👑\nوش هو حجم التداول؟\n\nأ) كمية البيع والشراء\nب) سعر الذهب\nج) اسم بوت", "a": "أ", "explain": "صح، الحجم يأكد الحركة"},
    {"q": "اختبار 59 👑\nاذا الصعود صار بحجم قليل، وش معناه؟\n\nأ) صعود ضعيف ممكن يرجع\nب) صعود قوي\nج) مافي شي", "a": "أ", "explain": "صح، صعود بدون حجم = ضعيف"},
    {"q": "اختبار 60 👑\nوش هو الترند لاين؟\n\nأ) خط يربط القمم او القيعان\nب) اسم بوت\nج) سعر الدخول", "a": "أ", "explain": "صح، الترند لاين يبين الاتجاه"},
    {"q": "اختبار 61 👑\nاذا السعر كسر ترند لاين صاعد، وش معناه؟\n\nأ) ضعف الترند وممكن نزول\nب) صعود اكثر\nج) مافي شي", "a": "أ", "explain": "صح، كسر الترند = ضعف"},
    {"q": "اختبار 62 👑\nوش هو فيبوناتشي؟\n\nأ) اداة تقيس التصحيح\nب) عملة\nج) بوت", "a": "أ", "explain": "صح، الفيبو يقيس التصحيح"},
    {"q": "اختبار 63 👑\nاهم مستوى فيبوناتشي للتصحيح؟\n\nأ) 61.8%\nب) 1%\nج) 1000%", "a": "أ", "explain": "صح، 61.8% الذهبي"},
    {"q": "اختبار 64 👑\nاذا الذهب صاعد وصحح 50% وارتد، هذا طبيعي؟\n\nأ) اي طبيعي\nب) لا مو طبيعي\nج) السوق خرب", "a": "أ", "explain": "صح، تصحيح 50% طبيعي"},
    {"q": "اختبار 65 👑\nوش هو RSI؟\n\nأ) مؤشر يشوف التشبع\nب) اسم عملة\nج) اسم صفقة", "a": "أ", "explain": "صح، RSI يقيس التشبع"},
    {"q": "اختبار 66 👑\nRSI فوق 70، وش معناه؟\n\nأ) تشبع شراء، ممكن نزول\nب) تشبع بيع\nج) مافي شي", "a": "أ", "explain": "صح، فوق 70 = تشبع شراء"},
    {"q": "اختبار 67 👑\nRSI تحت 30، وش معناه؟\n\nأ) تشبع بيع، ممكن صعود\nب) تشبع شراء\nج) مافي شي", "a": "أ", "explain": "صح، تحت 30 = تشبع بيع"},
    {"q": "اختبار 68 👑\nوش هو الموفينج افريج؟\n\nأ) متوسط حركة السعر\nب) اسم بوت\nج) سعر الذهب", "a": "أ", "explain": "صح، الموفينج يبين الاتجاه العام"},
    {"q": "اختبار 69 👑\nالسعر فوق موفينج 200، الترند شنو؟\n\nأ) صاعد غالبا\nب) نازل\nج) عرضي", "a": "أ", "explain": "صح، فوق 200 = صاعد"},
    {"q": "اختبار 70 👑\nالسعر تحت موفينج 200، الترند شنو؟\n\nأ) نازل غالبا\nب) صاعد\nج) عرضي", "a": "أ", "explain": "صح، تحت 200 = نازل"},
    {"q": "اختبار 71 👑\nوش هو الماكد MACD؟\n\nأ) مؤشر زخم واتجاه\nب) عملة\nج) بوت", "a": "أ", "explain": "صح، الماكد زخم"},
    {"q": "اختبار 72 👑\nاذا الماكد قطع لفوق، وش معناه؟\n\nأ) اشارة صعود\nب) اشارة نزول\nج) مافي شي", "a": "أ", "explain": "صح، تقاطع لفوق = صعود"},
    {"q": "اختبار 73 👑\nوش هو البولنجر باند؟\n\nأ) قناة تتحرك مع السعر\nب) اسم صفقة\nج) اسم بوت", "a": "أ", "explain": "صح، البولنجر يقيس التذبذب"},
    {"q": "اختبار 74 👑\nالسعر لمس البولنجر العلوي، وش معناه؟\n\nأ) ممكن تشبع ويرجع\nب) لازم تشتري\nج) السوق بيقفل", "a": "أ", "explain": "صح، لمس العلوي = ممكن يرجع"},
    {"q": "اختبار 75 👑\nاذا دخلت صفقة وخفت، وش تسوي؟\n\nأ) تلتزم بالخطة والستوب\nب) تطلع على طول\nج) تضاعف اللوت", "a": "أ", "explain": "صح، الخوف يروح بالخطة"},
    {"q": "اختبار 76 👑\nوش هو الطمع بالتداول؟\n\nأ) تبي ربح اكثر وتخرب خطتك\nب) الصبر\nج) التحليل", "a": "أ", "explain": "صح، الطمع عدوك"},
    {"q": "اختبار 77 👑\nاذا ربحت 5 صفقات ورا بعض، وش تسوي؟\n\nأ) تهدى ولا تكبر اللوت\nب) تكبر اللوت\nج) تدخل بدون تحليل", "a": "أ", "explain": "صح، سلسلة الربح تخليك تطمع، اهدى"},
    {"q": "اختبار 78 👑\nوش هي الخطة؟\n\nأ) دخول وستوب وهدف قبل ما تدخل\nب) تدخل وتشوف\nج) تسأل الناس", "a": "أ", "explain": "صح، بدون خطة انت قمار"},
    {"q": "اختبار 79 👑\nاذا السوق مو واضح، وش احسن شي؟\n\nأ) لا تدخل، انتظر\nب) ادخل حظ\nج) ادخل بلوت كبير", "a": "أ", "explain": "صح، عدم الدخول صفقة ناجحة"},
    {"q": "اختبار 80 👑\nكم صفقة باليوم للمبتدئ؟\n\nأ) 1-2 صفقة نظيفة\nب) 20 صفقة\nج) كل ساعة صفقة", "a": "أ", "explain": "صح، الجودة اهم من الكمية"},
    {"q": "اختبار 81 👑\nوش هو الاوفر تريدينج؟\n\nأ) تداول كثير بدون داعي\nب) التداول مرة بالاسبوع\nج) الصبر", "a": "أ", "explain": "صح، الاوفر تريدينج يخسرك"},
    {"q": "اختبار 82 👑\nاذا حسابك 500 دولار، تدخل لوت 1.0؟\n\nأ) لا، كبير مرة\nب) اي عادي\nج) اي واثنين", "a": "أ", "explain": "صح، اللوت لازم يناسب راس مالك"},
    {"q": "اختبار 83 👑\nوش هو المارجن كول؟\n\nأ) لما تخسر كثير والشركة تقفل صفقاتك\nب) ربح\nج) هدية", "a": "أ", "explain": "صح، المارجن كول نهاية الحساب"},
    {"q": "اختبار 84 👑\nكيف تتجنب المارجن كول؟\n\nأ) لوت صغير وستوب\nب) لوت كبير\nج) بدون ستوب", "a": "أ", "explain": "صح، الادارة تحميك"},
    {"q": "اختبار 85 👑\nاذا الذهب وصل دعم قوي بس الخبر سلبي، وش تسوي؟\n\nأ) تنتظر الخبر يخلص\nب) تشتري على طول\nج) تبيع كل شي", "a": "أ", "explain": "صح، الخبر اقوى من التحليل الفني لحظيا"},
    {"q": "اختبار 86 👑\nوش هو التحليل الاساسي؟\n\nأ) تحليل الاخبار والاقتصاد\nب) تحليل الشارت\nج) تحليل الناس", "a": "أ", "explain": "صح، الاساسي = اخبار"},
    {"q": "اختبار 87 👑\nوش هو التحليل الفني؟\n\nأ) تحليل الشارت والسعر\nب) تحليل الاخبار\nج) تحليل الحظ", "a": "أ", "explain": "صح، الفني = شارت"},
    {"q": "اختبار 88 👑\nاي تحليل احسن؟\n\nأ) الاثنين مع بعض\nب) بس الفني\nج) بس الاساسي", "a": "أ", "explain": "صح، الجمع اقوى"},
    {"q": "اختبار 89 👑\nاذا السعر صعد بقوة وقت خبر، وش تسوي؟\n\nأ) لا تلحق السعر\nب) تلحقه\nج) تشتري فوق", "a": "أ", "explain": "صح، لا تلحق"},
    {"q": "اختبار 90 👑\nوش هو السبريد؟\n\nأ) الفرق بين البيع والشراء\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، السبريد فرق السعر"},
    {"q": "اختبار 91 👑\nالسبريد وقت الاخبار؟\n\nأ) يكبر\nب) يصغر\nج) يختفي", "a": "أ", "explain": "صح، وقت الاخبار السبريد يكبر"},
    {"q": "اختبار 92 👑\nاذا دخلت صفقة والسبريد كبير، وش تسوي؟\n\nأ) تنتظر يصغر\nب) تدخل على طول\nج) تزيد اللوت", "a": "أ", "explain": "صح، لا تدخل وقت السبريد الكبير"},
    {"q": "اختبار 93 👑\nوش هو السواب؟\n\nأ) رسوم تبييت الصفقة\nب) ربح\nج) اسم بوت", "a": "أ", "explain": "صح، السواب رسوم التبييت"},
    {"q": "اختبار 94 👑\nاذا عندك صفقة خسرانة وتقفل السوق، وش تسوي؟\n\nأ) تقيمها قبل الاغلاق، لا تتركها حظ\nب) تخليها\nج) تدعي", "a": "أ", "explain": "صح، لا تترك صفقة حظ"},
    {"q": "اختبار 95 👑\nوش هو البريك ايفن؟\n\nأ) تحرك الستوب على الدخول\nب) خسارة\nج) ربح كبير", "a": "أ", "explain": "صح، بريك ايفن = تحمي راس مالك"},
    {"q": "اختبار 96 👑\nمتى تحرك الستوب للبريك ايفن؟\n\nأ) اذا السعر تحرك لصالحك شوي\nب) على طول\nج) ابد ما تحركه", "a": "أ", "explain": "صح، اذا تحرك لصالحك، امن نفسك"},
    {"q": "اختبار 97 👑\nاذا السعر قرب من هدفك وبدا يرجع، وش تسوي؟\n\nأ) تطلع بجزء او تحمي ربحك\nب) تنتظر يضرب الستوب\nج) تزيد اللوت", "a": "أ", "explain": "صح، احمي ربحك"},
    {"q": "اختبار 98 👑\nوش هو الترايلنج ستوب؟\n\nأ) ستوب يتحرك مع السعر\nب) ستوب ثابت\nج) بدون ستوب", "a": "أ", "explain": "صح، الترايلنج يلحق الربح"},
    {"q": "اختبار 99 👑\nاذا صفقتك ربحت 50% من الهدف، تطلع؟\n\nأ) لا، التزم بالهدف او احمي جزء\nب) اي اطلع على طول\nج) تضاعف", "a": "أ", "explain": "صح، التزم بالخطة"},
    {"q": "اختبار 100 👑\nوش هو الدايفرجنس؟\n\nأ) السعر يسوي قمة جديدة والمؤشر لا\nب) السعر يطير\nج) السوق يقفل", "a": "أ", "explain": "صح، الدايفرجنس اشارة ضعف"},
    {"q": "اختبار 101 👑\nدايفرجنس هبوطي، وش معناه؟\n\nأ) ممكن نزول\nب) صعود اكيد\nج) مافي شي", "a": "أ", "explain": "صح، دايفرجنس هبوطي = ضعف صعود"},
    {"q": "اختبار 102 👑\nوش هي الشمعة الابتلاعية؟\n\nأ) شمعة تبلع اللي قبلها\nب) شمعة صغيرة\nج) شمعة نايمة", "a": "أ", "explain": "صح، الابتلاعية انعكاس قوي"},
    {"q": "اختبار 103 👑\nشمعة ابتلاعية صاعدة عند دعم، وش تسوي؟\n\nأ) تشتري\nب) تبيع\nج) تنام", "a": "أ", "explain": "صح، ابتلاعية + دعم = شراء"},
    {"q": "اختبار 104 👑\nشمعة ابتلاعية هابطة عند مقاومة، وش تسوي؟\n\nأ) تبيع\nب) تشتري\nج) تنام", "a": "أ", "explain": "صح، ابتلاعية + مقاومة = بيع"},
    {"q": "اختبار 105 👑\nوش هو المطرقة Hammer؟\n\nأ) شمعة ذيل تحت طويل وجسم صغير فوق\nب) شمعة حمرا\nج) شمعة خضرا طويلة", "a": "أ", "explain": "صح، المطرقة انعكاس صاعد"},
    {"q": "اختبار 106 👑\nوش هو الشوتنج ستار؟\n\nأ) شمعة ذيل فوق طويل وجسم صغير تحت\nب) شمعة خضرا\nج) شمعة نايمة", "a": "أ", "explain": "صح، الشوتنج ستار انعكاس هابط"},
    {"q": "اختبار 107 👑\nاذا شفت 3 شموع خضر ورا بعض بعد نزول، وش معناه؟\n\nأ) قوة شراء\nب) قوة بيع\nج) السوق نايم", "a": "أ", "explain": "صح، 3 خضر = قوة"},
    {"q": "اختبار 108 👑\nاذا شفت 3 شموع حمر ورا بعض بعد صعود، وش معناه؟\n\nأ) قوة بيع\nب) قوة شراء\nج) السوق نايم", "a": "أ", "explain": "صح، 3 حمر = قوة بيع"},
    {"q": "اختبار 109 👑\nوش هو القناة السعرية؟\n\nأ) السعر يتحرك بين خطين متوازيين\nب) اسم بوت\nج) سعر الذهب", "a": "أ", "explain": "صح، القناة تحصر الحركة"},
    {"q": "اختبار 110 👑\nفي قناة صاعدة، وين تشتري؟\n\nأ) من اسفل القناة\nب) من اعلى القناة\nج) بالنص", "a": "أ", "explain": "صح، نشتري من اسفل القناة"},
    {"q": "اختبار 111 👑\nاذا السعر كسر القناة الصاعدة لتحت، وش معناه؟\n\nأ) انتهى الصعود\nب) صعود اكثر\nج) مافي شي", "a": "أ", "explain": "صح، كسر القناة = ضعف"},
    {"q": "اختبار 112 👑\nوش هو المثلث؟\n\nأ) السعر يتضيق بين خطين\nب) اسم عملة\nج) اسم بوت", "a": "أ", "explain": "صح، المثلث تضييق"},
    {"q": "اختبار 113 👑\nاذا المثلث انكسر لفوق، وش تسوي؟\n\nأ) تشتري\nب) تبيع\nج) تنام", "a": "أ", "explain": "صح، كسر المثلث لفوق = شراء"},
    {"q": "اختبار 114 👑\nاذا المثلث انكسر لتحت، وش تسوي؟\n\nأ) تبيع\nب) تشتري\nج) تنام", "a": "أ", "explain": "صح، كسر لتحت = بيع"},
    {"q": "اختبار 115 👑\nوش هو العلم Flag؟\n\nأ) حركة قوية بعدها تذبذب صغير ثم تكملة\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، العلم تكملة اتجاه"},
    {"q": "اختبار 116 👑\nاذا شفت علم صاعد، وش تتوقع؟\n\nأ) تكملة صعود\nب) نزول\nج) عرضي", "a": "أ", "explain": "صح، العلم الصاعد يكمل صعود"},
    {"q": "اختبار 117 👑\nوش هو الرأس والكتفين؟\n\nأ) نمط انعكاس هابط\nب) نمط صاعد\nج) اسم بوت", "a": "أ", "explain": "صح، رأس وكتفين = انعكاس هابط"},
    {"q": "اختبار 118 👑\nوش هو الرأس والكتفين المقلوب؟\n\nأ) نمط انعكاس صاعد\nب) نمط هابط\nج) اسم بوت", "a": "أ", "explain": "صح، المقلوب = صاعد"},
    {"q": "اختبار 119 👑\nاذا السعر كسر خط العنق في رأس وكتفين، وش تسوي؟\n\nأ) تبيع\nب) تشتري\nج) تنام", "a": "أ", "explain": "صح، كسر العنق = بيع"},
    {"q": "اختبار 120 👑\nوش هو القاع الثلاثي؟\n\nأ) 3 قيعان نفس المستوى = صعود\nب) 3 قمم\nج) مافي شي", "a": "أ", "explain": "صح، قاع ثلاثي = صعود قوي"},
    {"q": "اختبار 121 👑\nوش هو القمة الثلاثية؟\n\nأ) 3 قمم نفس المستوى = نزول\nب) 3 قيعان\nج) مافي شي", "a": "أ", "explain": "صح، قمة ثلاثية = نزول"},
    {"q": "اختبار 122 👑\nاذا الذهب صاعد وانت شريت، والسعر نزل ضرب الستوب ورجع صعد، وش الغلط؟\n\nأ) الستوب كان قريب مرة\nب) ما في غلط\nج) الذهب خرب", "a": "أ", "explain": "صح، الستوب القريب ينضرب بسرعة"},
    {"q": "اختبار 123 👑\nوين تحط الستوب الصح؟\n\nأ) تحت اخر قاع او دعم\nب) جنب الدخول\nج) بدون ستوب", "a": "أ", "explain": "صح، الستوب تحت القاع"},
    {"q": "اختبار 124 👑\nاذا ربحت صفقة، هل معناه انك محلل صح؟\n\nأ) مو دايم، ممكن حظ\nب) اي دايم\nج) لا", "a": "أ", "explain": "صح، صفقة واحدة ما تثبت شي"},
    {"q": "اختبار 125 👑\nكم صفقة تحتاج عشان تقيم استراتيجيتك؟\n\nأ) 50-100 صفقة على الاقل\nب) صفقة واحدة\nج) صفقتين", "a": "أ", "explain": "صح، التقييم يحتاج عدد كبير"},
    {"q": "اختبار 126 👑\nوش هو الباك تست؟\n\nأ) تجربة الاستراتيجية على الماضي\nب) تجربة على الحاضر\nج) اسم بوت", "a": "أ", "explain": "صح، الباك تست يبين قوة استراتيجيتك"},
    {"q": "اختبار 127 👑\nوش هو الديمو؟\n\nأ) حساب تجريبي بدون فلوس حقيقية\nب) حساب حقيقي\nج) اسم بوت", "a": "أ", "explain": "صح، الديمو للتعلم"},
    {"q": "اختبار 128 👑\nمتى تنتقل من ديمو لحقيقي؟\n\nأ) اذا صرت تربح بثبات 2-3 شهور\nب) بعد يوم\nج) على طول", "a": "أ", "explain": "صح، لا تستعجل على الحقيقي"},
    {"q": "اختبار 129 👑\nاذا حسيت انك تبي تنتقم من السوق، وش تسوي؟\n\nأ) تسكر الشارت وتطلع\nب) تدخل بلوت كبير\nج) تسب", "a": "أ", "explain": "صح، الانتقام يدمر الحساب"},
    {"q": "اختبار 130 👑\nوش هو التداول العاطفي؟\n\nأ) تدخل على حسب مشاعرك مو تحليلك\nب) تدخل على حسب التحليل\nج) الصبر", "a": "أ", "explain": "صح، العاطفة عدوك"},
    {"q": "اختبار 131 👑\nاذا صاحبك قال لك ادخل صفقة بدون تحليل، وش تسوي؟\n\nأ) ما ادخل الا اذا حللت بنفسي\nب) ادخل على طول\nج) ادخل بلوت كبير", "a": "أ", "explain": "صح، لا تدخل على كلام الناس"},
    {"q": "اختبار 132 👑\nوش هو الستوب المتحرك؟\n\nأ) نفس الترايلنج ستوب\nب) ستوب ثابت\nج) بدون ستوب", "a": "أ", "explain": "صح، المتحرك يلحق الربح"},
    {"q": "اختبار 133 👑\nاذا دخلت صفقة والسعر وقف مكانه ساعتين، وش تسوي؟\n\nأ) تنتظر او تطلع اذا ما في حركة\nب) تضاعف\nج) تعصب", "a": "أ", "explain": "صح، السوق الواقف يضيع وقتك"},
    {"q": "اختبار 134 👑\nوش هو الجاب Gap؟\n\nأ) فراغ بين اغلاق وافتتاح\nب) اسم بوت\nج) اسم عملة", "a": "أ", "explain": "صح، الجاب فراغ سعري"},
    {"q": "اختبار 135 👑\nالجاب غالبا وش يسوي؟\n\nأ) يتغطى ويرجع\nب) يطير\nج) يختفي", "a": "أ", "explain": "صح، الجاب غالبا يتغطى"},
    {"q": "اختبار 136 👑\nاذا الذهب فتح على جاب صاعد كبير، وش تسوي؟\n\nأ) لا تشتري فوق، انتظر\nب) تشتري فوق\nج) تبيع كل شي", "a": "أ", "explain": "صح، لا تلحق الجاب"},
    {"q": "اختبار 137 👑\nوش هو السيولة؟\n\nأ) كمية البيع والشراء بالسوق\nب) سعر الذهب\nج) اسم بوت", "a": "أ", "explain": "صح، السيولة = الحركة"},
    {"q": "اختبار 138 👑\nمتى السيولة عالية بالذهب؟\n\nأ) وقت لندن وامريكا\nب) وقت النوم\nج) الويكند", "a": "أ", "explain": "صح، لندن وامريكا اقوى سيولة"},
    {"q": "اختبار 139 👑\nهل السوق يفتح السبت؟\n\nأ) لا، الذهب يقفل ويكند\nب) اي يفتح\nج) يفتح نص يوم", "a": "أ", "explain": "صح، الويكند السوق مسكر"},
    {"q": "اختبار 140 👑\nوش تسوي بالويكند؟\n\nأ) تراجع صفقاتك وتتعلم\nب) تتداول\nج) تنتقم", "a": "أ", "explain": "صح، الويكند للمراجعة"},
    {"q": "اختبار 141 👑\nاذا حللت على فريم 4 ساعات والاشارة صاعدة، وعلى 5 دقايق نازلة، وش تاخذ؟\n\nأ) الكبير، 4 ساعات اقوى\nب) الصغير\nج) الاثنين", "a": "أ", "explain": "صح، الفريم الكبير اقوى"},
    {"q": "اختبار 142 👑\nوش هو التوافق بين الفريمات؟\n\nأ) الكبير والصغير نفس الاتجاه\nب) كل فريم لحاله\nج) مافي شي", "a": "أ", "explain": "صح، التوافق يقوي الصفقة"},
    {"q": "اختبار 143 👑\nاذا دخلت صفقة وربحت، هل تزيد اللوت بالصفقة اللي بعدها؟\n\nأ) لا، نفس الخطة\nب) اي اضاعف\nج) اي 10 اضعاف", "a": "أ", "explain": "صح، لا تغير خطتك بعد الربح"},
    {"q": "اختبار 144 👑\nاذا خسرت صفقة، هل تقلل اللوت؟\n\nأ) اي، اهدى وقلل\nب) لا، زيد\nج) لا، نفس الشي وتعصب", "a": "أ", "explain": "صح، بعد الخسارة اهدى"},
    {"q": "اختبار 145 👑\nوش هو دفتر التداول؟\n\nأ) تسجل فيه صفقاتك واخطائك\nب) دفتر مدرسة\nج) اسم بوت", "a": "أ", "explain": "صح، الدفتر يخليك تتطور"},
    {"q": "اختبار 146 👑\nاذا ما سجلت صفقاتك، وش يصير؟\n\nأ) تكرر نفس الغلط\nب) ما يصير شي\nج) تربح اكثر", "a": "أ", "explain": "صح، بدون تسجيل تكرر الغلط"},
    {"q": "اختبار 147 👑\nوش هو الهدف اليومي؟\n\nأ) هدف ربح معقول وتوقف بعده\nب) تتداول لين تخلص فلوسك\nج) مافي هدف", "a": "أ", "explain": "صح، الهدف اليومي يحميك من الطمع"},
    {"q": "اختبار 148 👑\nاذا وصلت هدفك اليومي، وش تسوي؟\n\nأ) توقف وتحمد ربك\nب) تكمل\nج) تضاعف", "a": "أ", "explain": "صح، وصلت هدفك = وقف"},
    {"q": "اختبار 149 👑\nاذا وصلت حد خسارتك اليومي، وش تسوي؟\n\nأ) توقف فورا\nب) تكمل تعوض\nج) تضاعف", "a": "أ", "explain": "صح، حد الخسارة يحمي حسابك"},
    {"q": "اختبار 150 👑\nشنو سر الناجحين بعائلة محبي؟\n\nأ) صبر + ادارة + التزام بالخطة\nب) الحظ\nج) اللوت الكبير", "a": "أ", "explain": "صح يا اسطورة، الصبر والادارة والالتزام = النجاح 👑"},
]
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
def plan_loop():
    while True:
        try:
            now = datetime.utcnow() + timedelta(hours=3)
            key = f"{now.date()}-{now.hour}-{now.minute}"
            if now.hour == 6 and now.minute == 59 and f"{now.date()}-659" not in sent_today:
                send_to_all("<b>@الكل</b>\n\nاصحوا يا عائلة 👑⏰\nدعاء الصباح بعد دقيقة، جهزوا نفسكم ❤️")
                sent_today.add(f"{now.date()}-659")
            if now.hour == 7 and now.minute == 0 and f"{now.date()}-7" not in sent_today:
                send_to_all(get_next_dua()); time.sleep(2); send_voice_to_all(); sent_today.add(f"{now.date()}-7")
            if now.hour == 8 and now.minute == 15 and f"{now.date()}-daily-report" not in sent_today:
                if now.weekday() not in [5, 6]:
                    send_daily_report()
                sent_today.add(f"{now.date()}-daily-report")
            if now.hour == 9 and now.minute == 0 and f"{now.date()}-9dua" not in sent_today:
                if active_today:
                    active_yesterday.clear()
                    active_yesterday.update(active_today)
                    active_today.clear()
                winner = pick_dua_winner()
                if winner:
                    dua = random.choice(DUA_NAMES_B).format(name=winner)
                    send_to_all(dua)
                else:
                    send_to_all("🤲 دعاء اليوم لعائلتي 👑\n\nاللهم ارزقنا كلنا رزقاً حلالاً\nاللهم صل وسلم على نبينا محمد ﷺ\nقولوا آمين ❤️")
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
            if now.hour == 18 and now.minute == 15 and f"{now.date()}-1815" not in sent_today:
                send_to_all(get_next_salawat()); sent_today.add(f"{now.date()}-1815")
            if now.hour == 20 and now.minute == 0 and f"{now.date()}-20" not in sent_today:
                ch = random.choice(CHALLENGES)
                for cid in CHAT_IDS: challenge_active[cid] = ch
                send_to_all(ch + "\n\nيلا يا عائلة، منو الاسرع؟"); sent_today.add(f"{now.date()}-20")
            if now.weekday() == 3 and now.hour == 20 and now.minute == 30 and f"{now.date()}-story" not in sent_today:
                for cid in CHAT_IDS: send_weekly_story(cid)
                story_points.clear()
                sent_today.add(f"{now.date()}-story")
            if now.hour == 21 and now.minute == 0 and f"{now.date()}-21" not in sent_today:
                send_to_all(get_next_salawat()); sent_today.add(f"{now.date()}-21")
            if now.weekday() == 6 and now.hour == 21 and now.minute == 35 and f"{now.date()}-weekly" not in sent_today:
                send_weekly_report()
                sent_today.add(f"{now.date()}-weekly")
            # تنبيه قبل توقع الافتتاح بدقيقة - 10:59
            if now.hour == 22 and now.minute == 59 and f"{now.date()}-gold-pred-alert" not in sent_today:
                wd = now.weekday()
                if wd in [6,0,1,2,3]:
                    send_to_all("<b>@الكل</b>\n\nتجهزوا يا عائلة 👑🔥\n\nبعد دقيقة بس، مسابقة توقع الافتتاح\n\nاللي يتوقع صح، ياخذ نقطة ويصير بطل الاسبوع\n\nجهزوا نفسكم، الكل يشارك ❤️\n\nمحبي معكم 👑")
                    sent_today.add(f"{now.date()}-gold-pred-alert")
            if now.hour == 23 and now.minute == 0 and f"{now.date()}-gold-pred" not in sent_today:
                wd = now.weekday()
                if wd in [6,0,1,2,3]:
                    for cid in CHAT_IDS: send_gold_prediction(cid)
                    sent_today.add(f"{now.date()}-gold-pred")
            summer = is_us_summer(now.date())
            is_result_time = (summer and now.hour == 1 and now.minute == 1) or ((not summer) and now.hour == 2 and now.minute == 1)
            if is_result_time and f"{now.date()}-gold-res" not in sent_today:
                is_friday = (now.weekday() == 4)
                for cid in CHAT_IDS: resolve_gold(cid, is_friday)
                sent_today.add(f"{now.date()}-gold-res")
            if now.hour == 23 and now.minute == 30 and f"{now.date()}-2330" not in sent_today:
                if now.weekday() == 3:
                    send_to_all("ليلة جمعة مباركة يا عائلتي ❤️👑\n\nاليوم لا صفقات، بس سوالف بينكم\nمنو تعب؟ منو ربح؟ منو خسر؟\n\nيلا سوالفوا مع بعض، وكل واحد يطمن على الثاني ❤️\n\nبكرا الجمعة راحة، الا اذا شفت فرصة حلوة 👑\n\nمحبي يقرا كل شي بعدين ❤️")
                else:
                    send_to_all("تصبحون على خير يا عائلتي 👑\nباجر يوم جديد وصفقة جديدة ❤️")
                sent_today.add(f"{now.date()}-2330")
            check_news_alert()
        except: pass
        time.sleep(20)
threading.Thread(target=plan_loop, daemon=True).start()
@app.route("/webhook", methods=["POST"])
def webhook():
    global msg_count, next_sweet
    data = request.get_json(force=True, silent=True) or {}
    if "message" in data:
        msg = data["message"]
        chat_id = str(msg.get("chat", {}).get("id", ""))
        msg_id = msg.get("message_id")
        user = msg.get("from", {})
        if user.get("is_bot"): return "ok", 200
        if "photo" in msg:
            fid = msg["photo"][-1]["file_id"]
            send_msg(chat_id, f"File ID صورة:\n{fid}", reply_to=msg_id)
            return "ok", 200
        text = msg.get("text", "").strip()
        if "[ID:" in text: return "ok", 200
        username = user.get("username") or user.get("first_name", "صديقي")
        active_today[username] = get_display(user)
        if username not in story_points:
            story_points[username] = {"count": 0, "display": get_display(user)}
        story_points[username]["count"] += 1
        story_points[username]["display"] = get_display(user)
        low = text.lower()
        if low in ["تقرير", "التقرير", "التقرير الاسبوعي", "تقرير الاسبوعي", "تقرير اخبار", "تقرير الاسبوع"]:
            send_weekly_report_to(chat_id)
            return "ok", 200
        if low in ["تقرير يومي", "التقرير اليومي", "تقرير اليوم"]:
            send_daily_report_to(chat_id)
            return "ok", 200
        # توقع الافتتاح - يقبل صاعد / نازل / هابط / هبوط / صعود / نزول
        if low in ["صاعد", "نازل", "هابط", "هبوط", "صعود", "نزول", "فوق", "تحت"] and chat_id in gold_pred_active:
            if low in ["هابط", "هبوط", "نزول", "تحت"]:
                low = "نازل"
            if low in ["صعود", "فوق"]:
                low = "صاعد"
            uid = str(user.get("id")); display = get_display(user)
            if chat_id in gold_pred: gold_pred[chat_id]["preds"][uid] = {"choice": low, "display": display}
            return "ok", 200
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
        if low in ["اختبار", "اختبرني", "/اختبار", "تحليل", "درس"]:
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
        if username not in members:
            members[username] = {"count": 1}; send_msg(chat_id, JOIN_MSG.format(u=username), reply_to=msg_id); return "ok", 200
        members[username]["count"] += 1; cnt = members[username]["count"]; msg_count += 1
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
        if cnt in [7, 30, 100]: send_msg(chat_id, f"مبروك @{username} 👑\nصرت {get_rank(cnt)}")
    return "ok", 200
@app.route("/", methods=["GET"])
def home():
    return "Mohby Games Bot Live 👑"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
