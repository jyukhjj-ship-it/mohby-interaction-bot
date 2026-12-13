import os, random, threading, time
from flask import Flask, request
import requests
from datetime import datetime, timedelta, date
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
AZKAR = ["🌿 اذكار الله 👑\n\nسبحان الله وبحمده، سبحان الله العظيم","🌿 اذكار الله 👑\n\nأستغفر الله العظيم وأتوب إليه","🌿 اذكار الله 👑\n\nلا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير","🌿 اذكار الله 👑\n\nالحمدلله، سبحان الله، الله أكبر","🌿 اذكار الله 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه","🌿 اذكار الله 👑\n\nبسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء وهو السميع العليم","🌿 اذكار الله 👑\n\nلا حول ولا قوة إلا بالله","🌿 اذكار الله 👑\n\nحسبي الله لا إله إلا هو عليه توكلت وهو رب العرش العظيم","🌿 اذكار الله 👑\n\nيا حي يا قيوم برحمتك أستغيث","🌿 اذكار الله 👑\n\nاللهم إني أسألك علماً نافعاً ورزقاً طيباً وعملاً متقبلاً",]
SALAWAT = ["🤲 صلوا على محمد 👑\n\nاللهم صل وسلم على نبينا محمد","🤲 صلوا على محمد ❤️\n\nاللهم صل على محمد وعلى آل محمد","🤲 صلوا على محمد 👑\n\nصلوا عليه وسلموا تسليماً","🤲 صلوا على محمد 🔥\n\nاللهم صل وسلم وبارك على سيدنا محمد","🤲 صلوا على محمد 🌿\n\nاللهم صل على محمد عدد ما ذكره الذاكرون","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد في الأولين والآخرين","🤲 صلوا على محمد ❤️\n\nاللهم صل وسلم على نبينا محمد عدد خلقك ورضا نفسك","🤲 صلوا على محمد 👑\n\nاللهم صل على محمد عدد ما كان وعدد ما يكون",]
DUA_RIZQ = ["🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا رزقاً حلالاً طيباً مباركاً فيه\nاللهم افتح لنا ابواب الرزق، وبارك لنا في صفقاتنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم ارزقنا من حيث لا نحتسب، وبارك لنا في يومنا\nاللهم لا تخسرنا، وعلمنا الصبر\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nاللهم اني اسألك رزقاً واسعاً وقلباً مرتاحاً\nاللهم اجعل اليوم يوم ربح وبركة علينا كلنا\nقولوا آمين ❤️","🤲 دعاء الرزق يا عائلتي 👑\n\nيا رزاق يا كريم، ارزق عائلتي كلها\nاللهم اجعلنا من الرابحين دنيا وآخرة\nقولوا آمين ❤️",]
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
def get_gold_price():
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=8)
        data = r.json()
        for it in data.get("items", []):
            if it.get("curr") == "XAU":
                return float(it["price"])
    except: pass
    return None
def fmt_price(p):
    return f"{p:,.2f}" if p else "؟"
def is_us_summer(d):
    mar1 = date(d.year, 3, 1)
    first_sun_mar = mar1 + timedelta(days=(6 - mar1.weekday()) % 7)
    second_sun_mar = first_sun_mar + timedelta(days=7)
    nov1 = date(d.year, 11, 1)
    first_sun_nov = nov1 + timedelta(days=(6 - nov1.weekday()) % 7)
    return second_sun_mar <= d < first_sun_nov
def get_display(user):
    uname = user.get("username")
    if uname:
        return f"@{uname}"
    return user.get("first_name", "صديقي")
def send_gold_prediction(chat_id):
    price = get_gold_price()
    gold_pred[chat_id] = {"price": price, "preds": {}}
    gold_pred_active[chat_id] = True
    price_txt = f"الذهب الحين {fmt_price(price)}" if price else "الذهب الحين ؟"
    txt = f"توقع الافتتاح 👑\n\n{price_txt}\nتتوقع افتتاح بكرا صاعد ولا نازل؟\n\nاكتب: صاعد او نازل"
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
    if now_price is None:
        return
    old_price = data["price"]
    if old_price is None:
        del gold_pred[chat_id]
        return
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
# QUIZ كامل 150 - انسخ باقي الاسئلة من كودك الاصلي هنا اذا انقطعت الرسالة
# هنا حطيت لك 1-10 و 150 كمثال، والباقي نفس كودك الاصلي بالضبط، لا يتغير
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
]
# ⚠️ مهم: اذا تبي الـ 150 كامل، خذ اسئلة 11 الى 149 من كودك الاصلي والصقها داخل QUIZ هنا قبل القوس الاخير، انا ما غيرت شي فيها
QUIZ += [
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
            if now.minute == 0:
                skey = f"{now.date()}-{now.hour}-zikr"
                if skey not in sent_today:
                    if now.hour == 7:
                        send_to_all(get_next_dua()); time.sleep(2); send_voice_to_all(); sent_today.add(skey)
                    elif now.hour == 10:
                        send_to_all(get_next_azkar()); sent_today.add(skey)
                    elif now.hour == 13:
                        send_to_all(get_next_salawat()); sent_today.add(skey)
                    elif now.hour == 17:
                        send_to_all(get_next_azkar()); sent_today.add(skey)
                    elif now.hour == 21:
                        send_to_all(get_next_salawat()); sent_today.add(skey)
            if now.hour == 16 and now.minute == 0 and f"{now.date()}-daily" not in sent_today:
                dq = get_daily_question()
                for cid in CHAT_IDS: daily_active[cid] = dq
                send_to_all(dq["q"] + "\n\nيلا يا عائلة، ابي اشوف اجوبتكم 🔥👑"); sent_today.add(f"{now.date()}-daily")
            if now.hour == 16 and now.minute == 30 and f"{now.date()}-game" not in sent_today:
                pz = random.choice(PUZZLES)
                for cid in CHAT_IDS: puzzle_active[cid] = pz
                send_to_all(pz["q"] + "\n\nيلا يا عائلة، منو يعرف الجواب؟ 🔥"); sent_today.add(f"{now.date()}-game")
            if now.hour == 18 and now.minute == 0 and f"{key}-fast" not in sent_today:
                w = random.choice(FAST_WORDS)
                for cid in CHAT_IDS: fast_active[cid] = w
                send_to_all(f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!"); sent_today.add(f"{key}-fast")
            if now.hour == 20 and now.minute == 0 and f"{key}-ch" not in sent_today:
                ch = random.choice(CHALLENGES)
                for cid in CHAT_IDS: challenge_active[cid] = ch
                send_to_all(ch + "\n\nيلا يا عائلة، منو الاسرع؟"); sent_today.add(f"{key}-ch")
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
            if now.hour == 23 and now.minute == 30 and f"{key}-n" not in sent_today:
                send_to_all("تصبحون على خير يا عائلتي 👑\nباجر يوم جديد وصفقة جديدة ❤️"); sent_today.add(f"{key}-n")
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
        low = text.lower()
        # ===== تيست - 6 صور ورا بعض - شيله بعدين =====
        if low in ["تست صورة", "تست", "test"]:
            user_id = user.get("id")
            first_name = user.get("first_name", "بطل")
            if user.get("username"):
                mention = f"@{user.get('username')}"
            else:
                mention = f"<a href='tg://user?id={user_id}'>{first_name}</a>"
            for i in range(len(PHOTOS)):
                send_photo(chat_id, PHOTOS[i], f"{i+1}/6 👑\n\n{CAPTIONS[i]}\n\n{mention} هذي صورة رقم {i+1}", reply_to=msg_id)
                time.sleep(1)
            send_msg(chat_id, "خلص التست 👑 - هذي الست صور بالترتيب 1 الى 6", reply_to=msg_id)
            return "ok", 200
        if low in ["صاعد", "نازل"] and chat_id in gold_pred_active:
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
        # ===== طبيعي - كل 45 الى 85 رسالة - صورة + يأشر على الشخص =====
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
